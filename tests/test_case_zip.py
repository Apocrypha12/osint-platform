import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapters import bypass_log  # noqa: E402
from cases import add_target_to_case, create_case  # noqa: E402
from db import connect, init_db  # noqa: E402
from report import export_case_zip  # noqa: E402


class CaseZipTests(unittest.TestCase):
    def test_zip_holds_report_and_manifest_with_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            db = tmp / "test.db"
            init_db(db)
            conn = connect(db)
            conn.execute("INSERT INTO targets (platform, username, added_at) VALUES ('instagram', 'alpha', '2027-01-01')")
            conn.commit()
            target_id = conn.execute("SELECT id FROM targets WHERE username='alpha'").fetchone()[0]
            bypass_log.log_attempts(conn, target_id, "alpha",
                                    [{"ok": False, "strategy": "embed", "http": 404},
                                     {"ok": True, "strategy": "mobile_api"}])
            conn.close()

            case_id = create_case(db, "Case A")
            add_target_to_case(db, case_id, target_id)

            out = export_case_zip(db, case_id, output_dir=tmp / "reports",
                                  evidence_log_path=tmp / "missing.jsonl")
            with zipfile.ZipFile(out) as z:
                self.assertEqual(sorted(z.namelist()), ["digest.html", "manifest.json", "report.html"])
                manifest = json.loads(z.read("manifest.json"))
                report = z.read("report.html").decode("utf-8")

            self.assertEqual(manifest["case"]["name"], "Case A")
            self.assertEqual(manifest["targets"][0]["username"], "alpha")
            self.assertEqual(manifest["bypass_recovery"][0]["last_success"]["strategy"], "mobile_api")
            self.assertIn("mobile_api", {h["strategy"] for h in manifest["bypass_strategy_health"]})
            self.assertIn("Recovered via", report)

    def test_unknown_case_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            init_db(db)
            create_case(db, "Only")
            with self.assertRaises(ValueError):
                export_case_zip(db, 999, output_dir=Path(tmp) / "reports")


if __name__ == "__main__":
    unittest.main()
