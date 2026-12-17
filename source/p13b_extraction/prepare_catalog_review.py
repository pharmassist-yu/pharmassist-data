"""Prepare local review and dry-run files from source-bound SCRUM-133 candidates."""

import argparse
import csv
from collections import Counter
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import unicodedata


def fingerprint(name, amount, unit):
    name = unicodedata.normalize("NFC", " ".join(name.translate(str.maketrans("Iİ", "ıi")).lower().split()))
    try:
        amount = Decimal(str(amount).replace(",", "."))
    except InvalidOperation:
        amount = None
    return name, amount, unit


def comparison_text(value):
    folded = unicodedata.normalize("NFKD", value.replace("ı", "i").casefold())
    without_marks = "".join(char for char in folded if not unicodedata.combining(char))
    return " " + " ".join(re.findall(r"[^\W_]+", without_marks)) + " "


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def source_metadata(path, sample_id, kind, fixture, candidate):
    source = fixture["sources"][kind]
    pdf = path / f"{sample_id}_{kind}.pdf"
    receipt = json.loads(pdf.with_suffix(".pdf.json").read_text(encoding="utf-8"))
    actual = hashlib.sha256(pdf.read_bytes()).hexdigest()
    expected_extract = candidate["sha256" if kind == "KUB" else "kt_sha256"]
    if actual != source["sha256"].lower() or actual != receipt["sha256"] or actual != expected_extract:
        raise ValueError(f"{sample_id} {kind}: source hashes do not match")
    if receipt["source_url"] != source["url"]:
        raise ValueError(f"{sample_id} {kind}: source URL does not match")
    return {
        "url": source["url"],
        "sha256": actual,
        "document_date": source.get("document_date"),
        "document_date_type": source.get("document_date_type"),
        "retrieved_at": receipt["retrieved_at"],
    }


def build(fixtures, pdf_dir, extracted, output):
    excipients = []
    inventory = []
    for path in sorted(fixtures.glob("S[0-9][0-9].json")):
        fixture = json.loads(path.read_text(encoding="utf-8"))
        sid = fixture["sample_id"]
        if sid != path.stem:
            raise ValueError(f"{path.name}: fixture product ID does not match")
        candidate = json.loads((extracted / "json" / f"{sid}.json").read_text(encoding="utf-8"))
        if candidate["sample_id"] != sid or candidate["verification_status"] != "PENDING_REVIEW":
            raise ValueError(f"{sid}: expected a pending candidate for this product")
        kub = source_metadata(pdf_dir, sid, "KUB", fixture, candidate)
        kt = source_metadata(pdf_dir, sid, "KT", fixture, candidate)
        prior = Counter(fingerprint(a["name"], a["strength_value"], a["strength_unit"])
                        for a in fixture["active_ingredients"])
        current = Counter(fingerprint(a["name_raw"], a["strength_value"], a["strength_unit"])
                          for a in candidate["actives"])
        heading_pages = candidate["section_heading_pages"]
        inventory.append({
            "sample_id": sid,
            "product_name": fixture["product_name"],
            "extracted_product_name": candidate["product_name"],
            "pharmaceutical_form": candidate["pharmaceutical_form"],
            "active_fixture_comparison": "EXACT_FIELDS_MATCH" if prior == current else "CHECK_FIELDS",
            "extracted_dose_basis": candidate["per_basis"],
            "kub": {**kub, "section_heading_pages": heading_pages},
            "kt": {**kt, "extracted_active_line": candidate.get("kt_active_line"),
                   "extracted_excipient_line": candidate.get("kt_excipient_line")},
            "active_candidates": candidate["actives"],
            "excipient_candidate_count": len(candidate["excipients"]),
            "missing_sections": candidate["sections_missing"],
            "review_status": "PENDING_REVIEW",
        })
        kt_excerpt = comparison_text(candidate.get("kt_excipient_line") or "")
        for text in candidate["excipients"]:
            excipients.append({
                "sample_id": sid,
                "product_name": fixture["product_name"],
                "kub_page": heading_pages.get("6.1"),
                "kub_sha256": kub["sha256"],
                "kt_url": kt["url"],
                "kt_sha256": kt["sha256"],
                "standard_name": "",
                "name_tr": "",
                "parent_standard_name": "",
                "source_text": text,
                "kt_text_check": "TEXT_MATCH" if comparison_text(text) in kt_excerpt else "CHECK_TEXT",
                "kub_url": kub["url"],
                "reviewer_decision": "PENDING_REVIEW",
                "reviewer": "",
                "review_date": "",
                "review_notes": "",
            })
    if not inventory or not excipients:
        raise ValueError("No complete products or excipient candidates found")
    output.mkdir(parents=True, exist_ok=True)
    (output / "source-review.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(output / "excipient-review.csv", excipients)
    columns = ("standard_name", "name_tr", "parent_standard_name", "source_text", "kub_url", "reviewer_decision")
    write_csv(output / "excipient-pending-dry-run.csv", [{k: row[k] for k in columns} for row in excipients])
    comparisons = Counter(row["active_fixture_comparison"] for row in inventory)
    print(f"{len(inventory)} products, {2 * len(inventory)} source documents, {len(excipients)} excipient candidates")
    print(dict(comparisons))
    print(dict(Counter(row["kt_text_check"] for row in excipients)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--pdf-dir", type=Path, required=True)
    parser.add_argument("--extraction", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.fixtures, args.pdf_dir, args.extraction, args.output)


if __name__ == "__main__":
    main()
