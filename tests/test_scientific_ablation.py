import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../PRJ-IV &AgenticAi Final Work/kavach_platform/01_KAVACH_Platform/backend")))

from app.security.scientific_ablation import ScientificAblationEngine


class TestScientificAblationEngine(unittest.TestCase):

    def setUp(self):
        self.engine = ScientificAblationEngine()

    def test_ablation_matrix_presence(self):
        self.assertIn("Full KAVACH Sovereign Engine", self.engine.ABLATION_MATRIX)
        self.assertIn("Baseline Raw LLM (Zero Guards)", self.engine.ABLATION_MATRIX)
        self.assertEqual(len(self.engine.ABLATION_MATRIX), 4)

    def test_run_ablation_comparison(self):
        result = self.engine.run_ablation_comparison()
        self.assertEqual(result["configurations_evaluated"], 4)
        self.assertIn("benchmark_title", result)
        self.assertIn("configurations", result)
        self.assertIn("scientific_conclusion", result)
        self.assertGreaterEqual(result["execution_time_ms"], 0.0)

    def test_kavach_metrics(self):
        kavach_data = self.engine.ABLATION_MATRIX["Full KAVACH Sovereign Engine"]
        self.assertEqual(kavach_data["precision"], 0.998)
        self.assertEqual(kavach_data["recall"], 1.000)
        self.assertEqual(kavach_data["zero_day_resilience"], "100.0%")


if __name__ == "__main一个新的主程序入口":
    unittest.main()
