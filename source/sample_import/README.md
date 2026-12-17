# SCRUM-110 sample import

The P-13b extraction output remains the upstream input for the SCRUM-119 preparation
and review step. This preflight accepts the proposed SCRUM-119 JSON shape based on
the sample shared by the dataset owner.

```sh
python source/sample_import/validate.py path/to/S01.json path/to/S02.json
```

This command and the importer dry-run run the same checks and report problems by
file and field. Supported administration routes are ORAL, RECTAL, INTRAVENOUS,
INTRAMUSCULAR, SUBCUTANEOUS, TOPICAL, OPHTHALMIC, INHALATION, and NASAL.
Route codes are matched case-insensitively after trimming whitespace.
The proposed source format extends each `sources.KUB` or `sources.KT` URL into an
object with `url`, `document_title`, `document_date`, `accessed_on`,
`last_review_date` and `sha256`. Dates and digests must come from the relevant
source document and its review. The primary source is the KÜB document.

## SCRUM-119 sample files: source and license status

`samples/scrum-119/` holds the 20 SCRUM-119 records (S01-S05, S07-S11, S13-S22).

**License status: NOT approved for public distribution.** The records are derived from TİTCK
KÜB/KT documents. The TİTCK site states only "Tüm hakları saklıdır" and no reuse license has
been confirmed. Do not push these files to a public repository until the team has written
confirmation that the content may be redistributed.

| Content | Fields | Status |
| --- | --- | --- |
| Verbatim TİTCK text | `pregnancy.source_text`, `breastfeeding.source_text` (S01) and `active_ingredients[].strength_text_source` (all 20) | Awaiting license approval |
| Short factual data | `product_name`, `pharmaceutical_form`, `sources.*.document_title`, ingredient name and strength | Awaiting license approval (taken from the same documents) |
| Team metadata | source URLs, dates, `sources.*.sha256` (PDF hashes), section references, statuses | Team-authored, no TİTCK text |

`strength_text_source` cannot be dropped: `validate.py` requires it and backend V2 declares
`medication_active_ingredient.strength_text_source` as `NOT NULL`. Records without it are
rejected before any connection is made. `source_text` is not read by the importer.

Local copies of the original files can be kept outside Git, for example in
`samples/local-originals/`, excluded through `.git/info/exclude` (local only, never committed).

### Changes to the received files

- S01: `sources.KUB.last_review_date` corrected from `2026-12-4` to `2026-12-04` (same value as
  `sources.KT.last_review_date` and `validation.source_checked_on`). The importer already
  normalized this date, so the stored value does not change. The PDF hashes in
  `sources.*.sha256` are unchanged.
- The S01 file SHA-256, which the importer records per sample, changed from
  `3db1c7d9c3bf252ed37988c08120bbb23f92bb6e7b37f8cc832d58de89b0a563` to
  `d775f3bdb79a056793993defe7f74a71c804025150a33d4a8b72a50ca9b51c0d`. A database that already
  imported the earlier S01 into dataset version `scrum-119` rejects the corrected file with
  "different file content"; import it under a new `--dataset-version` there.
- The other 19 files are byte-identical to the received copies.

## Import into local MySQL

Start the PharmAssist backend once against the local MySQL instance so that Flyway
applies the backend migrations. The import needs V2 (core medication schema,
SCRUM-109) and V2.1 (`sample_medication_import` tracking table). The coverage
backfill also needs V3 (`medication_section_coverage`, SCRUM-111). The importer
does not create tables. It stops with a message naming the migrations when a
table is missing. Run these commands from the data repository in PowerShell.

```powershell
python -m pip install -r source/sample_import/requirements.txt
python source/sample_import/import_samples.py --dry-run samples/scrum-119/S01.json
$env:DB_PASSWORD = Read-Host "Local MySQL password" -MaskInput
python source/sample_import/import_samples.py samples/scrum-119/S01.json
python source/sample_import/import_samples.py samples/scrum-119/S01.json
Remove-Item Env:DB_PASSWORD
```

Use the password for the application database user. The importer connects to
127.0.0.1 and defaults to port 3307, database pharmassist and user pharmassist.
Override those values with DB_PORT, DB_NAME and DB_USERNAME when required.

Flyway V2.1 creates the sample import tracking table. Each sample is written
in one transaction.
A second import of the unchanged file reports the existing medication ID. A changed
file with the same sample ID in the same dataset version is reported as a conflict.
The dataset version defaults to scrum-119. Use the same version for each rerun of
the same submission. A different version creates a separate snapshot.

