import os
import sys
import tempfile
import unittest

backend_dir = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "PRJ-IV &AgenticAi Final Work",
        "kavach_platform",
        "01_KAVACH_Platform",
        "backend"
    )
)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.agent.persistent_store import PersistentWorkflowStore


class TestPersistentWorkflowStore(unittest.TestCase):
    """Unit tests for PersistentWorkflowStore SQLite durability class."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_kavach.db")
        self.store = PersistentWorkflowStore(db_path=self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_get_run(self):
        run_data = {
            "run_id": "run_001",
            "request_text": "Scan payload for vulnerabilities",
            "current_stage": "ANALYSIS",
            "is_complete": True,
            "is_blocked": False,
            "requires_review": False,
            "generated_output": "No risk detected",
            "policy_decision": {"risk_score": 0.05},
        }
        save_result = self.store.save_run(run_data)
        self.assertTrue(save_result)

        retrieved = self.store.get_run("run_001")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.get("run_id"), "run_001")
        self.assertEqual(retrieved.get("request_text"), "Scan payload for vulnerabilities")

    def test_get_nonexistent_run(self):
        self.assertIsNone(self.store.get_run("missing_run_id"))

    def test_count_runs(self):
        self.assertEqual(self.store.count_runs(), 0)
        self.store.save_run({"run_id": "r1", "request_text": "test 1"})
        self.store.save_run({"run_id": "r2", "request_text": "test 2"})
        self.assertEqual(self.store.count_runs(), 2)

    def test_list_runs_with_limit(self):
        for i in range(5):
            self.store.save_run({"run_id": f"run_{i}", "created_at": 1000 + i})

        runs = self.store.list_runs(limit=3)
        self.assertEqual(len(runs), 3)

    def test_save_run_generates_id_if_missing(self):
        run_data = {"request_text": "Missing run_id test"}
        save_result = self.store.save_run(run_data)
        self.assertTrue(save_result)
        self.assertEqual(self.store.count_runs(), 1)


if __name__ == "__main__":
    unittest.main()
