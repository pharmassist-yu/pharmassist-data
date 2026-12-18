# SCRUM-143 — Staging Medication Dataset Audit

**Date:** 18 December 2026  
**Plan reference:** S6-17  
**Dataset version:** scrum-119  
**Environment:** Azure MySQL staging

## 1. Scope

Independent read-only reconciliation of the SCRUM-119 sample
dataset following the SCRUM-127 staging import.

Requirement traceability: SoW FR-8.1–8.4, NFR-2.1 and §11.3.

S06 and S12 were intentionally excluded from SCRUM-119.

## 2. Audit checklist

| Check | Expected | Observed | Result |
|---|---:|---:|---|
| Distinct products | 20 | 20 | PASS |
| Distinct sample IDs | 20 | 20 | PASS |
| KUB references | 20 | 20 | PASS |
| KT references | 20 | 20 | PASS |
| Coverage rows | 60 | 60 | PASS |
| Review records | 20 | 20 | PASS |
| DRAFT products | 20 | 20 | PASS |
| VERIFIED ingredient rows | 29 | 29 | PASS |
| Unexpected duplicate product names | 0 | 0 | PASS |
| Unexpected duplicate document types per product | 0 | 0 | PASS |

TLS 1.3 and server identity verification were used.
All staging audit queries ran in read-only transactions.
No staging records or review decisions were modified.

## 3. Manifest reconciliation

The 20 JSON payload hashes and stored source metadata were
compared against the SCRUM-119 reference files.

Local checks covered 40 source links, SHA-256 formats and
document date metadata. No discrepancies were found in those checks.

The staging comparison covered 189 records:

- 20 products
- 40 source references
- 29 ingredient rows
- 20 administration routes
- 60 coverage rows
- 20 review records

The comparison included core product fields, strength values,
units, concentration basis, source URLs, stored document dates,
payload and document hashes, coverage statuses and review decisions.

## 4. Discrepancies and observations

| Sample ID | Reference | Staging | Assessment |
|---|---|---|---|
| S16 | Film kaplı tablet | Film Kaplı Tablet | Form capitalization difference |
| S11 | İbuprofen | ibuprofen | Turkish Unicode case-normalization difference |

The strict comparison reported three messages for two label
differences. The S11 difference produced both a missing-row and
an unexpected-row message.

The importer reuses shared pharmaceutical form and ingredient
records. These findings are consistent with its normalization
and database collation behavior.

After explicitly normalizing the affected label comparisons,
all 189 rows matched the checked reference fields.

The original differences remain documented.
No corrections were applied to staging.

### Open source approval-date findings from SCRUM-144

| Sample ID | Recorded KUB approval date | Finding | Status |
|---|---|---|---|
| S01 (PAROL) | 2020-02-11 | Official approval date not independently confirmed | OPEN |
| S07 (AUGMENTIN) | 2024-12-24 | Source filename contains 25_12_2024; SCRUM-144 discrepancy D-01 | OPEN |
| S18 (TRAVAZOL) | 2020-01-14 | Official approval date not independently confirmed | OPEN |

The staged dates match the SCRUM-119 records. This confirms
import consistency, not independent approval-date accuracy.

SCRUM-144 reported matching source document hashes. The S01
KUB hash was also independently reproduced during this audit.

The filename alone is insufficient to establish an official
approval date. These findings remain open and require source
metadata confirmation. No source dates or review decisions
were modified.

Reference: [SCRUM-144 independent review record](../../fixtures/scrum-144/review-record.md)
and [SCRUM-144 Jira issue](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-144).

## 5. Repeat-import evidence

The SCRUM-127 evidence reported zero tracked products before
the initial import, 20 products after the initial import, and
no additional products after the identical repeat run.

It also reported 40 source references, 60 coverage records,
20 documented reviews and 29 verified ingredient rows.

The independent SCRUM-143 staging queries confirmed the resulting
counts and found no unexpected duplicates in the checked groups.