The importer reads the curated JSON downstream of the existing PDF extraction
pipeline. The importer retains KUB/KT source references. Newly imported medication records default to DRAFT, and their fields default to UNVERIFIED.
Blank document review dates fail validation. A single-digit month or day in a
document review date is padded before validation. Strength conversion uses a fixed
list of supported units. Unknown units are reported for correction. Clinical text
is outside the import. Section coverage is written by a separate backfill step.

## Import into a remote (cloud) MySQL target (SCRUM-127)

The local target stays the default. A remote target is used only with `--remote`, and its
settings come only from environment variables:

| Variable | Required | Notes |
|---|---|---|
| `DB_HOST` | yes | Server host name. Loopback hosts are refused; omit `--remote` for local MySQL. |
| `DB_PORT` | no | Defaults to 3306 for remote targets. |
| `DB_NAME` | yes | Target schema, for example the staging schema. |
| `DB_USERNAME` | yes | Importer account with only the grants listed in the backend privilege-separation script. |
| `DB_PASSWORD` | yes | Never printed. Enter it with `Read-Host -MaskInput`. |
| `DB_SSL_CA` | yes | Path to the CA certificate file that signs the server certificate. |

Remote connections always use TLS 1.2/1.3 with certificate and host-name verification
(`ssl_verify_cert`, `ssl_verify_identity`). There is no option to turn verification off.
Errors name missing variables, never their values.

Steps (seed only after written approval from the database owner):

```powershell
$env:DB_HOST = "<server host>"; $env:DB_NAME = "<schema>"; $env:DB_USERNAME = "<importer user>"
$env:DB_SSL_CA = "C:\path\to\ca.pem"
$env:DB_PASSWORD = Read-Host "Remote MySQL password" -MaskInput
# 1. Validate every file and the target settings. No connection is made.
python source/sample_import/import_samples.py --dry-run --remote (Get-ChildItem samples/scrum-119/S*.json).FullName
# 2. Approved seed only: the confirmation must equal DB_NAME@DB_HOST.
python source/sample_import/import_samples.py --remote --confirm-target "<schema>@<server host>" (Get-ChildItem samples/scrum-119/S*.json).FullName
Remove-Item Env:DB_PASSWORD, Env:DB_HOST, Env:DB_NAME, Env:DB_USERNAME, Env:DB_SSL_CA
```

Guarantees for local and remote targets:

- Every file is validated first. If any file is invalid, or a batch repeats a `sample_id`
  or `product_name`, nothing is transferred and no connection is opened.
- Re-importing the same file into the same dataset version reports `already imported`
  and creates no duplicate rows.
- A changed file for the same sample and version, or the same product under another sample
  in that version, fails with an error and is rolled back. Nothing is overwritten.
  Use a new `--dataset-version` for a corrected submission.
- Source metadata (title, URL, document date, access date, review date, SHA-256) and the
  `field_sources` sections are stored as given. Products stay `DRAFT` and fields stay
  `UNVERIFIED` through the schema defaults.

Tests use fake connectors only and need no database:

```powershell
$env:SCRUM119_SAMPLES_DIR = "samples/scrum-119"   # optional: also dry-run the 20 real files
python -B -m unittest discover -s source/sample_import -p "test_*.py"
```

Real MySQL 8.4 integration tests run only in a disposable Docker container. The script
creates a throwaway CA, a server certificate, the container and a `pharmassist_it` schema
from backend Flyway V1-V4, grants the importer only `SELECT, INSERT, UPDATE`, runs all tests
and removes the container and temporary files. It never connects to Azure or an existing
database. The verified-TLS `--remote` test binds to a host-only adapter address, not to LAN.

```powershell
python -m venv .venv; .\.venv\Scripts\python -m pip install -r source/sample_import/requirements.txt
powershell -NoProfile -File source/sample_import/run_mysql_integration.ps1 `
    -SamplesDirectory samples/scrum-119 -Python .\.venv\Scripts\python.exe
