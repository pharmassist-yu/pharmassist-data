# SCRUM-119 medication sample dataset

This directory contains 20 medication product records for testing the PharmAssist MySQL import. Each product has one JSON file with a stable `sample_id`. The initial five records are `S01`, `S02`, `S03`, `S07`, and `S08`.

## Sources and verification

- Reused the SCRUM-108 extraction outputs and source links for selected existing samples. [Original source list](../sample_documents.csv).
- Added six products (`S17`–`S22`) using the official TİTCK KÜB and KT listings. [Additional source list](new_source_documents.csv).
- Compared the product name, active ingredients, strength and its basis, pharmaceutical form, and administration route with the source documents. Each record includes its source links, document metadata, SHA-256 hashes, and review dates.
- Preserved the original sample IDs. `S06` was deferred pending a scope decision on professionally administered products. `S12` was excluded because the source list identifies it as an older document for the product represented by `S10`.

## Import test and limitations

Ayfernaz reported that all five initial records imported into local MySQL. Repeating the import did not create duplicates, and both AUGMENTİN strengths were stored as separate products. Her result covers the initial five records.

`DRAFT` is the record-level status. The core fields have individual verification statuses. Clinical fields such as pregnancy, breastfeeding, interactions, and contraindications have limited coverage in this sample. A `null` value means the sample does not provide that information.
