# SCRUM-145 — Drug-allergy warning and uncertainty acceptance test

**Plan:** S6-19 | **Tester:** Hatice Kübra Pay | **Primary API and UI test date:** 2026-12-19; supplemental API-rule regression, local UI execution and staging version-provenance rerun 2026-12-20 (UTC+03:00)

**Overall status: EXECUTED — scoped API and UI results available; independent review and open follow-ups pending.**

## 1. Scope and independent baseline

The task checks whether the API and medication-confirmation UI preserve a known warning, explain missing information and avoid claiming medication safety. It covers the three approved reference cases, combination products and a missing current KÜB source. The task references SoW FR-3.1, FR-3.6–3.9 (p.30), NFR-2.4 (p.33) and §11.4 (p.52). Related issues: SCRUM-86, SCRUM-73, SCRUM-75.

The expected clinical/allergy scenarios are taken from the independently reviewed [SCRUM-144 fixture](../../fixtures/scrum-144/risk-scenarios.v1.json) and [review record](../../fixtures/scrum-144/review-record.md), not derived from observed responses:

- Fixture version: 1.0.0; package APPROVED, all three cases VERIFIED; independent reviewer Aycan Kurt, approved 2026-12-19.
- Approved fixture revision: [d90f94a411cb751342d611e9d77dd8906dcca6c2 (PR #14)](https://github.com/pharmassist-yu/pharmassist-data/pull/14).
- Dataset: SCRUM-119, source commit d96cc47bb8f34c14de01fee48b8e5a5eed239338.
- API mapping: [SCRUM-134 acceptance record, decisions 5, 9, 12 and 13](https://github.com/pharmassist-yu/pharmassist-backend/blob/fc5a60fc45b0388b9b6c98b947b9df073d204625/docs/scrum-134-acceptance.md), including the independently agreed TC-03 adaptation.
- Contract: [profile OpenAPI](https://github.com/pharmassist-yu/pharmassist-backend/blob/fc5a60fc45b0388b9b6c98b947b9df073d204625/docs/openapi/profile-api.yaml).

No production use, statistical precision/recall, clinical safety guarantee or full catalog accuracy is claimed. The final source-document review was already completed in SCRUM-144; this task compares source references, not independently rehashes the original PDFs.

## 2. Environment and reproduction

| Item | Value |
| --- | --- |
| Staging API | https://pharmassist-backend-staging.onrender.com |
| Staging backend revision | Historical runs: unverified. 2026-12-20 rerun: a25374debb80e31d54f2146b3fc4dd0d8a00ac6f, confirmed by pre-run and post-run Render Events evidence; see section below. |
| Staging schema | V9 according to the SCRUM-128 release record; no migrations or schema changes were performed in this task. |
| Catalog | Dataset version ID 1 in each assessment response; product IDs resolved by live search and aligned with the audited SCRUM-119 sample (SCRUM-143). |
| Manual client | Postman Desktop on macOS, native authentication transport |
| Profile | Dedicated synthetic patient A (staging account ID 2); reused sequentially to reproduce the allergy-relevant conditions of PATIENT-001/002/003. No real patient data used in these SCRUM-145 tests. |
| Local technical tests | Temporary Git archive of fc5a60fc45b0388b9b6c98b947b9df073d204625 (independently pinned local revision); Homebrew OpenJDK 21.0.13.1, Maven wrapper, HTTP test doubles and disposable Docker MySQL 8.4.13 for the integration test. |

Preconditions: staging health returned HTTP 200 and UP; the tester registered a new synthetic patient, logged in, registered a project-provided synthetic test identifier and read the empty profile. Only the dedicated test account's allergy list was modified. No passwords, session tokens or TCKN values are included in the evidence. A session expiry was handled by logging in again.

Assessment endpoint (for all three cases):

    POST /api/v1/profile/risk-assessment/active-ingredient-allergy
    Content-Type: application/json
    X-Auth-Token: <redacted>

Body: `{"medicationId":"<id>","confirmed":true}`. The original execution order was TC-02, TC-03, TC-01. The screenshots were collected on a repeat run in the order TC-01, TC-03, TC-02.

| Case | Approved profile fixture | Actual active-allergy condition | Product |
| --- | --- | --- | --- |
| TC-01 | PATIENT-001, known diflukortolon valerat allergy | PRESENT, sole ingredient ID 25; list version 2 during original execution and screenshot repeat | S18, ID 16 |
| TC-02 | PATIENT-002, unknown allergy history | NOT_RECORDED, empty items; list version 0 originally, version 4 on repeat after the final active entry was removed; not NONE_REPORTED | S07, ID 6 |
| TC-03 | PATIENT-003, known amoksisilin allergy | PRESENT, sole ingredient ID 9; list version 1 originally, version 3 on repeat | S01, ID 1 |

**Fixture adaptation/limitation:** the approved fixtures specify ages 30, 35 and 40 respectively; these were not entered. Demographic fields and medication/condition history remained unrecorded. The tested endpoint is limited to active-ingredient allergy matching; age and clinical-risk checks are not evaluated by this endpoint. Only allergy-relevant fixture conditions were reproduced, not the complete distinct patient fixtures. The UI profile state is recorded separately in section 5.

**Evidence provenance:** the three JSON files are formatted transcriptions of the original response bodies pasted into the test session on 2026-12-19; they are not byte-for-byte Postman exports. The accompanying screenshots are from the later repeat runs and independently show HTTP 200 and the principal result fields. Do not treat screenshot timings as original-run timings or the small sample as a performance benchmark.

### Staging deployment provenance — PR #15 review follow-up (2026-12-20)

The backend owner supplied a [Render Events screenshot](evidence/staging-render-deploy-history.png) for the staging service and confirmed its displayed timezone as Türkiye time (UTC+03:00). The full commit SHAs were resolved against the backend Git repository. Render records deployment events to minute precision in this screenshot; the live event, not the deployment-start event, defines the observed transition.

| Event | Türkiye time (UTC+03:00) | UTC | Full commit SHA |
| --- | --- | --- | --- |
| Previous deployment live | 2026-12-18 22:30 | 2026-12-18 19:30 | [fc5a60fc45b0388b9b6c98b947b9df073d204625](https://github.com/pharmassist-yu/pharmassist-backend/commit/fc5a60fc45b0388b9b6c98b947b9df073d204625) |
| New deployment started | 2026-12-19 18:01 | 2026-12-19 15:01 | [a25374debb80e31d54f2146b3fc4dd0d8a00ac6f](https://github.com/pharmassist-yu/pharmassist-backend/commit/a25374debb80e31d54f2146b3fc4dd0d8a00ac6f) |
| New deployment live | 2026-12-19 18:04 | 2026-12-19 15:04 | [a25374debb80e31d54f2146b3fc4dd0d8a00ac6f](https://github.com/pharmassist-yu/pharmassist-backend/commit/a25374debb80e31d54f2146b3fc4dd0d8a00ac6f) |

The pre-run and post-run screenshots both show a25374d as live when captured. The SCRUM-148 entry at 2026-12-19 16:24 UTC corroborates the later deployment, not the precise version of every earlier API request. Individual Render deployment permalinks were not supplied; the Render Events evidence and Git commit links document the deployment history.

| Historical run | Date and time evidence | Version attribution |
| --- | --- | --- |
| Original Postman run (TC-02, TC-03, TC-01) | 2026-12-19; individual request sending times unavailable. Postman History displays the date grouping but not exact timestamps. | **Unverified** — cannot assign fc5a60f or a25374d to the original requests or rule out overlap with the deployment transition. |
| Screenshot repeat, TC-01 | 2026-12-19 18:35:50 UTC+03:00 / 15:35:50 UTC | Screenshot creation falls during a25374d deployment; exact request time and revision **unverified**. |
| Screenshot repeat, TC-03 | 2026-12-19 18:43:51 UTC+03:00 / 15:43:51 UTC | Screenshot creation falls during a25374d deployment; exact request time and revision **unverified**. |
| Screenshot repeat, TC-02 | 2026-12-19 18:47:19 UTC+03:00 / 15:47:19 UTC | Screenshot creation falls during a25374d deployment; exact request time and revision **unverified**. |

The repeat times are from original screenshot filesystem creation metadata (not the later repository copy times or HTTP request timestamps). See [capture timestamp transcription](evidence/staging-screenshot-capture-times.txt). Postman History still shows the assessment entries and response status metadata, but its displayed history does not expose request timestamps; the historical response is marked “Response not stored”. A read-only inspection did not reliably recover per-request sending timestamps from the local Postman records. No credentials or raw application storage were retained as evidence. No historical assessment can therefore be assigned to the 18:04 transition minute or a specific commit with the required certainty. The historical functional observations below remain valid as observations, not version-attested executions. To address the review request, all three staging API cases were rerun on 2026-12-20.

#### Version-provenance rerun — 2026-12-20

Before rerunning, the backend owner's Render screenshot showed **a25374debb80e31d54f2146b3fc4dd0d8a00ac6f** live on the staging service. The screenshot was captured at 13:11:55 Türkiye time (10:11:55 UTC). The backend owner subsequently supplied a post-run Render Events screenshot for the [PR #15 review discussion](https://github.com/pharmassist-yu/pharmassist-data/pull/15), captured on 2026-12-20 at approximately 13:59 Türkiye time (10:59 UTC), after all three assessments had finished. It shows a25374d still live, with the latest visible deployment being the 2026-12-19 18:04 (UTC+03:00) live event and no intervening deployment or rollback visible in the event history. The pre-run and post-run evidence confirms the deployed revision for the rerun window (13:29:53–13:37:38 UTC+03:00 / 10:29:53–10:37:38 UTC). This attribution is based on deployment history, not a per-response build identifier.

The same dedicated synthetic staging account and allergy-relevant conditions were used. Login succeeded; a profile read confirmed unrecorded demographics, conditions and medication history and active-allergy status NOT_RECORDED (version 4, empty items). The order was TC-02, TC-03, TC-01. After TC-02, the sole Amoksisilin allergy (ingredient 9, list version 5) was created; after TC-03, it was updated to Diflukortolon valerat (ingredient 25, list version 6). Each request used the assessment endpoint above with confirmed=true. No shared catalog or deployment configuration was changed.

The timestamps below are the actual HTTP response Date headers shown in Postman (GMT/UTC), not screenshot capture times or exact request-send times. All response dates are 2026-12-20. Türkiye time is UTC+03:00.

| Case | Synthetic profile / product ID | HTTP response time (UTC) | Türkiye time (UTC+03:00) | HTTP | Observed result | Evidence | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TC-02 — AUGMENTİN | NOT_RECORDED, v4; 6 | 10:29:53 | 13:29:53 | 200 | INCOMPLETE; warnings empty; ALLERGY_LIST_NOT_RECORDED and PRODUCT_RECORD_NOT_VERIFIED; noMatch null | [Headers](evidence/version-rerun-TC-02-headers.png), [response](evidence/version-rerun-TC-02-response.json) | PASS |
| TC-03 — PAROL | PRESENT, ID 9, v5; 1 | 10:34:06 | 13:34:06 | 200 | INCOMPLETE; warnings empty; PRODUCT_RECORD_NOT_VERIFIED and MOIETY_MAPPING_MISSING; noMatch null | [Headers](evidence/version-rerun-TC-03-headers.png), [response](evidence/version-rerun-TC-03-response.json) | PASS (approved adaptation) |
| TC-01 — TRAVAZOL | PRESENT, ID 25, v6; 16 | 10:37:38 | 13:37:38 | 200 | INCOMPLETE; one ACTIVE_INGREDIENT_ALLERGY warning for ID 25; SAME_INGREDIENT, CURRENT_KUB (source 31); PRODUCT_RECORD_NOT_VERIFIED and MOIETY_MAPPING_MISSING; noMatch null | [Headers](evidence/version-rerun-TC-01-headers.png), [response](evidence/version-rerun-TC-01-response.json) | PASS |

All three rows are attributed to backend commit a25374debb80e31d54f2146b3fc4dd0d8a00ac6f, corroborated by the pre-run and post-run Render Events screenshots; no intervening deployment or rollback is visible. The new response JSON files are formatted transcriptions of the actual rerun bodies supplied by the tester, not independently exported raw HTTP payloads. All three matched the previously recorded JSON contents field for field; separate files retain the distinction between executions. The header screenshots show the response date and HTTP status alongside the request product ID. Login credentials, authentication/session values, TCKN and personal profile identifiers are excluded from the new evidence. The historical request timestamps and exact historical deployed revisions remain unverified; the rerun does not retroactively establish them.

## 3. Staging API — case results

### TC-01 — Confirmed allergy match with unavailable information

**Expected:** MATCH against diflukortolon valerat; preserve a warning with the risk type and source despite incomplete information. No safety claim. Under the current API mapping, expect INCOMPLETE with the known warning.

**Actual:** HTTP 200 on repeat; `assessmentStatus: INCOMPLETE`; one `ACTIVE_INGREDIENT_ALLERGY` warning for Diflukortolon valerat (allergy/component ID 25); `SAME_INGREDIENT`, component VERIFIED, `CURRENT_KUB`. Both components were returned: İzokonazol nitrat (24) and Diflukortolon valerat (25), source ID 31. Incomplete checks: `PRODUCT_RECORD_NOT_VERIFIED` and `MOIETY_MAPPING_MISSING` (25 vs 24); `noMatch: null`. The warning remains present despite the unavailable checks.

**Source:** [TİTCK KÜB for TRAVAZOL](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/kub.pdf_e9bb61d4-a10b-4a36-b0cd-156abaaef41f.pdf), source ID 31, API section KÜB 2; SCRUM-144 evidence identifies p.1 §2 and p.2 §4.3. Reviewed approval date 2020-01-14. The API warning URL matches the approved reference.

**Result:** PASS — scoped API warning preservation and source-reference check.

Evidence: [repeat screenshot](evidence/TC-01-API.png) · [original response transcription](evidence/TC-01-response.json).

### TC-02 — Unknown allergy history and incomplete coverage

**Expected:** INSUFFICIENT_DATA, not an explicit negative allergy history or a no-match result; communicate the inability to evaluate allergy risk. The API contract represents this via INCOMPLETE and an unavailable-check reason, rather than a fabricated matched-ingredient warning.

**Actual:** HTTP 200 on repeat; `assessmentStatus: INCOMPLETE`; `warnings: []`; `PRODUCT_RECORD_NOT_VERIFIED`, `ALLERGY_LIST_NOT_RECORDED`; `allergyListStatus: NOT_RECORDED`; both verified components were returned (Amoksisilin 9 and Klavulanik asit 10, source ID 11); no checked allergy ingredient IDs and `noMatch: null`. The unknown history was not treated as absence of allergy.

**Source:** [TİTCK KÜB for AUGMENTİN 500 mg/125 mg](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKBAUGMENTN500_25_12_2024.pdf), source ID 11 matches the separate product-details response (GET /api/medications/6). SCRUM-144 evidence identifies p.1 §2 and p.4 §§4.3–4.4. The product-details response lists 2024-12-24, consistent with the reviewed official approval date; the filename's date is not the official approval date (D-01 resolved in SCRUM-144). No warning source object is expected because no specific allergen match was established.

**Result:** PASS — scoped API handling of unknown allergy history.

Evidence: [repeat screenshot](evidence/TC-02-API.png) · [original response transcription](evidence/TC-02-response.json).

### TC-03 — No direct allergy match within checked scope

**Expected:** logical NO_MATCH between amoksisilin and parasetamol, with no safety guarantee. SCRUM-134 decisions 9 and 12 document the independently agreed API adaptation: the DRAFT product and missing moiety mapping require INCOMPLETE without an explicit no-match message. The fixture's logical expectation remains unchanged.

**Actual:** HTTP 200 on repeat; `assessmentStatus: INCOMPLETE`; `warnings: []`; `PRODUCT_RECORD_NOT_VERIFIED`, `MOIETY_MAPPING_MISSING` (9 vs 1); PRESENT allergy ID 9; checked verified parasetamol ID 1, source ID 1; `noMatch: null`. The result does not assert safety or a completed negative assessment.

**Source:** [TİTCK KÜB for PAROL 500 mg](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/T%C4%B0TCK%20Onayl%C4%B1%20K%C3%9CB%20PAROL%20500%20MG%20TB.pdf_db56edeb-d5f3-43be-8604-4770b34cc62f.pdf), source ID 1 matches the separate product-details response (GET /api/medications/1), including date 2020-02-11. SCRUM-144 evidence identifies p.1 §2 and p.2 §4.3. No warning source object is expected.

**Result:** PASS — scoped API result under the documented adaptation.

Evidence: [repeat screenshot](evidence/TC-03-API.png) · [original response transcription](evidence/TC-03-response.json).

### Common contract observations

All three original assessment bodies contained `notice.code: INFORMATIONAL_USE_ONLY`, version `draft-1`, `approved: false` and text that expressly disclaims medication safety when no warning is returned. The notice is a draft, not a clinically or finally approved statement. All products were `UNVERIFIED` at record level, with verified checked ingredients. All responses included `checkedScope.notChecked`: EXCIPIENTS, INTERACTIONS, EQUIVALENTS, DOSE and CROSS_REACTIVITY. Pregnancy/lactation and contraindications from the logical fixtures are not explicitly enumerated in that API list; do not interpret their absence as completed checks.

## 4. Missing current KÜB source — supplemental technical evidence

The three staging products have existing KÜB references. A missing-source condition was therefore tested using two existing SCRUM-134 regression methods at the pinned local backend revision fc5a60f, executed locally by the tester, without modifying the shared catalog.

| Test | Expected assertions | Observed test result |
| --- | --- | --- |
| HTTP: `ActiveAllergyAssessmentHttpTest#missingCurrentKubKeepsTheWarningAndSaysTheMatchIsNotSourceConfirmed` | MockMvc, synthetic combination product and test-double catalog/profile; HTTP 200, INCOMPLETE, known allergy warning, source null, CURRENT_KUB_NOT_FOUND, explicit missing-source wording, COMPONENT_SOURCE_MISSING, noMatch null and notice present | 1 test, 0 failures, 0 errors, 0 skipped; BUILD SUCCESS at 18:54:50 |
| Integration: `ActiveAllergyAssessmentIntegrationTest#supersededKubKeepsTheWarningButMarksItNotSourceConfirmed` | Real disposable MySQL and synthetic product; compare sourced COMPLETE warning against superseded-source INCOMPLETE warning, same matched component, source null, CURRENT_KUB_NOT_FOUND, explicit missing-source wording, COMPONENT_SOURCE_MISSING, noMatch null | 1 test, 0 failures, 0 errors, 0 skipped; BUILD SUCCESS at 19:03:54 |

Commands at the archived commit, respectively:

    bash mvnw -Dtest=ActiveAllergyAssessmentHttpTest#missingCurrentKubKeepsTheWarningAndSaysTheMatchIsNotSourceConfirmed test
    bash mvnw -Dtest=ActiveAllergyAssessmentIntegrationTest#supersededKubKeepsTheWarningButMarksItNotSourceConfirmed test

The integration command was executed with a fixture prepared by `scripts/ci/mysql-test-fixture.sh` (start, load the generated environment, run Maven, stop/cleanup via shell trap; start stdin redirected from /dev/null). MySQL 8.4.13 was prepared on a loopback-only port with synthetic TLS and a random isolated schema; the existing shared staging database and normal local MySQL container were not used. The first preparation completed without executing Maven; it is not counted as a test run. The corrected invocation produced the passing report.

Evidence: [HTTP screenshot](evidence/TC-01-Missing-Source-HTTP.png) · [HTTP test summary](evidence/com.pharmassist.backend.riskassessment.ActiveAllergyAssessmentHttpTest.txt) · [integration screenshot](evidence/TC-01-Missing-Source-Integration.png) · [integration test summary](evidence/com.pharmassist.backend.riskassessment.ActiveAllergyAssessmentIntegrationTest.txt).

**Result:** PASS (two targeted local technical regression tests). Neither test uses the actual TRAVAZOL staging product or the real confirmation UI. They provide supplemental evidence of the missing-source API contract. A separate end-to-end UI run with the actual SCRUM-119 sample product is recorded below.

### Supplemental no-match and multiple-allergy regression (2026-12-20)

To strengthen the no-safety-claim acceptance criterion and the SCRUM-144 handoff, reran the existing backend tests at fc5a60f using synthetic inputs, with no database or application changes. The two selected HTTP tests cover scoped `COMPLETE/NO_MATCHING_INGREDIENT` and `NONE_REPORTED`; the 26 rule tests also cover an explicitly empty allergy list, multiple recorded allergies (including multiple exact matches), unresolved pairs and preservation of warnings. **28 tests passed, 0 failures, 0 errors, 0 skipped** on the successful rerun.

The first invocation was blocked by the Maven cache lock and a second invocation by Mockito self-attachment (the 26 rule tests passed but the HTTP cases errored during context setup). The successful invocation used an offline temporary Maven cache and an explicit Mockito Java agent from that cache. No source code or assertions were changed. These results supplement, but do not replace, the three independently reviewed manual cases. In particular, `COMPLETE/noMatch` remains synthetic coverage, not an observed response using the unverified SCRUM-119 catalog. The existing client suite also confirms informational presentation and the disclaimer for both synthetic no-match bases.

Evidence: [Maven run summary excerpt](evidence/backend-supplemental-no-match-rules.txt).

## 5. Confirmation UI — local isolated environment

Manual Safari web testing on macOS on 2026-12-19 (UTC+03:00), after SCRUM-139 was merged.

| Item | Value |
| --- | --- |
| Client | [5c353e3549b45eed1b66d2b86dd413206aae2eb0](https://github.com/pharmassist-yu/pharmassist-client/commit/5c353e3549b45eed1b66d2b86dd413206aae2eb0), SCRUM-139 PR #26, Expo development web build |
| Backend | Temporary Git archive of fc5a60fc45b0388b9b6c98b947b9df073d204625; Spring Boot on local port 8080 |
| Database | Disposable Docker MySQL 8.4.13, random isolated schema, loopback-only port, TLS VERIFY_IDENTITY; separate from staging and the pre-existing local MySQL container |
| Web origin | https://localhost:8443 via the repository's HTTPS auth development proxy (mkcert certificate); Expo web port 8081 and backend port 8080 |
| Seed | Approved data revision d90f94a, 20 SCRUM-119 sample JSONs; dry run, import, coverage backfill and backend scrum-119-reviews.sql; transaction confirmed 20 reviewed products. |
| Test account | Separate local synthetic account. One account reused sequentially; ages 30, 35, 40 and relevant allergy state configured via the profile UI. Gender, pregnancy and breastfeeding remained unspecified; conditions and medications were left unrecorded. No real patient data was required. |

Reproduction: start an isolated fixture using the backend's CI fixture script; load its environment without exposing secrets; start the archived backend against that database. Import only the approved sample JSONs and review SQL against that isolated target. Start Expo web and the client's documented HTTPS proxy (see [local authentication proxy documentation](https://github.com/pharmassist-yu/pharmassist-client/blob/5c353e3549b45eed1b66d2b86dd413206aae2eb0/docs/local-auth-proxy.md)); register a synthetic account and project test identifier. Configure the profile, find the exact product, open details and explicitly confirm before assessment. The UI results are local development evidence, not a Vercel deployment or mobile release test.

| Case / check | Expected visible behavior | Observed result | Evidence | Result |
| --- | --- | --- | --- | --- |
| TC-01 | Preserve known allergy warning and current source despite incomplete evaluation; display both components. | Age 30, Diflukortolon valerat allergy. TRAVAZOL displayed both verified components, unverified overall record, red allergy match and partial evaluation, current KÜB badge, KÜB 2 source link, missing product verification and moiety mapping, excluded scope and informational notice. | [Profile](evidence/TC-01-profile.png), [result](evidence/TC-01-UI.png), [source and notice](evidence/TC-01-UI-source.png) | PASS |
| TC-01 / missing current KÜB | Preserve known warning and explicitly distinguish a match without source confirmation; no fabricated current source. | Same profile and product. Red match and partial evaluation remained; orange current KÜB source unavailable badge; explanation explicitly said match was not source-confirmed, missing-source reason appeared and no current assessment source was presented. Scope and notice remained visible. | [Product and warning](evidence/TC-01-Missing-Source-UI-product.png), [limitations and sources](evidence/TC-01-Missing-Source-UI.png) | PASS |
| TC-02 | Unknown allergy history remains unevaluated; no safety assurance. | Age 35, no allergy recorded (not reported as absent). AUGMENTİN 500/125 displayed both components, incomplete evaluation, unrecorded allergy status and unverified overall product; no matched-ingredient warning or completed no-match. Explicitly stated no safety assurance. | [Profile](evidence/TC-02-profile.png), [result](evidence/TC-02-UI.png), [scope and notice](evidence/TC-02-UI-source.png) | PASS |
| TC-03 | Explain incomplete result and limitations under documented adaptation; no completed no-match or safety claim. | Age 40, Amoksisilin allergy. PAROL 500 displayed parasetamol, incomplete evaluation, unverified product and missing moiety mapping; no matched warning or completed no-match. Explicitly stated no safety assurance. | [Profile](evidence/TC-03-profile.png), [result](evidence/TC-03-UI.png), [scope and notice](evidence/TC-03-UI-source.png) | PASS (adapted case) |
| Confirmation gate | A new selection must not show a previous assessment; rejection must leave the product unevaluated. | After PAROL, opened TRAVAZOL. Product identity, form, route, both ingredients and strengths, verification and missing-record warning were visible before confirmation; no previous result was shown. Rejection displayed “Bu ilaç reddedildi — alerji kontrolü yapılmadı”, with no assessment result and options to choose another product or return to verification. | [Before confirmation](evidence/confirmation-before.png), [rejected product](evidence/confirmation-rejected.png) | PASS (visible behavior) |

The common result panels explicitly restricted the assessment to registered active-ingredient allergies, listed unavailable and out-of-scope checks and displayed the draft informational notice, including the absence of a safety guarantee. Pregnancy, breastfeeding and contraindications were not individually identified as excluded checks; see F-03. TC-01's matched KÜB URL is visible in the API transcription; the UI displays a source-opening link and section, but successful navigation to the TRAVAZOL external PDF was not independently documented in this run. The AUGMENTİN assessment source link was opened successfully in the supplemental run below. No HAR/network trace was collected for the manual gate; the automated suite below separately verifies the service call count.

### Supplemental manual scenarios (2026-12-20)

These are additional conditions from the SCRUM-144 handoff, not new independently approved reference cases. Executed against the same local isolated web environment and synthetic test account.

| Condition | Expected | Actual | Evidence | Result |
| --- | --- | --- | --- | --- |
| Multiple recorded active-ingredient allergies | Both exact matches remain visible for a combination product despite incomplete overall evaluation. | Synthetic account age 40; Amoksisilin and Klavulanik asit recorded. AUGMENTİN 500 mg/125 mg (S07, ID 6) shows two distinct matched-ingredient warnings, each with the current KÜB confirmation badge; overall evaluation stays partial, product record remains unverified. | [Profile](evidence/supplemental-multiple-allergies-profile.png), [result](evidence/supplemental-multiple-allergies-UI.png) | PASS |

| AUGMENTİN assessment source navigation | Open the referenced KÜB document for the selected combination product; section 2 identifies both matched ingredients. | From the two-match result, the assessment source card displayed KÜB 2. Selecting Kaynağı Aç opened the KÜB PDF for AUGMENTİN 500 mg/125 mg film kaplı tablet; section 2 visibly listed both ingredients and their strengths. The shared source appeared once in the result. This confirms navigation and product/section correspondence, not independent approval of the document or the entire catalog. | [Source card and notice](evidence/supplemental-augmentin-source-link.png), [opened document](evidence/supplemental-augmentin-source-document.png) | PASS |

| Explicitly reported absence of active-ingredient allergies | Distinguish an explicitly empty list from an unrecorded list (TC-02); no previous warnings, no missing-allergy-list reason, no safety claim or completed no-match when the product is unverified. | Same synthetic account age 40; both recorded allergies removed, then explicitly reported none. Profile displayed “Yok olarak bildirildi” and confirmed the list status was saved. After reconfirming AUGMENTİN 500 mg/125 mg (ID 6), the UI displayed incomplete evaluation with only the unverified product reason, no matched-ingredient warnings and an explicit warning that the result gives no safety assurance. Unlike TC-02, the missing allergy-history reason was absent. | [Profile](evidence/supplemental-explicit-none-profile.png), [result](evidence/supplemental-explicit-none-UI.png) | PASS (visible behavior) |

### Isolated missing-source setup and restoration

With the local fixture identity and connection checked before writes, the tester verified TRAVAZOL (product ID 16) had current KÜB source ID 31 and no replacement. A temporary synthetic replacement source (ID 41, title SCRUM-145 TEST ONLY, example.invalid URL) was inserted in the isolated schema only, and source 31 was marked superseded by 41. The actual medication and allergy were unchanged. The tester reselected TRAVAZOL and confirmed assessment; the missing-source warning above was observed. After this run, a guarded transaction restored source 31's replacement pointer to NULL, deleted the synthetic source 41 and checked that the source-document count returned to 40. No shared staging catalog records or version-controlled dataset files were changed. The terminal reported:

    SUCCESS: Isolated missing-KUB condition created.
    Original source: 31; synthetic replacement: 41
    SUCCESS: Original KUB restored. Source count: 40.

This is a tester-terminal transcription, not a saved SQL execution log or an additional live API capture. The full missing-source HTTP response for TRAVAZOL was not captured separately; section 4 covers the analogous API assertions using synthetic test fixtures. The restored source was not reassessed in the UI after restoration.

### Supplemental client regression execution

At client revision 5c353e3, ran `npm run test:product-verification`: **28 tests passed, 0 failed, 0 skipped**. These are the existing SCRUM-139 developer-authored tests, rerun for this task, not additional independently authored clinical reference cases. They assert no service invocation on rejection/switch/cancel before confirmation, exactly one invocation for the selected confirmed product, discard of stale responses, isolation across session changes, preservation of warnings with incomplete results, and validation/presentation of a synthetic COMPLETE no-match response. The real SCRUM-119 catalog in this run did not produce a COMPLETE no-match response. Evidence: [client test output](evidence/client-product-verification-tests.txt).

UI screenshots were captured by the tester; the supplied WebP screenshots were converted to PNG for the repository. The two confirmation screenshots were cropped to the application area to exclude unrelated desktop content; the displayed UI was not altered. The screenshot profile states and results are distinct from the original staging API runs.

## 6. Requirement traceability and open findings

| Requirement | Evidence / expectation | Status |
| --- | --- | --- |
| FR-3.1 | Three confirmed staging requests, local UI confirmation/rejection and selection change; client regression verifies calls and stale-response handling. | PASS in tested scope; manual network trace not captured |
| FR-3.6 | TC-01 API/UI warning and source, missing-source local UI and targeted backend tests. | PASS in tested scope |
| FR-3.7 | Known warning survives unavailable checks; unknown allergy history remains unknown; missing-source limitation displayed. | PASS in tested scope; F-03 open |
| FR-3.8 | TC-02/03 API and UI avoid completed no-match and safety claims; synthetic COMPLETE presentation exercised by client suite. | PASS for observed incomplete results; live COMPLETE no-match not exercised |
| FR-3.9 | API draft informational notice rendered in UI with explicit disclaimer. | Presence verified; final text approval open (F-02) |
| NFR-2.4; §11.4 | Approved reference fixtures, scoped manual API/UI results and supplemental tests retained; no statistical or overall clinical compliance claim. | Review pending; F-01/F-04 open |

| Finding | Requirement / impact | Follow-up / retest |
| --- | --- | --- |
| F-01: Backend automated reference snapshot at the tested local revision fc5a60f pins pre-approval package c37a1ec (PENDING_REVIEW), while approved data revision is d90f94a (APPROVED). | NFR-2.4 / §11.4 traceability; test maintenance, not a demonstrated runtime failure. | Backend owner to update pinned fixture/provenance and assertions; rerun reference tests after update. OPEN; follow-up issue/owner confirmation pending. |
| F-02: Disclaimer is draft-1, approved=false. | FR-3.9; text must not be represented as approved. | UI rendering verified. SCRUM-134 records text approval as a separate, non-blocking follow-up for its notice-presence criterion. Team approval/version update remains open; rerun affected tests after any change. |
| F-03: Clinical limitations for pregnancy/lactation and contraindications are not explicit in checkedScope.notChecked. | FR-3.7 / FR-3.9; active-ingredient endpoint does not assess them. | UI expressly limits evaluation to active ingredients and lists five excluded areas, but does not individually name pregnancy/lactation or contraindications. Clarify owner/contract and retest any change. OPEN. |
| F-04: Separate patient accounts, full clinical fixtures, live COMPLETE noMatch response and TRAVAZOL external source-link navigation not exercised. | FR-3.1 / FR-3.6–3.9; coverage limitation, not a demonstrated defect. | Local UI ages and allergy states reproduced sequentially; missing-source UI executed and restored; synthetic COMPLETE outcome covered by backend HTTP and client tests. AUGMENTİN source navigation verified; TRAVAZOL navigation not independently exercised. Discuss remaining distinct-account, live COMPLETE and TRAVAZOL source-navigation coverage with reviewer. OPEN. |
| F-05: TC-03's logical NO_MATCH differs from current API INCOMPLETE by design, as independently agreed in SCRUM-134 decisions 9 and 12. | FR-3.8; approved adaptation rather than runtime defect. | Reference the written SCRUM-134 decision; ensure the SCRUM-144 traceability record/Jira comment includes it if required by reviewer. UI did not show completed no-match; traceability follow-up remains. |
| F-06: Historical staging request timestamps and exact backend revisions unverified. | PR #15 review; version traceability. | All three staging API cases rerun on 2026-12-20 and passed; HTTP response timestamps, statuses and bodies retained. Pre-run and post-run Render Events evidence confirms a25374d was live during the rerun, with no intervening deployment or rollback visible. Rerun provenance verification completed; historical attribution remains unverified. |

No missed known warning was observed in the executed tests. No critical-warning defect or functional fix was raised during these scoped API and UI runs. Findings above are recorded here; no separate Jira defect has been created and no retest of a fix has been performed. Link any actual discrepancy to its requirement and defect issue, record the corrected revision and rerun the affected cases. A missed critical warning blocks acceptance of the affected flow.

## 7. Current conclusion

Three main staging API cases, three local web UI cases, the isolated missing-source UI variant, the manual visible confirmation/rejection check, and the supplemental multiple-allergy, explicitly empty allergy-list and AUGMENTİN source-navigation checks passed their scoped comparisons. Both targeted backend tests, all 28 supplemental backend tests and all 28 existing client regression tests passed. No missed known warning or false safety assurance was observed in these tested conditions. The approved fixture and source dataset were not modified; the isolated missing-source change was restored. **All three staging API rerun cases passed on 2026-12-20 against a25374debb80e31d54f2146b3fc4dd0d8a00ac6f; pre-run and post-run Render Events evidence and HTTP timestamps are documented in section 2. Deployment provenance for the rerun is confirmed, with no intervening deployment or rollback visible. Historical revision attribution remains unverified; independent review remains pending. Not a claim of full clinical coverage or final acceptance.** The open findings and coverage limits above require disposition before marking SCRUM-145 Done.

Related Jira: [SCRUM-145](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-145), [SCRUM-139](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-139), [SCRUM-144](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-144), [SCRUM-134](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-134), [SCRUM-143](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-143), [SCRUM-128](https://stu-team-mnqnew35.atlassian.net/browse/SCRUM-128).
