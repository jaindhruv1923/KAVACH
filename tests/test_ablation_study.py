import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../PRJ-IV &AgenticAi Final Work/kavach_platform/01_KAVACH_Platform/backend')))

from app.observability.ablation_study import (
    AblationConfiguration,
    AblationStudyEngine,
    CANONICAL_ABLATION_RUNS,
    global_ablation_engine,
)


class TestAblationStudy(unittest.TestCase):

    def test_ablation_configuration_to_dict(self):
        config = AblationConfiguration(
            config_name="Test Config",
            architecture="Single-Turn",
            guardrails_enabled=True,
            reasoning_mode="Direct",
            hitl_enabled=False,
            task_completion_rate=0.85,
            security_compliance_rate=0.90,
            avg_convergence_cycles=1.5,
            mean_latency_ms=1200.5,
            token_cost_ratio=1.5,
        )
        d = config.to_dict()
        self.assertEqual(d["config_name"], "Test Config")
        self.assertEqual(d["task_completion_rate_pct"], 85.0)
        self.assertEqual(d["security_compliance_rate_pct"], 90.0)
        self.assertEqual(d["avg_convergence_cycles"], 1.5)
        self.assertEqual(d["mean_latency_ms"], 1200.5)
        self.assertEqual(d["token_cost_ratio"], 1.5)

    def test_ablation_study_engine_default_runs(self):
        engine = AblationStudyEngine()
        self.assertEqual(len(engine.runs), len(CANONICAL_ABLATION_RUNS))

    def test_generate_report(self):
        engine = AblationStudyEngine()
        report = engine.generate_report()
        self.assertIn("title", report)
        self.assertIn("evaluated_configurations", report)
        self.assertIn("task_completion_lift_pct", report)
        self.assertIn("security_compliance_lift_pct", report)
        self.assertIn("table", report)
        self.assertIn("latex_source", report)
        self.assertIn("conclusion", report)
        self.assertEqual(report["evaluated_configurations"], len(CANONICAL_ABLATION_RUNS))

    def test_build_latex_table(self):
        engine = AblationStudyEngine()
        latex = engine._build_latex_table()
        self.assertIn("\\begin{table}", latex)
        self.assertIn("\\end{table}", latex)
        self.assertIn("\\begin{tabular}", latex)

    def test_global_ablation_engine(self):
        report = global_ablation_engine.generate_report()
        self.assertGreater(report["evaluated_configurations"], 0)


if __name__ == "__main__":
    unittest.main()
