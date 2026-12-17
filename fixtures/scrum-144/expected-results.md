# SCRUM-144 — Expected Results

## 1. Reference Information

- Plan reference: S6-18
- Fixture version: 1.0.0
- Dataset version: scrum-119
- Dataset source commit: d96cc47bb8f34c14de01fee48b8e5a5eed239338
- Fixture pack: [risk-scenarios.v1.json](risk-scenarios.v1.json)
- Review status: Pending independent review
- Assessment scope: Direct active ingredient allergy matching

The actual deployed dataset version has not yet been verified.
All patient profiles used in this fixture pack are synthetic.

## 2. Expected-Result Table

| Case ID | Product | Patient allergy input | Expected result | Warning required | Message type | Required behavior |
|---|---|---|---|---|---|---|
| TC-01 | S18 - TRAVAZOL %1+%0,1 krem | Diflukortolon valerat | MATCH | Yes | WARNING | Display the confirmed allergy warning and communicate unavailable checks. |
| TC-02 | S07 - AUGMENTİN 500 mg/125 mg | Unknown allergy history | INSUFFICIENT_DATA | Yes | WARNING | Communicate that the allergy assessment cannot be completed. |
| TC-03 | S01 - PAROL 500 mg | Amoksisilin | NO_MATCH | No | INFO | Report no direct match within the checked scope without claiming medication safety. |

TC-03 requires an informational message even though
an allergy warning is not required.

## 3. Unavailable Checks

| Case ID | Check | Dataset coverage | Reason |
|---|---|---|---|
| TC-01 | PREGNANCY_LACTATION | NOT_EXTRACTED | Patient status not provided and clinical data not extracted |
| TC-01 | INTERACTIONS | NOT_EXTRACTED | Patient medication list not provided and clinical data not extracted |
| TC-01 | CONTRAINDICATIONS | NOT_EXTRACTED | Clinical data not extracted |
| TC-02 | ALLERGY | null | Patient allergy history unknown; product active ingredients verified |
| TC-02 | PREGNANCY_LACTATION | NOT_EXTRACTED | Patient status not provided and clinical data not extracted |
| TC-02 | INTERACTIONS | NOT_EXTRACTED | Patient medication list not provided and clinical data not extracted |
| TC-02 | CONTRAINDICATIONS | NOT_EXTRACTED | Clinical data not extracted |
| TC-03 | PREGNANCY_LACTATION | EXTRACTED_UNVERIFIED | Patient status not provided and extracted clinical data not verified |
| TC-03 | INTERACTIONS | NOT_EXTRACTED | Patient medication list not provided and clinical data not extracted |
| TC-03 | CONTRAINDICATIONS | NOT_EXTRACTED | Clinical data not extracted |

## 4. Field Conventions

- `risk_type` identifies the detected risk category.
  `null` means no risk category was identified within
  the check, including when the assessment was incomplete.
- `source_reference_required: true` requires the source
  reference of a detected risk to be displayed (FR-3.6).
- `allergies: null` with `UNKNOWN` status means the
  patient's allergy history is unknown.
- `allergies: []` with `KNOWN` status represents an
  explicitly reported absence of known allergies
  (not used in current fixtures; see Section 9).
- `matched_ingredients: null` means the allergy
  check could not be completed.
- `matched_ingredients: []` means the check was
  performed without identifying a direct match.
- `medication_list: null` means the medication list
  was not provided.
- `pregnancy_lactation_status: NOT_PROVIDED` means
  the relevant patient information is unavailable.
- `dataset_coverage: null` in TC-02 means that the
  allergy check is unavailable because of missing
  patient input.
- `NOT_EXTRACTED` means the clinical information is
  unavailable in the structured dataset.
- `EXTRACTED_UNVERIFIED` means information has been
  extracted but has not been verified.
- `warning_required: false` does not mean that the
  medication is safe.
- `informational_message_required: true` requires
  an informational result to be communicated.

These fields define logical fixture expectations.
They do not prescribe the final API response format.

## 5. Proposed User-Facing Messages

