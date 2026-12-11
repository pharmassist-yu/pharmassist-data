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

## Import into local MySQL

Apply backend Flyway V2 (SCRUM-109) and V2.1
(`V2_1__create_sample_medication_import.sql`, SCRUM-110) to local MySQL
before running the importer. Run these commands from the data repository in PowerShell.

```powershell
python -m pip install -r source/sample_import/requirements.txt
python source/sample_import/import_samples.py --dry-run "C:\path\to\S01.json"
$env:DB_PASSWORD = Read-Host "Local MySQL password" -MaskInput
python source/sample_import/import_samples.py "C:\path\to\S01.json"
python source/sample_import/import_samples.py "C:\path\to\S01.json"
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
pipeline. It retains the supplied verification statuses and KÜB/KT references.
Blank document review dates fail validation. A single-digit month or day in a
document review date is padded before validation. Strength conversion uses a fixed
list of supported units. Unknown units are reported for correction. Clinical text
and section coverage are outside the V2 import.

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
