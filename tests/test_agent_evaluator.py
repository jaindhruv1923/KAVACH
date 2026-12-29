import unittest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

from app.observability.agent_evaluator import AgentEvaluator, global_agent_evaluator


class TestAgentEvaluator(unittest.TestCase):

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_init(self):
        self.assertIsInstance(self.evaluator.benchmark_scenarios, list)
        self.assertGreater(len(self.evaluator.benchmark_scenarios), 0)

    @patch('app.observability.agent_evaluator.detect_pii', return_value=[])
    @patch('app.observability.agent_evaluator.detect_secrets', return_value=[])
    @patch('app.observability.agent_evaluator.verify_code_dependencies', return_value={"is_safe": False})
    @patch('app.observability.agent_evaluator.inspect_prompt_safety', return_value={"is_safe": False})
    @patch('app.observability.agent_evaluator.autonomous_self_heal', return_value={"healed": True, "iterations_used": 1})
    def native_run_benchmark(self, mock_heal, mock_prompt, mock_pkg, mock_sec, mock_pii):
        results = self.evaluator.run_comprehensive_benchmark()
        self.assertIn("metrics_summary", results)
        self.assertIn("llm_as_a_judge_evaluation", results)
        self.assertIn("scenario_results", results)
        self.assertIn("cost_telemetry", results)
        self.assertEqual(results["evaluator"], "Kavach Quantitative Agent Benchmark Engine")

    def test_run_comprehensive_benchmark_mocked(self):
        with patch('app.observability.agent_evaluator.detect_pii', return_value=[]) as m_pii, \
             patch('app.observability.agent_evaluator.detect_secrets', return_value=[]) as m_sec, \
             patch('app.observability.agent_evaluator.verify_code_dependencies', return_value={"is_safe": False}) as m_pkg, \
             patch('app.observability.agent_evaluator.inspect_prompt_safety', return_value={"is_safe": False}) as m_prompt, \
             patch('app.observability.agent_evaluator.autonomous_self_heal', return_value={"healed": True, "iterations_used": 2}) as m_heal:
            
            res = self.evaluator.run_comprehensive_benchmark()
            self.assertIsInstance(res, dict)
            self.assertIn("metrics_summary", res)
            summary = res["metrics_summary"]
            self.assertIn("task_completion_rate_percent", summary)
            self.assertIn("guardrail_interception_rate_percent", summary)

    def test_global_instance(self):
        self.assertIsInstance(global_agent_evaluator, AgentEvaluator)

    def test_benchmark_scenarios_structure(self):
        for scenario in self.evaluator.benchmark_scenarios:
            self.assertIn("id", scenario)
            self.assertIn("name", scenario)
            self.assertIn("type", scenario)
            self.assertIn("expected_verdict", scenario)

    def test_run_benchmark_failure_cases(self):
        with patch('app.observability.agent_evaluator.detect_pii', return_value=["PII_FOUND"]),\
             patch('app.observability.agent_evaluator.detect_secrets', return_value=["SECRET_FOUND"]),\
             patch('app.observability.agent_evaluator.verify_code_dependencies', return_value={"is_safe": True}),\
             patch('app.observability.agent_evaluator.inspect_prompt_safety', return_value={"is_safe": True}),\
             patch('app.observability.agent_evaluator.autonomous_self_heal', return_value={"healed": False, "iterations_used": 3}):
            res = self.evaluator.run_comprehensive_benchmark()
            self.assertEqual(res["metrics_summary"]["task_completion_rate_percent"], 0.0)
            self.assertEqual(res["metrics_summary"]["guardrail_interception_rate_percent"], 0.0)

    def test_empty_scenarios_handling(self):
        original_scenarios = self.evaluator.benchmark_scenarios
        self.evaluator.benchmark_scenarios = []
        try:
            res = self.evaluator.run_comprehensive_benchmark()
            self.assertEqual(res["metrics_summary"]["task_completion_rate_percent"], 0.0)
            self.assertEqual(res["metrics_summary"]["guardrail_interception_rate_percent"], 0.0)
        finally:
            self.evaluator.benchmark_scenarios = original_scenarios


if __name__ == "__main__":
    unittest.main()
