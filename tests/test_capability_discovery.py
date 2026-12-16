import importlib.util
import pathlib
import tempfile
import unittest
import sqlite3
import json

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("discovery", ROOT/"tools/capability_discovery.py")
discovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discovery)

class DiscoveryTests(unittest.TestCase):
    def test_history_and_change_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            first = discovery.save(root, {"checks": {"example": {"ok": False}}})
            second = discovery.save(root, {"checks": {"example": {"ok": True}}})
            self.assertEqual(first["run"], 1)
            self.assertEqual(second["run"], 2)
            self.assertEqual(second["changes"]["example"], {"previous": False, "current": True})
            self.assertEqual(json.loads((root/"latest.json").read_text()), second)
            with sqlite3.connect(root/"history.sqlite3") as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
    def test_command_failure(self):
        self.assertFalse(discovery.command(["/nonexistent-josie-command"])["ok"])

if __name__ == "__main__":
    unittest.main()
