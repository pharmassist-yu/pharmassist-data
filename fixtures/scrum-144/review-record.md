# SCRUM-144 — Independent Review Record

## 1. Review Information

- Task: SCRUM-144
- Plan reference: S6-18
- Prepared by: Hatice Kübra Pay
- Fixture version: 1.0.0
- Dataset version: scrum-119
- Dataset source commit: d96cc47bb8f34c14de01fee48b8e5a5eed239338
- Overall review status: APPROVED

Related files:

- [Versioned fixture pack](risk-scenarios.v1.json)
- [Expected results](expected-results.md)

The independent reviewer must not be the fixture author.
The reviewer should declare whether they are also
responsible for implementing the allergy assessment rule.

## 2. Review Objective

Independently verify the reference scenarios against the
original medication source documents before implementation
and subsequent test execution.

Expected outcomes must be evaluated independently of
the implementation.

## 3. Review Procedure

For each scenario, the reviewer should:

1. Open the original TİTCK KÜB document.
2. Verify the product name and active ingredients.
3. Confirm the document title, approval date, referenced
   sections and page numbers against the fixture.
4. Compare the synthetic patient input against the
   documented active ingredients.
5. Assess whether the expected allergy result is justified.
6. Verify that unavailable information is represented
   and communicated correctly.
7. Verify that the proposed message does not provide
   an unsupported medication safety guarantee.
8. Confirm that detected risks require their type and
   source reference to be displayed.
9. Confirm that all proposed assessment messages include
   the informational disclaimer required by FR-3.9.
10. Record the decision, reviewer name, review date,
    and any discrepancies.
11. Independently confirm the requirement descriptions against FR-3.6–3.9 in SoW p.30.

Optional: The reviewer may independently calculate
the source document SHA-256 using `shasum -a 256`
and record the result in the review notes.

Hash verification must not be marked as completed
unless it has actually been performed.

## 4. Case-Specific Review Checklist

### TC-01 — TRAVAZOL

- [ ] Confirm both active ingredients in KÜB Section 2.
- [ ] Verify the hypersensitivity contraindication in Section 4.3.
- [ ] Confirm the match with the second active ingredient.
- [ ] Confirm that the fixture requires the known allergy
      warning to remain visible despite unavailable checks.
- [ ] Confirm that the fixture requires the allergy risk type
      and source reference to be displayed.
- [ ] Review the proposed warning and disclaimer.

Source:
https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/kub.pdf_e9bb61d4-a10b-4a36-b0cd-156abaaef41f.pdf

### TC-02 — AUGMENTİN

- [ ] Confirm amoxicillin and clavulanic acid in Section 2.
- [ ] Review hypersensitivity contraindications in Section 4.3.
- [ ] Review allergy history warnings in Section 4.4.
- [ ] Confirm that Sections 4.3 and 4.4 both start on page 4,
      as recorded during preparation.
- [ ] Confirm that unknown allergy history is insufficient
      for a completed allergy assessment.
- [ ] Review the proposed warning and disclaimer.
- [ ] Investigate and resolve discrepancy D-01.

Source:
https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKBAUGMENTN500_25_12_2024.pdf

### TC-03 — PAROL

- [ ] Confirm parasetamol as the active ingredient in Section 2.
- [ ] Review the hypersensitivity contraindication in Section 4.3.
- [ ] Confirm the absence of a direct active ingredient match
      with the recorded amoxicillin allergy.
- [ ] Confirm that the fixture expects unverified pregnancy
      and lactation information to be excluded from the
      risk assessment.
- [ ] Confirm that the proposed result does not claim safety.
- [ ] Review the proposed informational message and disclaimer.

Source:
https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/T%C4%B0TCK%20Onayl%C4%B1%20K%C3%9CB%20PAROL%20500%20MG%20TB.pdf_db56edeb-d5f3-43be-8604-4770b34cc62f.pdf

## 5. Independent Review Decisions

