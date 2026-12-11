"""Check a curated sample JSON file before writing to MySQL."""

import argparse
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit


CONCENTRATION_BASES = {
    "PER_UNIT_DOSE", "PER_VOLUME", "PER_MASS", "PER_TIME", "PER_ACTUATION"
}
VERIFICATION_STATUSES = {"VERIFIED", "UNVERIFIED", "AMBIGUOUS"}
PRODUCT_STATUSES = {"DRAFT", "IN_REVIEW", "VERIFIED", "REJECTED", "WITHDRAWN"}


# Keep these codes aligned with the route rules in p13b_extraction/kub_extract.py.
SUPPORTED_ROUTES = frozenset({
    "INTRAVENOUS", "INTRAMUSCULAR", "RECTAL", "ORAL", "SUBCUTANEOUS",
    "TOPICAL", "OPHTHALMIC", "INHALATION", "NASAL",
})


def is_text(value, limit=None):
    return isinstance(value, str) and bool(value.strip()) and (
        limit is None or len(value) <= limit
    )


def is_positive_number(value):
    return (
        type(value) in (int, Decimal)
        and Decimal(value).is_finite()
        and value > 0
    )


def is_date(value):
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def is_status(value, choices):
    return isinstance(value, str) and value in choices


def validate_source(source, path):
    if not isinstance(source, dict):
        yield f"{path}: expected document metadata including dates and SHA-256"
        return

    url = source.get("url")
    try:
        parsed = urlsplit(url) if is_text(url) else None
        valid_url = parsed and parsed.scheme == "https" and parsed.hostname
    except ValueError:
        valid_url = False
    if not valid_url:
        yield f"{path}.url: expected an HTTPS document URL"

    if not is_text(source.get("document_title"), 255):
        yield f"{path}.document_title: expected non-empty text, at most 255 characters"

    for field in ("document_date", "accessed_on", "last_review_date"):
        if not is_date(source.get(field)):
            yield f"{path}.{field}: expected a date in YYYY-MM-DD format"

    digest = source.get("sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        yield f"{path}.sha256: expected 64 hexadecimal characters"


def validate_ingredient(ingredient, path):
    if not isinstance(ingredient, dict):
        yield f"{path}: expected an object"
        return

    for field, limit in (("name", 255), ("strength_unit", 30), ("strength_text_source", 255)):
        if not is_text(ingredient.get(field), limit):
            yield f"{path}.{field}: expected non-empty text, at most {limit} characters"
    if not is_positive_number(ingredient.get("strength_value")):
        yield f"{path}.strength_value: expected a positive number"

    basis = ingredient.get("concentration_basis")
    per_value = ingredient.get("per_value")
    per_unit = ingredient.get("per_unit")
    if not is_status(basis, CONCENTRATION_BASES):
        yield f"{path}.concentration_basis: unsupported concentration basis"
    elif basis != "PER_UNIT_DOSE" or per_value is not None or per_unit is not None:
        if not is_positive_number(per_value) or not is_text(per_unit, 30):
            yield f"{path}: per_value and per_unit must form a positive denominator"

    if not is_status(ingredient.get("verification_status"), VERIFICATION_STATUSES):
        yield f"{path}.verification_status: unsupported verification status"


def validate_record(record):
    if not isinstance(record, dict):
        yield "record: expected a JSON object"
        return

    for field, limit in (("sample_id", None), ("product_name", 255), ("pharmaceutical_form", 255)):
        if not is_text(record.get(field), limit):
            yield f"{field}: missing or invalid text"

    ingredients = record.get("active_ingredients")
    if not isinstance(ingredients, list) or not ingredients:
        yield "active_ingredients: expected at least one ingredient"
    else:
        names = set()
        for index, ingredient in enumerate(ingredients):
            path = f"active_ingredients[{index}]"
            yield from validate_ingredient(ingredient, path)
            name = ingredient.get("name") if isinstance(ingredient, dict) else None
            if is_text(name):
                key = name.strip().casefold()
                if key in names:
                    yield f"{path}.name: repeated ingredient"
                names.add(key)

    routes = record.get("routes")
    if not isinstance(routes, list) or not routes:
        yield "routes: expected at least one administration route code"
    else:
        for index, route in enumerate(routes):
            if not is_text(route, 50) or route.strip().upper() not in SUPPORTED_ROUTES:
                yield f"routes[{index}]: unsupported administration route {route!r}"

    sources = record.get("sources")
    if not isinstance(sources, dict) or "KUB" not in sources:
        yield "sources.KUB: primary KÜB document is required"
    if isinstance(sources, dict):
        for kind in ("KUB", "KT"):
            if kind in sources:
                yield from validate_source(sources[kind], f"sources.{kind}")

    validation = record.get("validation")
    if not isinstance(validation, dict):
        yield "validation: expected an object"
        return
    status = validation.get("validation_status")
    if not is_status(status, PRODUCT_STATUSES):
        yield "validation.validation_status: unsupported product status"
    review_date = validation.get("last_review_date")
    if (status == "VERIFIED" or review_date is not None) and not is_date(review_date):
        yield "validation.last_review_date: expected a date in YYYY-MM-DD format"
    for field in ("name_status", "form_status", "route_status"):
        if not is_status(validation.get(field), VERIFICATION_STATUSES):
            yield f"validation.{field}: unsupported verification status"

    field_sources = validation.get("field_sources")
    for field in ("active_ingredients", "routes"):
        references = field_sources.get(field) if isinstance(field_sources, dict) else None
        if not isinstance(references, list) or not any(
            is_text(section, 30) and section.startswith("KÜB ") for section in references
        ):
            yield f"validation.field_sources.{field}: expected a KÜB section reference"


def main():
    from import_samples import load_record

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", type=Path, help="One JSON file per medication")
    args = parser.parse_args()

    invalid = 0
    for path in args.samples:
        try:
            load_record(path)
            errors = []
        except (OSError, UnicodeError, ValueError) as error:
            errors = [str(error)]

        if errors:
            invalid += 1
            for error in errors:
                print(f"{path.name}: {error}", file=sys.stderr)
        else:
            print(f"{path.name}: preflight passed")

    print(f"Checked {len(args.samples)} file(s), {invalid} invalid")
    return int(invalid > 0)


if __name__ == "__main__":
    sys.exit(main())