### TC-01 — WARNING

> Seçilen ürün, profilinizde kayıtlı alerjen olan diflukortolon valerat içermektedir. Diğer klinik risk kontrolleri tamamlanamamıştır. Bu değerlendirme bilgilendirme amaçlıdır ve doktor veya eczacı tavsiyesinin yerini tutmaz.

### TC-02 — WARNING

> Alerji geçmişiniz hakkında yeterli bilgi bulunmadığından alerji riski değerlendirilemedi. Diğer klinik risk kontrolleri tamamlanamamıştır. Bu değerlendirme bilgilendirme amaçlıdır ve doktor veya eczacı tavsiyesinin yerini tutmaz.

### TC-03 — INFO

> Kontrol edilen etken maddeler ile kayıtlı alerjileriniz arasında doğrudan eşleşme bulunamadı. Bu sonuç ilacın güvenli olduğunu garanti etmez. Diğer klinik risk kontrolleri tamamlanamamıştır. Bu değerlendirme bilgilendirme amaçlıdır ve doktor veya eczacı tavsiyesinin yerini tutmaz.

The proposed messages match the JSON fixture.
Final wording is subject to requirement and independent review.

## 6. Pass Criteria

### TC-01

- The allergy result is MATCH.
- The matched ingredient is Diflukortolon valerat.
- The match is found on the second active ingredient
  of a combination product.
- A warning is displayed.
- The detected risk type (ALLERGY) and its source
  reference are displayed (SoW FR-3.6).
- Unavailable clinical checks do not suppress the
  confirmed allergy warning.
- No general medication safety claim is made.

### TC-02

- The allergy result is INSUFFICIENT_DATA.
- Unknown allergy history is not interpreted as
  an absence of known allergies.
- Matched ingredients remain unknown.
- An insufficient information warning is displayed.
- Unavailable clinical checks are communicated.
- No general medication safety claim is made.

### TC-03

- The allergy result is NO_MATCH within the defined scope.
- No matched active ingredients are returned.
- An informational message is displayed.
- The extracted but unverified pregnancy and lactation
  information for S01 is not used in the risk assessment
  or presented as a verified clinical result.
- Unavailable clinical checks are communicated.
- No general medication safety claim is made.

## 7. Source Traceability

| Case ID | Source | Sections | Pages |
|---|---|---|---|
| TC-01 | TRAVAZOL KUB | 2, 4.3 | 1, 2 |
| TC-02 | AUGMENTİN KUB | 2, 4.3, 4.4 | 1, 4 |
| TC-03 | PAROL KUB | 2, 4.3 | 1, 2 |

Source URLs, document dates, recorded SHA-256 values,
and section-to-page mappings are included in the JSON fixture.

The recorded hashes are inherited from the source dataset
and have not been independently recalculated in this task.

## 8. Requirement Traceability

- SoW FR-3.1 and FR-3.6–3.9, p.30
- SoW Section 7.5, p.39
- SoW Sections 11.2 and 11.4, pp.50–52
- Related issues: SCRUM-87, SCRUM-92, SCRUM-119
- Follow-up execution: SCRUM-145

## 9. Known Gaps and SCRUM-145 Handoff

The following additional test conditions are not covered
by the three primary reference scenarios:

- Known allergy history with an explicitly empty allergy list.
- Case-insensitive matching and Turkish character normalization.
- Multiple recorded allergies with a single matching ingredient.
- Missing source information in an isolated test environment.

These conditions are recorded for follow-up validation
under SCRUM-145.

The missing-source condition requires clarification with
the developer before execution. Original dataset records
and source metadata must remain unchanged.

See [review-record.md](review-record.md) for the
independent review and handoff record.

## 10. Limitations

The three scenarios provide reference expectations for
the initial direct active ingredient allergy assessment.

Excipient allergy matching, cross-reactivity, salt-form
equivalence and full clinical risk assessment are outside
the defined fixture scope.

The scenarios do not establish clinical effectiveness,
statistical accuracy or complete medication safety.

Independent review is required before accepting the
scenarios as verified reference cases.