| Case ID | Reviewer | Review date | Decision | Notes |
|---|---|---|---|---|
| TC-01 | Aycan Kurt | 2026-12-19 | APPROVED | Expected outcome confirmed. SHA-256 matched. Approval-date verification completed on 2026-12-19; see Section 6.1. |
| TC-02 | Aycan Kurt | 2026-12-19 | APPROVED | Expected outcome confirmed. SHA-256 matched. D-01 resolved by the 2026-12-19 source metadata check; see Section 6.1. |
| TC-03 | Aycan Kurt | 2026-12-19 | APPROVED | Expected outcome confirmed. SHA-256 matched. Approval-date verification completed on 2026-12-19; see Section 6.1. |

### Decision Mapping

| Review decision | JSON review.status | JSON case_status |
|---|---|---|
| PENDING_REVIEW | PENDING_REVIEW | READY_FOR_REVIEW |
| APPROVED | APPROVED | VERIFIED |
| CHANGES_REQUIRED | CHANGES_REQUIRED | CHANGES_REQUIRED |
| BLOCKED | BLOCKED | BLOCKED |

Definitions:

- APPROVED: The expected outcome is supported by reviewed evidence.
- CHANGES_REQUIRED: A discrepancy requires correction.
- BLOCKED: Available evidence is insufficient to validate the scenario.

For BLOCKED scenarios, `blocked_reason` must contain
a specific explanation.

After requested changes have been addressed, return the
scenario to READY_FOR_REVIEW and PENDING_REVIEW.

All disagreements must be resolved before the affected
scenario is handed off as an approved reference case.

The overall fixture review status may be changed to
APPROVED only when all required scenarios are approved.

## 6. Discrepancy and Resolution Log

| ID | Case ID | Finding | Required action | Status |
|---|---|---|---|---|
| D-01 | TC-02 | The dataset records the document approval date as 2024-12-24, while the source filename contains 25_12_2024. | TİTCK's official KÜB approval date field confirms 2024-12-24 for the matching document URL. The filename date is not the official approval date. See Section 6.1. | RESOLVED |

The filename alone is not sufficient to establish
the official document approval date.

The approval-date findings from the independent review were addressed in the follow-up below.

The original source dataset and its review decisions
must remain unchanged as part of this task.

### 6.1. Official KÜB Approval-Date Verification

