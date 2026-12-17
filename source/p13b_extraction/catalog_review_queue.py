"""Build the SCRUM-133 review queue from the SCRUM-119 supported products."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]


def build_queue(samples: Path, cache: Path) -> list[dict]:
    queue = []
    for fixture in sorted(samples.glob("S*.json")):
        product = json.loads(fixture.read_text(encoding="utf-8"))
        sample_id = product["sample_id"]
        if sample_id != fixture.stem:
            raise ValueError(f"Sample ID differs from filename: {fixture}")
        documents = []
        for kind, sections in (("KUB", ["1", "2", "3", "6.1"]), ("KT", ["title", "1", "ingredients"])):
            source = product["sources"].get(kind) or {}
            url = source.get("url")
            parsed = urlsplit(url or "")
            official = (
                parsed.scheme == "https"
                and parsed.netloc in {"titck.gov.tr", "www.titck.gov.tr"}
                and parsed.path.startswith("/storage/Archive/")
            )
            pdf = cache / f"{sample_id}_{kind}.pdf"
            expected = source.get("sha256")
            actual = None
            if pdf.is_file():
                with pdf.open("rb") as stream:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
            discrepancies = []
            if not official:
                discrepancies.append("OFFICIAL_SOURCE_UNCONFIRMED")
            if actual is None:
                discrepancies.append("PDF_MISSING")
            elif not expected or expected.lower() != actual:
                discrepancies.append("DIGEST_UNCONFIRMED")
            documents.append({
                "document_type": kind,
                "source_url": url,
                "recorded_document_date": source.get("document_date"),
                "recorded_date_type": source.get("document_date_type"),
                "recorded_access_date": source.get("accessed_on"),
                "recorded_sha256": expected,
                "local_sha256": actual,
                "review_sections": sections,
                "page_references": None,
                "discrepancies": discrepancies,
            })
        queue.append({
            "sample_id": sample_id,
            "product_name": product["product_name"],
            "pharmaceutical_form": product.get("pharmaceutical_form"),
            "ingredient_fixture": fixture.name,
            "fixture_validation_status": product["validation"]["validation_status"],
            "status": "PENDING_REVIEW",
            "documents": documents,
        })
    if not queue:
        raise ValueError(f"No product fixtures found in {samples}")
    return queue


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=Path, default=ROOT / "samples" / "scrum-119")
    parser.add_argument("--pdf-dir", required=True, type=Path)
    parser.add_argument("--download-manifest", action="store_true", help="emit CSV for download_samples.py")
    args = parser.parse_args()
    queue = build_queue(args.samples, args.pdf_dir)
    if args.download_manifest:
        writer = csv.DictWriter(sys.stdout, fieldnames=["sample_id", "kub_url", "kt_url"], lineterminator="\n")
        writer.writeheader()
        for row in queue:
            sources = {doc["document_type"]: doc["source_url"] for doc in row["documents"]}
            writer.writerow({"sample_id": row["sample_id"], "kub_url": sources["KUB"], "kt_url": sources["KT"]})
    else:
        print(json.dumps(queue, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

