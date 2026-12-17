"""Import the curated SCRUM-119 JSON records into the Flyway V2 schema.

The target is local MySQL (127.0.0.1) unless --remote is given. A remote target is read
only from environment variables, always uses verified TLS and needs --confirm-target.
"""

import argparse
import hashlib
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from validate import validate_record


UNITS = {
    "g": ("g", "MASS", "1000"),
    "mg": ("mg", "MASS", "1"),
    "mcg": ("mcg", "MASS", "0.001"),
    "µg": ("mcg", "MASS", "0.001"),
    "μg": ("mcg", "MASS", "0.001"),
    "ml": ("mL", "VOLUME", "1"),
    "l": ("L", "VOLUME", "1000"),
    "iu": ("IU", "IU", "1"),
    "h": ("h", "TIME", "1"),
    "hour": ("h", "TIME", "1"),
    "tablet": ("tablet", "COUNT", "1"),
    "capsule": ("capsule", "COUNT", "1"),
    "kapsül": ("capsule", "COUNT", "1"),
    "supozituvar": ("suppository", "COUNT", "1"),
    "dose": ("dose", "COUNT", "1"),
    "puff": ("puff", "COUNT", "1"),
}

DENOMINATOR_DIMENSIONS = {
    "PER_UNIT_DOSE": "COUNT",
    "PER_VOLUME": "VOLUME",
    "PER_MASS": "MASS",
    "PER_TIME": "TIME",
    "PER_ACTUATION": "COUNT",
}

def unit(value):
    entry = UNITS.get(value.strip().lower())
    if entry is None:
        raise ValueError(f"unsupported unit {value!r}")
    code, dimension, factor = entry
    return code, dimension, Decimal(factor)


def prepare_ingredient(ingredient):
    numerator = unit(ingredient["strength_unit"])
    denominator = unit(ingredient["per_unit"]) if ingredient.get("per_unit") else None
    value = Decimal(ingredient["strength_value"])
    per_value = Decimal(ingredient["per_value"]) if denominator else None
    if denominator and denominator[1] != DENOMINATOR_DIMENSIONS[ingredient["concentration_basis"]]:
        raise ValueError("denominator unit dimension does not match concentration_basis")
    for number in (value, per_value):
        if number is not None and (number >= 10**8 or number != round(number, 6)):
            raise ValueError("strength or denominator exceeds DECIMAL(14,6) precision")
    normalized = value * numerator[2]
    if denominator:
        normalized /= per_value * denominator[2]
    normalized = normalized.quantize(Decimal("0.000000001"), rounding=ROUND_HALF_UP)
    if not 0 < normalized < 10**11:
        raise ValueError("normalized strength is out of DECIMAL(20,9) range")
    return numerator, denominator, normalized


def load_record(path):
    raw = path.read_bytes()
    record = json.loads(raw.decode("utf-8-sig"), parse_float=Decimal)
    sources = record.get("sources") if isinstance(record, dict) else None
    if isinstance(sources, dict):
        for source in sources.values():
            if isinstance(source, dict) and isinstance(source.get("last_review_date"), str):
                parts = source["last_review_date"].split("-")
                if len(parts) == 3 and len(parts[0]) == 4:
                    source["last_review_date"] = "-".join([parts[0], *(part.zfill(2) for part in parts[1:])])
    errors = list(validate_record(record))
    if errors:
        raise ValueError("\n".join(errors))
    if len(record["sample_id"]) > 100:
        raise ValueError("sample_id exceeds 100 characters")
    for index, ingredient in enumerate(record["active_ingredients"]):
        try:
            prepare_ingredient(ingredient)
            if ingredient.get("strength_basis_ingredient") is not None:
                name = ingredient["strength_basis_ingredient"]
                if not isinstance(name, str) or not name.strip() or len(name) > 255:
                    raise ValueError("invalid strength_basis_ingredient")
        except (ValueError, ArithmeticError) as error:
            raise ValueError(f"active_ingredients[{index}]: {error}") from error
    return record, hashlib.sha256(raw).hexdigest()


def insert(cursor, statement, params):
    cursor.execute(statement, params)
    return cursor.lastrowid


def ingredient_id(cursor, name):
    return insert(cursor, """
        INSERT INTO active_ingredient (standard_name, name_tr) VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE ingredient_id = LAST_INSERT_ID(ingredient_id)
        """, (name.strip().casefold(), name.strip()))


