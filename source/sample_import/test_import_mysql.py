"""Real MySQL 8.4 integration tests for import_samples.py (SCRUM-127).

Run only through run_mysql_integration.ps1, which creates a disposable container and schema
and removes them afterwards. Every test is skipped unless IMPORT_IT_PORT is set.
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_samples as importer  # noqa: E402

ENV = os.environ
ENABLED = bool(ENV.get("IMPORT_IT_PORT"))


@unittest.skipUnless(ENABLED, "IMPORT_IT_PORT not set; run run_mysql_integration.ps1")
class MySqlImportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import mysql.connector
        cls.connector = mysql.connector
        cls.samples = sorted(Path(ENV["SCRUM119_SAMPLES_DIR"]).glob("S[0-9][0-9].json"))
        assert len(cls.samples) == 20, "expected the 20 SCRUM-119 files"
        cls.local = {"DB_PORT": ENV["IMPORT_IT_PORT"], "DB_NAME": ENV["IMPORT_IT_DATABASE"],
                     "DB_USERNAME": ENV["IMPORT_IT_USER"], "DB_PASSWORD": ENV["IMPORT_IT_PASSWORD"]}

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def run_main(self, argv, environ):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = importer.main(argv, dict(environ))
            except SystemExit as exit_:
                code = exit_.code
        self.assertNotIn(ENV["IMPORT_IT_PASSWORD"], out.getvalue() + err.getvalue())
        return code, out.getvalue(), err.getvalue()

    def query(self, sql, params=()):
        with self.connector.connect(host="127.0.0.1", port=int(ENV["IMPORT_IT_PORT"]), user=ENV["IMPORT_IT_USER"],
                                    password=ENV["IMPORT_IT_PASSWORD"], database=ENV["IMPORT_IT_DATABASE"]) as db:
            with db.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    def counts(self, version):
        return self.query("""
            SELECT (SELECT COUNT(*) FROM medication_product p JOIN dataset_version v USING (dataset_version_id)
                     WHERE v.version_label = %s),
                   (SELECT COUNT(*) FROM sample_medication_import t JOIN dataset_version v USING (dataset_version_id)
                     WHERE v.version_label = %s),
                   (SELECT COUNT(*) FROM source_document),
                   (SELECT COUNT(*) FROM medication_section_coverage)""", (version, version))[0]

    def variant(self, source, **changes):
        record = json.loads(source.read_text(encoding="utf-8-sig"))
        for key, value in changes.items():
            if key == "strength_text_source":
                record["active_ingredients"][0][key] = value
            else:
                record[key] = value
        path = self.dir / f"{record['sample_id']}.json"
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        return path

    def test_1_full_import_is_idempotent_and_keeps_metadata_and_draft_status(self):
        files = list(map(str, self.samples))
        code, out, err = self.run_main(["--dataset-version", "it-full", *files], self.local)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.count(": imported (medication_id="), 20)
        products, tracked, documents, _ = self.counts("it-full")
        self.assertEqual((products, tracked), (20, 20))

        statuses = self.query("""
            SELECT DISTINCT validation_status, name_status, form_status, route_status FROM medication_product""")
        self.assertEqual(statuses, [("DRAFT", "UNVERIFIED", "UNVERIFIED", "UNVERIFIED")])
        for path in self.samples:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
            rows = self.query("""
                SELECT d.document_type, d.title, d.url, d.document_version_date, d.access_date, d.file_sha256
                FROM sample_medication_import t
                JOIN dataset_version v USING (dataset_version_id)
                JOIN medication_source s ON s.medication_id = t.medication_id
                JOIN source_document d ON d.source_id = s.source_id
                WHERE v.version_label = 'it-full' AND t.sample_id = %s ORDER BY d.document_type""", (record["sample_id"],))
            expected = sorted(
                (kind, record["sources"][key]["document_title"], record["sources"][key]["url"],
                 record["sources"][key]["document_date"], record["sources"][key]["accessed_on"],
                 record["sources"][key]["sha256"])
                for key, kind in (("KUB", "SMPC_KUB"), ("KT", "PIL_KT")) if key in record["sources"])
            self.assertEqual(sorted((r[0], r[1], r[2], r[3].isoformat(), r[4].isoformat(), r[5]) for r in rows), expected)
            route_sections = {row[0] for row in self.query("""
                SELECT r.source_section FROM medication_route r
                JOIN sample_medication_import t ON t.medication_id = r.medication_id
                JOIN dataset_version v USING (dataset_version_id)
                WHERE v.version_label = 'it-full' AND t.sample_id = %s""", (record["sample_id"],))}
            self.assertTrue(route_sections <= set(record["validation"]["field_sources"]["routes"]))

        code, out, err = self.run_main(["--dataset-version", "it-full", *files], self.local)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.count(": already imported"), 20)
        self.assertEqual(self.counts("it-full")[:3], (20, 20, documents))

        code, _, err = self.run_main(["--dataset-version", "it-full", "--backfill-coverage", *files], self.local)
        self.assertEqual(code, 0, err)
        coverage = self.counts("it-full")[3]
        self.assertEqual(coverage, 60)
        self.run_main(["--dataset-version", "it-full", "--backfill-coverage", *files], self.local)
        self.assertEqual(self.counts("it-full")[3], coverage)

    def test_2_changed_record_and_duplicate_product_fail_and_roll_back(self):
        files = list(map(str, self.samples))
        self.run_main(["--dataset-version", "it-conflict", *files], self.local)
        before = self.counts("it-conflict")
        changed = self.variant(self.samples[0], strength_text_source="changed text")
        code, _, err = self.run_main(["--dataset-version", "it-conflict", str(changed)], self.local)
        self.assertEqual(code, 1)
        self.assertIn("different file content", err)
        duplicate = self.variant(self.samples[0], sample_id="S01X")
        code, _, err = self.run_main(["--dataset-version", "it-conflict", str(duplicate)], self.local)
        self.assertEqual(code, 1)
        self.assertIn("not overwritten", err)
        self.assertEqual(self.counts("it-conflict"), before)
        self.assertEqual(self.query("""
            SELECT COUNT(*) FROM sample_medication_import WHERE sample_id = 'S01X'"""), [(0,)])

    def test_3_invalid_file_stops_the_batch_before_any_write(self):
        bad = self.variant(self.samples[1], sample_id="S02B", product_name="")
        code, _, err = self.run_main(["--dataset-version", "it-invalid", str(self.samples[0]), str(bad)], self.local)
        self.assertEqual(code, 1)
        self.assertIn("S02B.json", err)
        self.assertEqual(self.query("SELECT COUNT(*) FROM dataset_version WHERE version_label = 'it-invalid'"), [(0,)])

    def remote(self, ca):
        return {**self.local, "DB_HOST": ENV["IMPORT_IT_TLS_HOST"], "DB_PORT": ENV["IMPORT_IT_TLS_PORT"], "DB_SSL_CA": ca}

    def test_4_remote_mode_requires_a_verified_certificate(self):
        target = f"{ENV['IMPORT_IT_DATABASE']}@{ENV['IMPORT_IT_TLS_HOST']}"
        sample = str(self.samples[0])
        code, out, err = self.run_main(["--remote", "--confirm-target", target, "--dataset-version", "it-tls-bad",
                                         sample], self.remote(ENV["IMPORT_IT_WRONG_CA"]))
        self.assertEqual(code, 1)
        self.assertIn("MySQL:", err)
        self.assertEqual(self.query("SELECT COUNT(*) FROM dataset_version WHERE version_label = 'it-tls-bad'"), [(0,)])

        code, out, err = self.run_main(["--remote", "--confirm-target", target, "--dataset-version", "it-tls",
                                         sample], self.remote(ENV["IMPORT_IT_CA"]))
        self.assertEqual(code, 0, err)
        self.assertIn(": imported", out)
        self.assertEqual(self.counts("it-tls")[:2], (1, 1))


    def test_5_ingredient_ids_remain_stable_across_dataset_versions(self):
        import copy
        from test_import_samples import RECORD

        version_a = "it-identity-v1"
        version_b = "it-identity-v2"

        def synthetic_file(sample_id, product_name, ingredient_name, filename):
            record = copy.deepcopy(RECORD)
            record["sample_id"] = sample_id
            record["product_name"] = product_name
            record["active_ingredients"][0]["name"] = ingredient_name
            record["active_ingredients"][0]["strength_text_source"] = (
                "500 mg " + ingredient_name
            )
            target = self.dir / filename
            target.write_text(
                json.dumps(record, ensure_ascii=False),
                encoding="utf-8",
            )
            return str(target)

        def identity_rows(version):
            return self.query("""
                SELECT t.sample_id, p.medication_id,
                       a.ingredient_id, a.standard_name
                FROM sample_medication_import t
                JOIN dataset_version v
                  ON v.dataset_version_id = t.dataset_version_id
                JOIN medication_product p
                  ON p.medication_id = t.medication_id
                JOIN medication_active_ingredient m
                  ON m.medication_id = p.medication_id
                JOIN active_ingredient a
                  ON a.ingredient_id = m.ingredient_id
                WHERE v.version_label = %s
                ORDER BY t.sample_id, a.ingredient_id
                """, (version,))

        first = synthetic_file(
            "T91", "SYNTHETIC ID PRODUCT A",
            "synthetic identity alpha", "identity-v1.json",
        )

        second = synthetic_file(
            "T91", "SYNTHETIC ID PRODUCT A",
            "SYNTHETIC IDENTITY ALPHA", "identity-v2.json",
        )

        distinct = synthetic_file(
            "T92", "SYNTHETIC ID PRODUCT B",
            "synthetic identity beta", "identity-distinct.json",
        )

        code, _, err = self.run_main(
            ["--dataset-version", version_a, first], self.local,
        )
        self.assertEqual(code, 0, err)

        original = identity_rows(version_a)
        self.assertEqual(len(original), 1)

        original_id = original[0][2]
        self.assertGreater(original_id, 0)

        code, out, err = self.run_main(
            ["--dataset-version", version_a, first], self.local,
        )
        self.assertEqual(code, 0, err)
        self.assertIn("already imported", out)
        self.assertEqual(identity_rows(version_a), original)

        code, _, err = self.run_main(
            ["--dataset-version", version_b, second, distinct],
            self.local,
        )
        self.assertEqual(code, 0, err)

        updated = identity_rows(version_b)
        self.assertEqual(len(updated), 2)

        by_sample = {row[0]: row for row in updated}

        self.assertEqual(by_sample["T91"][2], original_id)
        self.assertEqual(
            by_sample["T91"][3], "synthetic identity alpha",
        )

        self.assertNotEqual(by_sample["T92"][2], original_id)
        self.assertNotEqual(by_sample["T91"][1], original[0][1])
        self.assertEqual(identity_rows(version_a), original)

        identities = self.query("""
            SELECT ingredient_id, standard_name
            FROM active_ingredient
            WHERE standard_name IN (%s, %s)
            ORDER BY standard_name
            """, ("synthetic identity alpha", "synthetic identity beta"))

        self.assertEqual(len(identities), 2)
        self.assertEqual(identities[0][0], original_id)
        self.assertEqual(identities[1][0], by_sample["T92"][2])

        code, _, err = self.run_main(
            ["--dataset-version", version_b, second, distinct],
            self.local,
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(identity_rows(version_b), updated)
        self.assertEqual(identity_rows(version_a), original)

if __name__ == "__main__":
    unittest.main()