- Verification date: 2026-12-19
- Verified by: Hatice Kübra Pay (fixture author)
- Official source: [TİTCK KÜB/KT Listesi](https://www.titck.gov.tr/kubkt)
- Evidence field: KÜB ONAY TARİHİ

| Case ID | Sample ID | Product | SCRUM-119 date | Official approval date | KÜB document | Result |
|---|---|---|---|---|---|---|
| TC-01 | S18 | TRAVAZOL %1+%0,1 krem | 2020-01-14 | 2020-01-14 | [TİTCK PDF](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/kub.pdf_e9bb61d4-a10b-4a36-b0cd-156abaaef41f.pdf) | VERIFIED |
| TC-02 | S07 | AUGMENTİN 500 mg/125 mg film kaplı tablet | 2024-12-24 | 2024-12-24 | [TİTCK PDF](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKBAUGMENTN500_25_12_2024.pdf) | VERIFIED |
| TC-03 | S01 | PAROL 500 mg tablet | 2020-02-11 | 2020-02-11 | [TİTCK PDF](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/T%C4%B0TCK%20Onayl%C4%B1%20K%C3%9CB%20PAROL%20500%20MG%20TB.pdf_db56edeb-d5f3-43be-8604-4770b34cc62f.pdf) | VERIFIED |

All three official listing entries were checked manually.
Their KÜB document URLs match the SCRUM-119 source URLs.

For D-01, the official listing confirms 2024-12-24 despite
the filename containing 25_12_2024. The recorded dataset
date is correct and has been retained.

The date-verification follow-up did not modify the source dataset,
document hashes or fixture content. Independent reviewer Aycan Kurt
confirmed the final approval of all three scenarios on 2026-12-19.

## 7. Preliminary Technical Verification

The following checks were completed during preparation
with AI assistance:

- JSON syntax validation.
- Confirmation of three distinct reference scenarios.
- Comparison of product names and active ingredients
  against the pinned SCRUM-119 dataset.
- Confirmation of individual active ingredient
  verification statuses.
- Comparison of clinical section coverage values.
- Comparison of source URLs, document titles,
  recorded dates and recorded SHA-256 values.
- Comparison of proposed message text between the
  JSON fixture and expected-results document.

The tracked SCRUM-119 source files were compared against
the recorded dataset source commit.

Verification command:

    git diff --stat d96cc47bb8f34c14de01fee48b8e5a5eed239338 -- samples/scrum-119/

Result: No tracked file differences were reported.

The original KÜB documents were inspected during fixture
preparation using AI-assisted reading of relevant sections.
Section-to-page mappings were recorded based on this
preparatory inspection.

AI assistance was also used to draft the fixture scenarios
and supporting documentation.

This preparatory work does not constitute independent
review by a second team member.

The recorded source hashes were inherited from the dataset.
They have not been independently recalculated in this task.

The actual deployed dataset version has not yet been verified.

## 8. Known Gaps and SCRUM-145 Handoff

The three primary scenarios address the requested
reference scenario categories.

Additional conditions for follow-up testing:

| Test condition | Purpose | Status |
|---|---|---|
| Known allergy history with an empty allergy list | Distinguish an explicitly empty list from unknown information | Planned |
| Case and Turkish character normalization | Check matching across capitalization and Turkish I/İ/ı/i variants | Requires developer clarification |
| Multiple recorded allergies | Verify that all recorded allergies are evaluated | Planned |
| Missing source information | Verify that source unavailability is communicated without suppressing established warnings | Pending test environment definition |

The missing-source test must use an isolated test
condition. Original source records and review decisions
must not be modified.

These conditions are handed off to SCRUM-145.
They are not additional primary SCRUM-144 reference cases.

## 9. Developer Handoff Notes

- Preserve confirmed allergy warnings when other checks
  are unavailable.
- Communicate unavailable checks separately.
- Distinguish unknown allergy history from an explicitly
  empty allergy list.
- Exclude unverified clinical fields from risk assessment.
- Evaluate every active ingredient in combination products.
- Clarify case normalization and Turkish locale handling.
- Display the detected risk type and its source reference.
- Include the informational disclaimer in every assessment.
- Never interpret a no-match result as a medication
  safety guarantee.
- Adapt the logical fixture fields to the actual API
  contract when implementation becomes available.

## 10. Requirement Review

The applicable SoW requirements include:

- FR-3.6: Detected risk type and source reference.
- FR-3.7: Preservation of detected risks and communication
  of unavailable checks.
- FR-3.8: No medication safety guarantee when no risk is found.
- FR-3.9: Informational disclaimer for every assessment result.

These requirements are reflected in the proposed fixture
expectations and expected-result table.

Implementation compliance will be assessed under SCRUM-145.

## 11. Final Review Approval

- Independent reviewer: Aycan Kurt
- Reviewer is also the rule developer: No
- Initial review date: 2026-12-15
- Final approval date: 2026-12-19
- Unresolved discrepancies: None
- Final fixture approval: APPROVED

All three expected allergy assessment outcomes were independently checked against the original TİTCK KÜB documents and found correct within the defined scope.

All three SHA-256 hashes matched the recorded dataset values.

The approval dates could not be confirmed during the original independent review on 2026-12-15. The subsequent official TİTCK listing check on 2026-12-19 confirmed all three recorded dates, as documented in Section 6.1.

PR #11 was approved within the Sprint 6 scope. The approval-date follow-up is complete. On 2026-12-19, independent reviewer Aycan Kurt approved all three scenarios. Final approval is recorded in PR #14.