def unit_id(cursor, entry):
    cursor.execute("""
        INSERT INTO unit (code, dimension, factor_to_base) VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE unit_id = LAST_INSERT_ID(unit_id)
        """, entry)
    key = cursor.lastrowid
    cursor.execute("SELECT dimension, factor_to_base FROM unit WHERE unit_id = %s", (key,))
    if cursor.fetchone() != entry[1:]:
        raise ValueError(f"unit {entry[0]!r} conflicts with its existing definition")
    return key


def import_record(cursor, record, digest, version):
    version_id = insert(cursor, """
        INSERT INTO dataset_version (version_label) VALUES (%s)
        ON DUPLICATE KEY UPDATE dataset_version_id = LAST_INSERT_ID(dataset_version_id)
        """, (version,))
    key = (version_id, record["sample_id"])
    cursor.execute("""
        INSERT INTO sample_medication_import (dataset_version_id, sample_id, payload_sha256)
        VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE sample_id = sample_id
        """, (*key, digest))
    cursor.execute("""
        SELECT payload_sha256, medication_id FROM sample_medication_import
        WHERE dataset_version_id = %s AND sample_id = %s FOR UPDATE
        """, key)
    previous_digest, medication_id = cursor.fetchone()
    if previous_digest != digest:
        raise ValueError("sample ID already imported with different file content in this dataset version")
    if medication_id is not None:
        return medication_id, "already imported"
    cursor.execute("""
        SELECT t.sample_id FROM medication_product p
        JOIN sample_medication_import t ON t.medication_id = p.medication_id
        WHERE p.dataset_version_id = %s AND p.product_name = %s AND t.sample_id <> %s
        FOR UPDATE
        """, (version_id, record["product_name"], record["sample_id"]))
    other = cursor.fetchone()
    if other is not None:
        raise ValueError(f"product already imported as sample {other[0]} in this dataset version;"
                         " changed records are not overwritten")

    form = record["pharmaceutical_form"].strip()
    form_code = hashlib.sha256(form.casefold().encode("utf-8")).hexdigest()[:40]
    form_id = insert(cursor, """
        INSERT INTO pharmaceutical_form (code, name_tr) VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE form_id = LAST_INSERT_ID(form_id)
        """, (form_code, form))
    documents = {}
    for source_key, document_type in (("KUB", "SMPC_KUB"), ("KT", "PIL_KT")):
        document = record["sources"].get(source_key)
        if document is None:
            continue
        documents[source_key] = insert(cursor, """
            INSERT INTO source_document
              (document_type, title, url, document_version_date, access_date, last_review_date, file_sha256)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (document_type, document["document_title"], document["url"], document["document_date"],
                  document["accessed_on"], document["last_review_date"], document["sha256"]))
    validation = record["validation"]
    ingredients = record["active_ingredients"]
    medication_id = insert(cursor, """
        INSERT INTO medication_product
          (product_name, form_id, is_combination, primary_source_id, dataset_version_id)
        VALUES (%s, %s, %s, %s, %s)
        """, (record["product_name"], form_id, len(ingredients) > 1, documents["KUB"], version_id))
    cursor.executemany("INSERT INTO medication_source (medication_id, source_id) VALUES (%s, %s)",
                       [(medication_id, source_id) for source_id in documents.values()])

    references = validation["field_sources"]
    route_section = next(section for section in references["routes"]
                         if isinstance(section, str) and section.startswith("KÜB ") and len(section) <= 30)
    for route in dict.fromkeys(value.strip().upper() for value in record["routes"]):
        route_id = insert(cursor, """
            INSERT INTO route_of_administration (code, name_tr) VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE route_id = LAST_INSERT_ID(route_id)
            """, (route, route))
        cursor.execute("""
            INSERT INTO medication_route (medication_id, route_id, source_id, source_section)
            VALUES (%s, %s, %s, %s)
            """, (medication_id, route_id, documents["KUB"], route_section))

    ingredient_section = next(section for section in references["active_ingredients"]
                              if isinstance(section, str) and section.startswith("KÜB ") and len(section) <= 30)
    for ingredient in ingredients:
        numerator, denominator, normalized = prepare_ingredient(ingredient)
        basis = ingredient.get("strength_basis_ingredient")
        cursor.execute("""
            INSERT INTO medication_active_ingredient
              (medication_id, ingredient_id, strength_value, strength_unit_id, per_value, per_unit_id,
               concentration_basis, strength_basis_ingredient_id, strength_text_source,
               normalized_strength, source_id, source_section, dataset_version_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (medication_id, ingredient_id(cursor, ingredient["name"]), ingredient["strength_value"],
                  unit_id(cursor, numerator), ingredient.get("per_value"),
                  unit_id(cursor, denominator) if denominator else None, ingredient["concentration_basis"],
                  ingredient_id(cursor, basis) if basis else None, ingredient["strength_text_source"],
                  normalized, documents["KUB"], ingredient_section, version_id))
    cursor.execute("""
        UPDATE sample_medication_import SET medication_id = %s
        WHERE dataset_version_id = %s AND sample_id = %s
        """, (medication_id, *key))
    return medication_id, "imported"


COVERAGE_FIELDS = {
    "PREGNANCY_LACTATION": ("pregnancy", "breastfeeding"),
    "INTERACTIONS": ("interactions",),
    "CONTRAINDICATIONS": ("contraindications",),
}


IMPORTABLE_COVERAGE = ("NOT_EXTRACTED", "EXTRACTED_UNVERIFIED")


def coverage_rows(record):
    validation = record["validation"]
    if "clinical_section_coverage" not in validation:
        raise ValueError("validation.clinical_section_coverage is missing; expected "
                         + ", ".join(sorted(COVERAGE_FIELDS)))
    coverage = validation["clinical_section_coverage"]
    if not isinstance(coverage, dict):
        raise ValueError("validation.clinical_section_coverage must be an object")
    missing_sections = sorted(set(COVERAGE_FIELDS) - set(coverage))
    if missing_sections:
        raise ValueError("validation.clinical_section_coverage is missing "
                         + ", ".join(missing_sections))
    unknown_sections = sorted(set(coverage) - set(COVERAGE_FIELDS), key=str)
    if unknown_sections:
        raise ValueError("validation.clinical_section_coverage has unsupported sections "
                         + ", ".join(map(str, unknown_sections)))
    references = validation["field_sources"]
    missing = {entry["field"]: entry["source_sections"]
               for entry in validation.get("missing_fields", [])}
    for section in sorted(COVERAGE_FIELDS):
        status = coverage[section]
        if status in ("EXTRACTED_VERIFIED", "NONE_DOCUMENTED"):
            raise ValueError(f"{section}: {status} requires a documented review and cannot be imported")
        if status not in IMPORTABLE_COVERAGE:
            raise ValueError(f"{section}: coverage status must be one of {', '.join(IMPORTABLE_COVERAGE)}"
                             f" (got {status!r})")
        fields = COVERAGE_FIELDS[section]
        source_sections = {
            reference.split(maxsplit=2)[1]
            for field in fields
            for reference in (*references.get(field, []), *missing.get(field, []))
            if isinstance(reference, str) and reference.startswith("KÜB ") and len(reference.split()) >= 2
        }
        if len(source_sections) != 1:
            raise ValueError(f"{section}: expected one identifiable KÜB section")
        source_section = "KÜB " + next(iter(source_sections))
        if len(source_section) > 30:
            raise ValueError(f"{section}: source section is too long")
        yield section, status, source_section


def backfill_coverage(cursor, record, digest, version):
    rows = list(coverage_rows(record))
    cursor.execute("""
        SELECT t.medication_id, t.payload_sha256, p.primary_source_id
        FROM sample_medication_import t
        JOIN dataset_version v ON v.dataset_version_id = t.dataset_version_id
        JOIN medication_product p ON p.medication_id = t.medication_id
        WHERE v.version_label = %s AND t.sample_id = %s
        FOR UPDATE
        """, (version, record["sample_id"]))
    existing = cursor.fetchone()
    if existing is None or existing[1] != digest:
        raise ValueError("coverage requires the same JSON used to import this sample and dataset version")
    medication_id, _, source_id = existing
    for section, status, source_section in rows:
        cursor.execute("""
            INSERT INTO medication_section_coverage
                (medication_id, section, coverage_status, source_id, source_section)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE section = section
            """, (medication_id, section, status, source_id, source_section))
    return medication_id, f"coverage checked ({len(rows)} sections; existing rows preserved)"


LOCAL_HOST = "127.0.0.1"
REMOTE_REQUIRED = ("DB_HOST", "DB_NAME", "DB_USERNAME", "DB_PASSWORD", "DB_SSL_CA")


class ConfigurationError(ValueError):
    """Target configuration problem. Messages name variables, never their values."""


def connection_settings(remote, environ):
    """Connector arguments for the selected target. Local behaviour is unchanged."""
    if not remote:
        return {"host": LOCAL_HOST, "port": int(environ.get("DB_PORT", "3307")),
                "user": environ.get("DB_USERNAME", "pharmassist"), "password": environ.get("DB_PASSWORD"),
                "database": environ.get("DB_NAME", "pharmassist"), "charset": "utf8mb4"}
    missing = [name for name in REMOTE_REQUIRED if not (environ.get(name) or "").strip()]
    if missing:
        raise ConfigurationError("--remote requires " + ", ".join(missing))
    host = environ["DB_HOST"].strip()
    if host.casefold() in ("localhost", "127.0.0.1", "::1"):
        raise ConfigurationError("--remote needs a non-loopback DB_HOST; omit --remote for local MySQL")
    ca = Path(environ["DB_SSL_CA"])
    if not ca.is_file():
        raise ConfigurationError("DB_SSL_CA must name a readable CA certificate file")
    try:
        port = int(environ.get("DB_PORT", "3306"))
    except ValueError:
        raise ConfigurationError("DB_PORT must be a number") from None
    return {"host": host, "port": port, "user": environ["DB_USERNAME"], "password": environ["DB_PASSWORD"],
            "database": environ["DB_NAME"].strip(), "charset": "utf8mb4",
            "ssl_disabled": False, "ssl_ca": str(ca), "ssl_verify_cert": True, "ssl_verify_identity": True,
            "tls_versions": ["TLSv1.2", "TLSv1.3"]}


def target_label(settings):
    return f"{settings['database']} on {settings['host']}:{settings['port']}"


def batch_conflicts(records):
    """Reject a batch that carries one sample ID or product name more than once."""
    errors = []
    for key, label in ((lambda r: r["sample_id"], "sample_id"), (lambda r: r["product_name"], "product_name")):
        seen = {}
        for path, record, _ in records:
            value = key(record)
            if value in seen:
                errors.append(f"{path.name}: {label} {value!r} also appears in {seen[value]}")
            else:
                seen[value] = path.name
    return errors


def main(argv=None, environ=None, connect=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", type=Path)
    parser.add_argument("--dataset-version", default="scrum-119")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backfill-coverage", action="store_true",
                        help="Add missing coverage rows for previously imported samples (requires Flyway V3)")
    parser.add_argument("--remote", action="store_true",
                        help="Use the remote target from DB_HOST, DB_PORT, DB_NAME, DB_USERNAME, DB_PASSWORD, DB_SSL_CA")
    parser.add_argument("--confirm-target", metavar="DB_NAME@DB_HOST",
                        help="Required with --remote outside dry-run; must match the configured target")
    args = parser.parse_args(argv)
    environ = os.environ if environ is None else environ
    try:
        settings = connection_settings(args.remote, environ)
    except ConfigurationError as error:
        parser.error(str(error))
    if not 1 <= len(args.dataset_version.strip()) <= 20:
        parser.error("--dataset-version must be 1 to 20 characters")

    records = []
    failed = False
    for path in args.samples:
        try:
            record, digest = load_record(path)
            if args.backfill_coverage:
                list(coverage_rows(record))
            records.append((path, record, digest))
            if args.dry_run:
                mode = "coverage backfill" if args.backfill_coverage else "import"
                print(f"{path.name}: ready for {mode}")
        except (OSError, ValueError) as error:
            failed = True
            print(f"{path.name}: {error}", file=sys.stderr)
    for error in batch_conflicts(records):
        failed = True
        print(error, file=sys.stderr)
    if args.dry_run and args.remote:
        print(f"remote target configured with verified TLS: {target_label(settings)} (no connection made)")
    if failed or args.dry_run:
        return int(failed)
    if not settings["password"]:
        parser.error("DB_PASSWORD must be set")
    if args.remote and args.confirm_target != f"{settings['database']}@{settings['host']}":
        parser.error("--remote writes need --confirm-target DB_NAME@DB_HOST matching the configured target")

    import mysql.connector

    connect = connect or mysql.connector.connect

    write_record = backfill_coverage if args.backfill_coverage else import_record

    try:
        with connect(**settings) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM sample_medication_import LIMIT 0")
                cursor.fetchall()
                if args.backfill_coverage:
                    cursor.execute("SELECT 1 FROM medication_section_coverage LIMIT 0")
                    cursor.fetchall()
                connection.commit()
                for path, record, digest in records:
                    try:
                        medication_id, status = write_record(cursor, record, digest, args.dataset_version)
                        connection.commit()
                        print(f"{path.name}: {status} (medication_id={medication_id})")
                    except (ValueError, mysql.connector.Error) as error:
                        connection.rollback()
                        failed = True
                        print(f"{path.name}: {error}", file=sys.stderr)
    except mysql.connector.Error as error:
        if error.errno == 1146:
            print("MySQL table missing. Apply backend Flyway V2 and V2.1, plus V3 for coverage.", file=sys.stderr)
        else:
            print(f"MySQL: {error}", file=sys.stderr)
        return 1
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
