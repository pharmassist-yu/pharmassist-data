"""Verify that only complete, unmodified synthetic reviews can be exported."""

import tempfile
import unittest
from pathlib import Path

from prepare_catalog_review import IMPORT_COLUMNS, read_csv, write_csv, write_reviewed_import


class ReviewedExportTest(unittest.TestCase):
    def test_requires_review_and_preserves_source_identity(self):
        original = {
            "sample_id": "S01", "product_name": "Synthetic", "kub_page": 4,
            "kub_sha256": "1" * 64, "kt_sha256": "2" * 64,
            "kub_url": "https://example.invalid/kub", "kt_url": "https://example.invalid/kt",
            "source_text": "Synthetic component",
        }
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "review.csv"
            output = Path(directory) / "validated.csv"
            approved = dict(original, reviewer_decision="APPROVED", reviewer="Synthetic reviewer",
                            review_date="2026-01-01", standard_name="synthetic", name_tr="Sentetik")
            write_csv(source, [dict(approved, reviewer_decision="PENDING_REVIEW")])
            with self.assertRaisesRegex(ValueError, "explicit review decision"):
                write_reviewed_import(output, [original], source)
            self.assertFalse(output.exists())

            write_csv(source, [dict(approved, source_text="Changed text")])
            with self.assertRaisesRegex(ValueError, "unchanged source fields"):
                write_reviewed_import(output, [original], source)
            self.assertFalse(output.exists())

            write_csv(source, [approved])
            write_reviewed_import(output, [original], source)
            self.assertEqual(list(read_csv(output)[0]), list(IMPORT_COLUMNS))
            with self.assertRaises(FileExistsError):
                write_reviewed_import(output, [original], source)


if __name__ == "__main__":
    unittest.main()
