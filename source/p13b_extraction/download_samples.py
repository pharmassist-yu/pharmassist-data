"""P-13b: download the KÜB/KT sample PDFs listed in samples/sample_documents.csv.

Polite by design (see P-13 spike report): one request every 5 seconds, a
User-Agent that identifies the project, and files that already exist are skipped.
Only meant for the small P-13b sample set, not for bulk collection.

Usage (from the repository root):
    python source/p13b_extraction/download_samples.py
"""
import argparse
import csv
import time
import datetime
import hashlib
import json
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

# titck.gov.tr does not send its intermediate certificate, so Python's bundled CA
# list fails with CERTIFICATE_VERIFY_FAILED. truststore makes Python verify with the
# operating system's certificate store (which can fetch the missing intermediate),
# the same way the browser does. Verification stays ON.
try:
    import truststore

    truststore.inject_into_ssl()
except ImportError:
    print("Tip: if you get CERTIFICATE_VERIFY_FAILED, run:  pip install truststore")

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "samples" / "sample_documents.csv"
OUT = ROOT / "samples" / "pdf"
DELAY_S = 5
UA = "PharmAssist-SeniorProject/0.1 (academic, non-commercial; P-13b sample download)"


def official_url(url: str) -> bool:
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and parts.netloc in {"titck.gov.tr", "www.titck.gov.tr"}
        and parts.path.startswith("/storage/Archive/")
    )


class OfficialRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not official_url(newurl):
            raise ValueError("redirect outside the official archive")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url.replace(" ", "%20"), headers={"User-Agent": UA})
    opener = urllib.request.build_opener(OfficialRedirects())
    with opener.open(req, timeout=60) as response:
        data = response.read(32 * 1024 * 1024 + 1)
        resolved_url = response.geturl()
    if len(data) > 32 * 1024 * 1024 or not data.startswith(b"%PDF"):
        raise ValueError("response is not a supported PDF")
    receipt = {
        "source_url": url,
        "resolved_url": resolved_url,
        "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    partial = dest.with_suffix(".pdf.part")
    partial.write_bytes(data)
    dest.with_suffix(".pdf.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    partial.replace(dest)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    with args.manifest.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    ids = set()
    for row in rows:
        sample_id = row["sample_id"]
        if len(sample_id) != 3 or not sample_id.startswith("S") or not sample_id[1:].isascii() or not sample_id[1:].isdigit():
            parser.error(f"invalid sample ID: {sample_id}")
        if sample_id in ids or not all(official_url(row[key]) for key in ("kub_url", "kt_url")):
            parser.error(f"duplicate ID or unofficial URL: {sample_id}")
        ids.add(sample_id)
    args.out.mkdir(parents=True, exist_ok=True)
    failed = False
    for row in rows:
        for kind, col in (("KUB", "kub_url"), ("KT", "kt_url")):
            dest = args.out / f"{row['sample_id']}_{kind}.pdf"
            if dest.exists():
                print(f"skip  {dest.name}")
                continue
            try:
                fetch(row[col], dest)
                print(f"ok    {dest.name}  {dest.stat().st_size // 1024} KB")
            except urllib.error.HTTPError as exc:
                print(f"FAIL  {dest.name}: HTTP {exc.code}")
                failed = True
                if exc.code in {401, 403, 429}:
                    return 1
            except (OSError, ValueError) as exc:
                print(f"FAIL  {dest.name}: {exc}")
                failed = True
            time.sleep(DELAY_S)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
