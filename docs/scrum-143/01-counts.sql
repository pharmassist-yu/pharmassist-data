START TRANSACTION READ ONLY;

SET @version_id = (
    SELECT dataset_version_id
    FROM dataset_version
    WHERE version_label = 'scrum-119'
);

-- Dataset version
SELECT @version_id AS dataset_version_id;

-- Imported samples
SELECT COUNT(*) AS sample_count,
       COUNT(DISTINCT sample_id) AS distinct_samples,
       COUNT(DISTINCT medication_id) AS linked_products
FROM sample_medication_import
WHERE dataset_version_id = @version_id;

-- Products
SELECT COUNT(*) AS products,
       COUNT(DISTINCT product_name) AS distinct_names
FROM medication_product
WHERE dataset_version_id = @version_id;

-- Product review statuses
SELECT validation_status, COUNT(*) AS total
FROM medication_product
WHERE dataset_version_id = @version_id
GROUP BY validation_status;

-- Source references
SELECT sd.document_type,
       COUNT(*) AS reference_count,
       COUNT(DISTINCT sd.source_id) AS distinct_documents
FROM medication_source ms
JOIN source_document sd ON sd.source_id = ms.source_id
JOIN medication_product mp ON mp.medication_id = ms.medication_id
WHERE mp.dataset_version_id = @version_id
GROUP BY sd.document_type;

-- Coverage rows
SELECT COUNT(*) AS coverage_rows
FROM medication_section_coverage c
JOIN medication_product mp ON mp.medication_id = c.medication_id
WHERE mp.dataset_version_id = @version_id;

-- Review records
SELECT COUNT(*) AS review_records
FROM validation_record
WHERE dataset_version_id = @version_id;

-- Ingredient verification statuses
SELECT verification_status, COUNT(*) AS total
FROM medication_active_ingredient
WHERE dataset_version_id = @version_id
GROUP BY verification_status;

-- Unexpected duplicate product names
SELECT product_name, COUNT(*) AS total
FROM medication_product
WHERE dataset_version_id = @version_id
GROUP BY product_name
HAVING COUNT(*) > 1;

-- Unexpected duplicate document types per sample
SELECT si.sample_id, sd.document_type, COUNT(*) AS total
FROM sample_medication_import si
JOIN medication_source ms ON ms.medication_id = si.medication_id
JOIN source_document sd ON sd.source_id = ms.source_id
WHERE si.dataset_version_id = @version_id
GROUP BY si.sample_id, sd.document_type
HAVING COUNT(*) > 1;

COMMIT;
