"""Tests for import_samples.py. No database is used: the connector and cursor are fakes.

The record below is synthetic test data shaped like a SCRUM-119 file. It is not medication data.
Set SCRUM119_SAMPLES_DIR to also dry-run the real SCRUM-119 files.
"""

import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import types
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_samples as importer  # noqa: E402

SHA_A = "a" * 64
SHA_B = "b" * 64
RECORD = {
    "sample_id": "T01",
    "product_name": "SENTETİK TEST 500 mg tablet",
    "active_ingredients": [{
        "name": "sentetik madde", "strength_value": 500, "strength_unit": "mg",
        "concentration_basis": "PER_UNIT_DOSE", "per_value": 1, "per_unit": "tablet",
        "strength_text_source": "500 mg sentetik madde", "verification_status": "VERIFIED"}],
    "pharmaceutical_form": "Tablet",
    "routes": ["ORAL"],
    "sources": {
        "KUB": {"url": "https://titck.gov.tr/test/synthetic-kub.pdf", "document_date": "2020-02-11",
                "accessed_on": "2026-12-04", "sha256": SHA_A, "document_title": "KISA ÜRÜN BİLGİSİ",
                "last_review_date": "2026-12-4", "document_date_type": "APPROVAL"},
        "KT": {"url": "https://titck.gov.tr/test/synthetic-kt.pdf", "document_date": "2020-02-11",
               "accessed_on": "2026-12-04", "sha256": SHA_B, "document_title": "KULLANMA TALİMATI",
               "last_review_date": "2026-12-04", "document_date_type": "APPROVAL"}},
    "validation": {
        "validation_status": "DRAFT", "source_checked_on": "2026-12-04", "last_review_date": None,
        "name_status": "VERIFIED", "form_status": "VERIFIED", "route_status": "VERIFIED",
        "field_sources": {"product_name": ["KÜB 1", "KT başlığı"], "active_ingredients": ["KÜB 2", "KT 1"],
                          "pharmaceutical_form": ["KÜB 3"], "routes": ["KÜB 4.2", "KT giriş"],
                          "pregnancy": ["KÜB 4.6 Gebelik dönemi"], "breastfeeding": ["KÜB 4.6 Laktasyon dönemi"]},
        "missing_fields": [{"field": "interactions", "source_sections": ["KÜB 4.5", "KT 2"]},
                           {"field": "contraindications", "source_sections": ["KÜB 4.3", "KT 2"]}],
        "clinical_section_coverage": {"PREGNANCY_LACTATION": "EXTRACTED_UNVERIFIED",
                                      "INTERACTIONS": "NOT_EXTRACTED", "CONTRAINDICATIONS": "NOT_EXTRACTED"},
        "clinical_field_review": {"pregnancy": {"capture_method": "MANUAL_KUB_TRANSCRIPTION", "kt_compared": False},
                                  "breastfeeding": {"capture_method": "MANUAL_KUB_TRANSCRIPTION", "kt_compared": False}}},
    "pregnancy": {"source_section": "KÜB 4.6 Gebelik dönemi", "source_text": "Sentetik metin."},
    "breastfeeding": {"source_section": "KÜB 4.6 Laktasyon dönemi", "source_text": "Sentetik metin."},
    "interactions": None,
    "contraindications": None,
}
SECRET = "s3cr3t-value-never-printed"


class FakeError(Exception):
    errno = None


