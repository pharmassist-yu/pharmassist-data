import csv
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path
from collections import Counter

normalize_labels = "--normalize-labels" in sys.argv

def ingredient_key(name):
    result = name.strip().casefold()
    return result.replace("i\u0307", "i") if normalize_labels else result

expected = {}
issues = []

units = {
    "ml": "mL", "l": "L", "iu": "IU",
    "µg": "mcg", "μg": "mcg", "hour": "h",
    "kapsül": "capsule", "supozituvar": "suppository"
}

def unit(value):
    if value is None:
        return None
    return units.get(value.strip().lower(), value.strip().lower())

def date(value):
    if value is None:
        return None
    y, m, d = value.split("-")
    return f"{y}-{m.zfill(2)}-{d.zfill(2)}"

def add(kind, sid, key="", **fields):
    expected[(kind, sid, key)] = fields

for path in sorted(Path("samples/scrum-119").glob("S*.json")):
    raw = path.read_bytes()
    r = json.loads(raw.decode("utf-8-sig"), parse_float=Decimal)
    sid = r["sample_id"]
    v = r["validation"]

    add("product", sid,
        payload_sha256=hashlib.sha256(raw).hexdigest(),
        product_name=r["product_name"],
        form=r["pharmaceutical_form"].strip(),
        is_combination=int(len(r["active_ingredients"]) > 1),
        validation_status=v["validation_status"],
        name_status=v["name_status"],
        form_status=v["form_status"],
        route_status=v["route_status"],
        last_review_date=date(v["last_review_date"]))

    for kind, doc in r["sources"].items():
        dtype = "SMPC_KUB" if kind == "KUB" else "PIL_KT"
        add("source", sid, dtype,
            title=doc["document_title"],
            url=doc["url"],
            document_version_date=date(doc["document_date"]),
            access_date=date(doc["accessed_on"]),
            last_review_date=date(doc["last_review_date"]),
            file_sha256=doc["sha256"],
            is_primary=int(kind == "KUB"))

    for a in r["active_ingredients"]:
        basis = a.get("strength_basis_ingredient")
        add("ingredient", sid, ingredient_key(a["name"]),
            strength_value=Decimal(str(a["strength_value"])),
            strength_unit=unit(a["strength_unit"]),
            per_value=Decimal(str(a["per_value"])) if a.get("per_value") is not None else None,
            per_unit=unit(a.get("per_unit")),
            concentration_basis=a["concentration_basis"],
            strength_basis_ingredient=basis.strip().casefold() if basis else None,
            strength_text_source=a["strength_text_source"],
            verification_status=a["verification_status"])

    for route in r["routes"]:
        add("route", sid, route.strip().upper(),
            source_section=next(s for s in v["field_sources"]["routes"]
                                if s.startswith("KÜB ")))

    for section, status in v["clinical_section_coverage"].items():
        add("coverage", sid, section,
            coverage_status=status,
            document_type="SMPC_KUB",
            source_section={
                "PREGNANCY_LACTATION": "KÜB 4.6",
                "INTERACTIONS": "KÜB 4.5",
                "CONTRAINDICATIONS": "KÜB 4.3"
            }[section])

    review_date = (
        "2026-12-04" if sid == "S01" else
        "2026-12-05" if sid in {"S02", "S03", "S07", "S08"} else
        "2026-12-07"
    )

    add("review", sid,
        review_date=review_date,
        outcome="APPROVED",
        checked_fields={"product_name", "active_ingredients",
                        "pharmaceutical_form", "routes"},
        reviewer_present=1)

print("Expected records:", dict(Counter(k[0] for k in expected)))

if len(sys.argv) == 1:
    print("Reference preparation complete. Staging output pending.")
    sys.exit(0)

headers = {
    "payload_sha256": ("product", None),
    "document_type": ("source", "document_type"),
    "standard_name": ("ingredient", "standard_name"),
    "route": ("route", "route"),
    "section": ("coverage", "section"),
    "review_date": ("review", None)
}

def equal(actual, wanted):
    if wanted is None:
        return actual == "NULL"
    if isinstance(wanted, set):
        return set(json.loads(actual)) == wanted
    if isinstance(wanted, (int, Decimal)):
        return actual != "NULL" and Decimal(actual) == wanted
    return actual == str(wanted)

seen = set()
header = None

with open(sys.argv[1], encoding="utf-8") as file:
    for line in csv.reader(file, delimiter="\t", quoting=csv.QUOTE_NONE):
        if not line:
            continue
        if line[0] == "sample_id":
            header = line
            kind, key_field = headers[line[1]]
            continue
        if header is None or len(line) != len(header):
            issues.append("Unexpected SQL output format")
            continue

        row = dict(zip(header, line))
        value = row.get(key_field, "")
        if kind == "ingredient" and normalize_labels:
            value = ingredient_key(value)
        key = (kind, row["sample_id"], value)
        if key in seen:
            issues.append(f"{key}: duplicate row")
        seen.add(key)

        if key not in expected:
            issues.append(f"{key}: unexpected row")
            continue

        for field, wanted in expected[key].items():
            if field == "form" and normalize_labels:
                if row[field].casefold() == wanted.casefold():
                    continue
            if not equal(row[field], wanted):
                issues.append(
                    f"{key} {field}: expected {wanted}, got {row[field]}"
                )

for key in sorted(set(expected) - seen):
    issues.append(f"{key}: missing row")

print("Compared records:", len(seen))
print("Discrepancies:", len(issues))
for issue in issues:
    print(issue)

sys.exit(1 if issues else 0)
