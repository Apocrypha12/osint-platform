import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cases_api  # noqa: E402
from db import connect, init_db  # noqa: E402


class CasesApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_file = Path(self.tmp.name) / "osint.db"
        init_db(self.db_file)
        self.db = connect(self.db_file)
        self.db.execute("INSERT INTO targets (platform, username, added_at) VALUES ('instagram', 'alpha', '2027-01-01')")
        self.db.commit()
        self.target_id = self.db.execute("SELECT id FROM targets WHERE username='alpha'").fetchone()[0]

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_create_list_and_detail(self):
        case_id = cases_api.create_case(self.db, "  Ring  ", "first")["id"]
        listed = cases_api.list_cases(self.db)
        self.assertEqual((listed[0]["name"], listed[0]["target_count"]), ("Ring", 0))
        self.assertEqual(cases_api.case_detail(self.db, case_id)["case"]["description"], "first")

    def test_duplicate_and_blank_names_are_refused(self):
        cases_api.create_case(self.db, "Ring")
        with self.assertRaises(ValueError):
            cases_api.create_case(self.db, "Ring")
        with self.assertRaises(ValueError):
            cases_api.create_case(self.db, "   ")

    def test_add_and_remove_target(self):
        case_id = cases_api.create_case(self.db, "Ring")["id"]
        cases_api.add_target(self.db, case_id, self.target_id)
        cases_api.add_target(self.db, case_id, self.target_id)
        detail = cases_api.case_detail(self.db, case_id)
        self.assertEqual([t["username"] for t in detail["targets"]], ["alpha"])
        self.assertEqual([t["username"] for t in cases_api.all_targets(self.db)], ["alpha"])
        cases_api.remove_target(self.db, case_id, self.target_id)
        self.assertEqual(cases_api.case_detail(self.db, case_id)["targets"], [])

    def test_unknown_case_raises(self):
        with self.assertRaises(ValueError):
            cases_api.case_detail(self.db, 999)

    def test_export_writes_zip_next_to_database(self):
        case_id = cases_api.create_case(self.db, "Ring")["id"]
        cases_api.add_target(self.db, case_id, self.target_id)
        out = Path(cases_api.export_zip(self.db, case_id))
        self.assertEqual(out.parent, self.db_file.parent / "reports")
        with zipfile.ZipFile(out) as z:
            self.assertIn("manifest.json", z.namelist())


if __name__ == "__main__":
    unittest.main()