class FakeCursor:
    """Records statements and answers the importer's SELECTs from a small in-memory state."""

    def __init__(self, tracked=None, product_owner=None):
        self.statements = []
        self.tracked = tracked          # (payload_sha256, medication_id) already in sample_medication_import
        self.product_owner = product_owner
        self.lastrowid = 0
        self.units = {}
        self._result = None

    def execute(self, statement, params=()):
        text = " ".join(statement.split())
        self.statements.append((text, params))
        self.lastrowid += 1
        self._result = None
        if text.startswith("INSERT INTO sample_medication_import") and self.tracked is None:
            self.tracked = (params[2], None)
        elif text.startswith("SELECT payload_sha256"):
            self._result = self.tracked
        elif text.startswith("SELECT t.sample_id"):
            self._result = (self.product_owner,) if self.product_owner else None
        elif text.startswith("INSERT INTO unit"):
            self.units[self.lastrowid] = (params[1], params[2])
        elif text.startswith("SELECT dimension"):
            self._result = self.units[params[0]]

    def executemany(self, statement, rows):
        self.statements.append((" ".join(statement.split()), list(rows)))

    def fetchone(self):
        return self._result

    def fetchall(self):
        return []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def inserts(self, table):
        return [params for text, params in self.statements if text.startswith(f"INSERT INTO {table} ")
                or text.startswith(f"INSERT INTO {table}(")]

    def statement(self, table):
        return next(text for text, _ in self.statements if text.startswith(f"INSERT INTO {table} "))


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ImporterTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.ca = self.root / "ca.pem"
        self.ca.write_text("synthetic CA placeholder", encoding="utf-8")
        connector = types.ModuleType("mysql.connector")
        connector.Error = FakeError
        connector.connect = mock.Mock(side_effect=AssertionError("real connector must not be used"))
        package = types.ModuleType("mysql")
        package.connector = connector
        patcher = mock.patch.dict(sys.modules, {"mysql": package, "mysql.connector": connector})
        patcher.start()
        self.addCleanup(patcher.stop)

    def file(self, name, record=None, **changes):
        data = copy.deepcopy(RECORD if record is None else record)
        data.update(changes)
        path = self.root / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def remote_env(self, **extra):
        env = {"DB_HOST": "db.example.test", "DB_NAME": "pharmassist_staging", "DB_USERNAME": "importer",
               "DB_PASSWORD": SECRET, "DB_SSL_CA": str(self.ca)}
        env.update(extra)
        return env

    def run_main(self, argv, environ, connect=None):
        out, err = io.StringIO(), io.StringIO()
        code = None
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = importer.main(argv, environ, connect)
            except SystemExit as exit_:
                code = exit_.code
        return code, out.getvalue(), err.getvalue()

    # Target configuration

    def test_local_default_is_unchanged_and_ignores_db_host(self):
        settings = importer.connection_settings(False, {"DB_HOST": "db.example.test"})
        self.assertEqual(settings, {"host": "127.0.0.1", "port": 3307, "user": "pharmassist", "password": None,
                                    "database": "pharmassist", "charset": "utf8mb4"})

    def test_remote_requires_every_variable_and_never_echoes_values(self):
        with self.assertRaises(importer.ConfigurationError) as raised:
            importer.connection_settings(True, {"DB_PASSWORD": SECRET, "DB_HOST": " "})
        message = str(raised.exception)
        for name in ("DB_HOST", "DB_NAME", "DB_USERNAME", "DB_SSL_CA"):
            self.assertIn(name, message)
        self.assertNotIn(SECRET, message)

    def test_remote_enforces_verified_tls(self):
        settings = importer.connection_settings(True, self.remote_env())
        self.assertEqual((settings["host"], settings["port"], settings["database"]),
                         ("db.example.test", 3306, "pharmassist_staging"))
        self.assertIs(settings["ssl_disabled"], False)
        self.assertIs(settings["ssl_verify_cert"], True)
        self.assertIs(settings["ssl_verify_identity"], True)
        self.assertEqual(settings["ssl_ca"], str(self.ca))
        self.assertEqual(settings["tls_versions"], ["TLSv1.2", "TLSv1.3"])

    def test_remote_rejects_loopback_missing_ca_and_bad_port(self):
        for env in (self.remote_env(DB_HOST="localhost"), self.remote_env(DB_SSL_CA=str(self.root / "none.pem")),
                    self.remote_env(DB_PORT="x")):
            with self.assertRaises(importer.ConfigurationError) as raised:
                importer.connection_settings(True, env)
            self.assertNotIn(SECRET, str(raised.exception))

    # Gating before any transfer

    def test_remote_dry_run_validates_without_connecting_or_printing_secrets(self):
        connect = mock.Mock()
        code, out, err = self.run_main(["--dry-run", "--remote", str(self.file("T01.json"))], self.remote_env(), connect)
        self.assertEqual(code, 0)
        connect.assert_not_called()
        self.assertIn("T01.json: ready for import", out)
        self.assertIn("no connection made", out)
        self.assertNotIn(SECRET, out + err)

    def test_remote_write_needs_matching_confirmation(self):
        path = str(self.file("T01.json"))
        for extra in ([], ["--confirm-target", "other@db.example.test"]):
            connect = mock.Mock()
            code, out, err = self.run_main(["--remote", *extra, path], self.remote_env(), connect)
            self.assertEqual(code, 2)
            connect.assert_not_called()
            self.assertIn("--confirm-target", err)
            self.assertNotIn(SECRET, out + err)

    def test_confirmed_remote_import_connects_once_with_verified_tls(self):
        cursor = FakeCursor()
        connect = mock.Mock(return_value=FakeConnection(cursor))
        code, out, err = self.run_main(["--remote", "--confirm-target", "pharmassist_staging@db.example.test",
                                        str(self.file("T01.json"))], self.remote_env(), connect)
        self.assertEqual(code, 0, err)
        kwargs = connect.call_args.kwargs
        self.assertTrue(kwargs["ssl_verify_identity"] and kwargs["ssl_verify_cert"])
        self.assertIn("T01.json: imported", out)
        self.assertNotIn(SECRET, out + err)

    def test_invalid_record_rejects_the_whole_batch_before_connecting(self):
        bad = copy.deepcopy(RECORD)
        bad["active_ingredients"][0]["strength_unit"] = "furlong"
        connect = mock.Mock()
        code, _, err = self.run_main([str(self.file("T01.json")), str(self.file("T02.json", bad, sample_id="T02"))],
                                     {"DB_PASSWORD": SECRET}, connect)
        self.assertEqual(code, 1)
        connect.assert_not_called()
        self.assertIn("T02.json", err)

    def test_repeated_sample_or_product_in_one_batch_is_rejected_before_connecting(self):
        connect = mock.Mock()
        code, _, err = self.run_main([str(self.file("T01.json")), str(self.file("T01b.json")),
                                      str(self.file("T03.json", sample_id="T03"))], {"DB_PASSWORD": SECRET}, connect)
        self.assertEqual(code, 1)
        connect.assert_not_called()
        self.assertIn("sample_id 'T01'", err)
        self.assertIn("product_name", err)

    # Database behaviour (fake cursor)

    def record(self):
        return importer.load_record(self.file("T01.json"))

    def test_source_metadata_field_sources_and_draft_defaults_are_preserved(self):
        record, digest = self.record()
        cursor = FakeCursor()
        self.assertEqual(importer.import_record(cursor, record, digest, "scrum-119")[1], "imported")
        documents = cursor.inserts("source_document")
        for params, key, kind in zip(documents, ("KUB", "KT"), ("SMPC_KUB", "PIL_KT")):
            source = RECORD["sources"][key]
            self.assertEqual(params, (kind, source["document_title"], source["url"], source["document_date"],
                                      source["accessed_on"], "2026-12-04", source["sha256"]))
        product = cursor.statement("medication_product")
        for status in ("validation_status", "name_status", "form_status", "route_status"):
            self.assertNotIn(status, product, "statuses must keep the schema defaults (DRAFT / UNVERIFIED)")
        self.assertEqual(cursor.inserts("medication_route")[0][3], "KÜB 4.2")
        ingredient = cursor.inserts("medication_active_ingredient")[0]
        self.assertEqual((ingredient[2], ingredient[8], ingredient[11]), (500, "500 mg sentetik madde", "KÜB 2"))
        self.assertEqual(ingredient[9], Decimal("500.000000000"))

    def test_reimport_of_the_same_version_creates_no_duplicate(self):
        record, digest = self.record()
        cursor = FakeCursor(tracked=(digest, 42))
        self.assertEqual(importer.import_record(cursor, record, digest, "scrum-119"), (42, "already imported"))
        self.assertEqual(cursor.inserts("medication_product"), [])
        self.assertEqual(cursor.inserts("source_document"), [])

    def test_changed_file_for_the_same_sample_and_version_fails_loudly(self):
        record, digest = self.record()
        cursor = FakeCursor(tracked=("0" * 64, 42))
        with self.assertRaisesRegex(ValueError, "different file content"):
            importer.import_record(cursor, record, digest, "scrum-119")
        self.assertEqual(cursor.inserts("medication_product"), [])

    def test_same_product_under_another_sample_in_the_version_fails_loudly(self):
        record, digest = self.record()
        cursor = FakeCursor(product_owner="T09")
        with self.assertRaisesRegex(ValueError, "already imported as sample T09.*not overwritten"):
            importer.import_record(cursor, record, digest, "scrum-119")
        self.assertEqual(cursor.inserts("medication_product"), [])

    def test_failed_record_is_rolled_back_and_reported(self):
        cursor = FakeCursor(product_owner="T09")
        connection = FakeConnection(cursor)
        code, _, err = self.run_main([str(self.file("T01.json"))], {"DB_PASSWORD": SECRET}, mock.Mock(return_value=connection))
        self.assertEqual(code, 1)
        self.assertEqual(connection.rollbacks, 1)
        self.assertIn("not overwritten", err)

    @unittest.skipUnless(os.environ.get("SCRUM119_SAMPLES_DIR"), "SCRUM119_SAMPLES_DIR not set")
    def test_real_scrum119_files_pass_dry_run(self):
        files = sorted(Path(os.environ["SCRUM119_SAMPLES_DIR"]).glob("S[0-9][0-9].json"))
        self.assertEqual(len(files), 20)
        connect = mock.Mock()
        code, out, err = self.run_main(["--dry-run", *map(str, files)], {}, connect)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.count("ready for import"), 20)
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