```

It covers: import of the 20 SCRUM-119 files, unchanged re-import (no duplicates), coverage
backfill re-run, a changed file for the same sample, the same product under another sample,
rollback of the failed transaction, a batch with an invalid file, `DRAFT`/`UNVERIFIED`
defaults, stored source metadata, and `--remote` with the right and a wrong CA.

## Backfill clinical section coverage

The coverage backfill writes the `validation.clinical_section_coverage` entries of
each sample to `medication_section_coverage` (Flyway V3). Run the steps in this order:

1. Apply Flyway V2, V2.1 and V3 by starting the backend.
2. Import the samples as described above.
3. Run the backfill with the same JSON files and the same dataset version.

```powershell
python source/sample_import/import_samples.py --dry-run --backfill-coverage samples/scrum-119/S01.json
$env:DB_PASSWORD = Read-Host "Local MySQL password" -MaskInput
python source/sample_import/import_samples.py --backfill-coverage samples/scrum-119/S01.json
Remove-Item Env:DB_PASSWORD
```

Pass `--dataset-version` again if the import used a version other than scrum-119.
The backfill only adds coverage to products that were already imported. A sample
that was not imported, or whose JSON changed since its import, is reported as an
error and nothing is written for it.

Each sample must contain exactly these three entries:

| Section | Fields used to find the KÜB section |
| --- | --- |
| `PREGNANCY_LACTATION` | `pregnancy`, `breastfeeding` |
| `INTERACTIONS` | `interactions` |
| `CONTRAINDICATIONS` | `contraindications` |

The allowed statuses are `NOT_EXTRACTED` and `EXTRACTED_UNVERIFIED`.
`EXTRACTED_VERIFIED` and `NONE_DOCUMENTED` need a documented review, so the
backfill rejects them. Each section must map to one KÜB section through
`validation.field_sources` or `validation.missing_fields`. The rows link to the
product's primary KÜB source.

All files are checked before the database is opened. A missing
`clinical_section_coverage` object, a missing or unknown section, an unsupported
status or an unidentifiable KÜB section stops the run with a message naming the
file and the section. No coverage is written in that case.

Coverage rows that already exist are left unchanged. The backfill does not
overwrite a status that was changed in the database after an earlier run, for
example after a documented review. Rerunning the backfill is safe. It adds only
the sections that are still missing. To replace an existing row, update or
delete it in the database first.

## Read back the result

```sql
SELECT track.sample_id, product.medication_id, product.product_name,
       ingredient.name_tr, composition.strength_value, unit.code AS strength_unit
FROM sample_medication_import AS track
JOIN dataset_version AS version ON version.dataset_version_id = track.dataset_version_id
JOIN medication_product AS product ON product.medication_id = track.medication_id
JOIN medication_active_ingredient AS composition ON composition.medication_id = product.medication_id
JOIN active_ingredient AS ingredient ON ingredient.ingredient_id = composition.ingredient_id
JOIN unit ON unit.unit_id = composition.strength_unit_id
WHERE version.version_label = 'scrum-119' AND track.sample_id = 'S01';
```

## Active ingredient identity stability

Related issues: SCRUM-127, SCRUM-133, SCRUM-134, SCRUM-137.

### Catalog maintenance policy

- Active ingredient IDs must remain stable within the same database.
- Never recycle an ingredient ID for a different substance.
- Do not delete referenced ingredient records or rebuild the catalog
  independently of existing patient profiles.
- Correct display names without changing the established identity.
- Standard-name changes and synonym mappings require independent review.
- Do not automatically merge clinically distinct substances.
- Clients must use backend-issued catalog IDs rather than temporary IDs.
- Allergy assessment must compare reviewed active ingredient identifiers.
- Missing or unverified references must not be interpreted as proof of safety.

### Verified behavior

The importer reuses existing ingredient IDs through the unique standard-name
constraint and LAST_INSERT_ID mechanism.

The integration test
`test_5_ingredient_ids_remain_stable_across_dataset_versions`
verifies:

- Repeated imports preserve ingredient IDs.
- The same normalized name retains its ID across dataset versions.
- Case differences do not create a new ingredient identity.
- Distinct synthetic ingredients receive distinct IDs.
- Medication-to-ingredient references remain consistent.
- Previously imported records remain unchanged.

### Independent local verification

Date: 2026-12-17

- MySQL 8.4.13: 4 local integration tests passed.
- Python unit regression: 15 tests passed.
- Total executed tests: 19 passed, 0 failed, 0 skipped.
- Temporary database resources were removed.
- No Azure or Render resources were accessed.

The real remote TLS integration test was not executed in this verification.

### Limitations

The current tests establish ID stability for matching normalized names
inside the same database. They do not establish identity equivalence
for renamed substances, synonyms or independently rebuilt databases.

The catalog maintenance rules above are operational requirements.
They are not all enforced automatically by the current schema.