The importer was not rerun during this audit because staging
writes were outside the permitted scope.

## 6. Source-to-record example: S01

### Raw source

TITCK PAROL 500 mg tablet KUB, page 1, sections 1–3.

![S01 original source excerpt](S01-source-excerpt.png)

The original PDF was downloaded on 18 December 2026.
Its independently calculated SHA-256 matched the manifest
and the stored staging source hash:

    11bd44b901095994bec73f28f103a4bbe8318d9002dc406ed4a663826b8d0576

### Normalized record

Reference: [S01.json](../../samples/scrum-119/S01.json)

| Field | JSON record | Staging result |
|---|---|---|
| Product name | PAROL 500 mg tablet | PAROL 500 mg tablet |
| Active ingredient | parasetamol | parasetamol |
| Strength | 500 mg | 500 mg |
| Pharmaceutical form | Tablet | Tablet |
| Concentration basis | PER_UNIT_DOSE | PER_UNIT_DOSE |
| Route | ORAL | ORAL |
| Product status | DRAFT | DRAFT |
| Ingredient status | VERIFIED | VERIFIED |

SQL evidence: [S01-sql-evidence.tsv](S01-sql-evidence.tsv).

## 7. Limitations

This audit covers only the 20 curated SCRUM-119 products.
It cannot establish the full catalog accuracy target under NFR-2.1.

Only the S01 KUB PDF was downloaded and independently rehashed
during this audit. Other document hashes were reconciled against
the stored reference metadata.

The audit does not establish the medical accuracy or completeness
of clinical fields. Product-level DRAFT status remains unchanged.

Reviewer identities were excluded from the exported SQL output.
Review dates, outcomes, checked fields and reviewer presence
were checked. Live API smoke testing remains outside this audit.

SCRUM-90 must not be considered complete solely on this sample.

## 8. Evidence

- [Read-only count queries](01-counts.sql)
- [Redacted count results](01-counts.txt)
- [Read-only detail queries](02-details.sql)
- [Redacted detail results](02-details-redacted.tsv)
- [Expected payload hashes](expected-payload-hashes.txt)
- [Comparison script](compare.py)
- [Initial comparison](comparison-initial.txt)
- [Normalized comparison](comparison-normalized.txt)
- [S01 SQL evidence](S01-sql-evidence.tsv)

## 9. Related Jira records

- [SCRUM-143](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-143)
- [SCRUM-119](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-119)
- [SCRUM-127](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-127)
- [SCRUM-87](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-87)
- [SCRUM-90](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-90)

## Conclusion

The SCRUM-119 staging sample passed the scoped reconciliation
checks, with two documented label-normalization observations and three open source approval-date findings.
The results support use of this sample in the integrated
demonstration, subject to its documented limitations.

## 10. Reproducing the comparison

Payload SHA-256 hashes depend on the original JSON bytes.
Windows CRLF conversion can change these hashes without
changing the logical JSON content.

Use an LF checkout or extract the original committed files
directly from Git.

### Windows (PowerShell)

    $tmp = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    git -c core.autocrlf=false archive --format=zip --output="$tmp/audit.zip" HEAD samples/scrum-119 docs/scrum-143
    Expand-Archive "$tmp/audit.zip" -DestinationPath "$tmp/audit"
    Push-Location "$tmp/audit"
    python docs/scrum-143/compare.py docs/scrum-143/02-details-redacted.tsv --normalize-labels
    Pop-Location

### macOS / Linux

    tmp=$(mktemp -d)
    git archive --format=zip --output="$tmp/audit.zip" HEAD samples/scrum-119 docs/scrum-143
    unzip -q "$tmp/audit.zip" -d "$tmp/audit"
    (cd "$tmp/audit" && python3 docs/scrum-143/compare.py docs/scrum-143/02-details-redacted.tsv --normalize-labels)

Expected result: 189 compared records, 0 discrepancies.

Do not modify stored hashes or rerun the staging importer
to resolve checkout-related hash differences.
