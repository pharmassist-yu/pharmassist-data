START TRANSACTION READ ONLY;

SET @version_id = (
    SELECT dataset_version_id
    FROM dataset_version
    WHERE version_label = 'scrum-119'
);

-- Products and JSON hashes
SELECT si.sample_id, si.payload_sha256,
       mp.product_name, pf.name_tr AS form,
       mp.is_combination, mp.validation_status,
       mp.name_status, mp.form_status, mp.route_status,
       mp.last_review_date
FROM sample_medication_import si
JOIN medication_product mp ON mp.medication_id = si.medication_id
JOIN pharmaceutical_form pf ON pf.form_id = mp.form_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id;

-- Source documents
SELECT si.sample_id, sd.document_type, sd.title,
       sd.url, sd.document_version_date, sd.access_date,
       sd.last_review_date, sd.file_sha256,
       (sd.source_id = mp.primary_source_id) AS is_primary
FROM sample_medication_import si
JOIN medication_product mp ON mp.medication_id = si.medication_id
JOIN medication_source ms ON ms.medication_id = mp.medication_id
JOIN source_document sd ON sd.source_id = ms.source_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id, sd.document_type;

-- Active ingredients
SELECT si.sample_id, ai.standard_name,
       mai.strength_value, u.code AS strength_unit,
       mai.per_value, pu.code AS per_unit,
       mai.concentration_basis, mai.normalized_strength,
       basis.standard_name AS strength_basis_ingredient,
       mai.strength_text_source, mai.verification_status,
       mai.source_section
FROM sample_medication_import si
JOIN medication_active_ingredient mai ON mai.medication_id = si.medication_id
JOIN active_ingredient ai ON ai.ingredient_id = mai.ingredient_id
JOIN unit u ON u.unit_id = mai.strength_unit_id
LEFT JOIN unit pu ON pu.unit_id = mai.per_unit_id
LEFT JOIN active_ingredient basis
    ON basis.ingredient_id = mai.strength_basis_ingredient_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id, ai.standard_name;

-- Administration routes
SELECT si.sample_id, r.code AS route,
       mr.source_section
FROM sample_medication_import si
JOIN medication_route mr ON mr.medication_id = si.medication_id
JOIN route_of_administration r ON r.route_id = mr.route_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id, r.code;

-- Clinical section coverage
SELECT si.sample_id, c.section, c.coverage_status,
       sd.document_type, c.source_section
FROM sample_medication_import si
JOIN medication_section_coverage c ON c.medication_id = si.medication_id
JOIN source_document sd ON sd.source_id = c.source_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id, c.section;

-- Documented reviews, excluding reviewer identity
SELECT si.sample_id, vr.review_date, vr.outcome,
       vr.checked_fields,
       (CHAR_LENGTH(TRIM(vr.reviewer)) > 0) AS reviewer_present
FROM sample_medication_import si
JOIN validation_record vr
    ON vr.medication_id = si.medication_id
    AND vr.dataset_version_id = si.dataset_version_id
WHERE si.dataset_version_id = @version_id
ORDER BY si.sample_id, vr.review_date;

COMMIT;
