import importlib.util
import json
import sys
import unittest
from enum import Enum
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent

SCRIPT_PATH = REPO_ROOT / "PRJ-IV &AgenticAi Final Work" / "kavach_platform" / "scripts" / "generate_metrics.py"
if not SCRIPT_PATH.exists():
    SCRIPT_PATH = REPO_ROOT / "scripts" / "generate_metrics.py"

if SCRIPT_PATH.parent.exists() and str(SCRIPT_PATH.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_PATH.parent))

spec = importlib.util.spec_from_file_location("generate_metrics", str(SCRIPT_PATH))
generate_metrics = importlib.util.module_from_spec(spec)
sys.modules["generate_metrics"] = generate_metrics
spec.loader.exec_module(generate_metrics)


class MockWorkflowStage(Enum):
    REQUEST_RECEIVED = "REQUEST_RECEIVED"
    PLANNING = "PLANNING"
    CONTEXT_RETRIEVAL = "CONTEXT_RETRIEVAL"
    SECURITY_CHECK = "SECURITY_CHECK"
    IMPACT_ANALYSIS = "IMPACT_ANALYSIS"
    GENERATION = "GENERATION"
    COMPLETE = "COMPLETE"
    BLOCKED = "BLOCKED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    TEST_GENERATION = "TEST_GENERATION"
    BUILD_AND_TEST = "BUILD_AND_TEST"
    CICD_GATE = "CICD_GATE"


class TestGenerateMetrics(unittest.TestCase):

    def test_get_git_commit_hash_success(self):
        mock_res = MagicMock()
        mock_res.stdout = "abc123456789def\n"
        with patch("subprocess.run", return_value=mock_res):
            commit = generate_metrics.get_git_commit_hash()
            self.assertEqual(commit, "abc123456789def")

    def test_get_git_commit_hash_failure(self):
        with patch("subprocess.run", side_effect=Exception("Git error")):
            commit = generate_metrics.get_git_commit_hash()
            self.assertEqual(commit, "UNKNOWN_COMMIT")

    def test_get_machine_specs(self):
        specs = generate_metrics.get_machine_specs()
        if not isinstance(specs, dict):
            specs = {}
        self.assertIn("os", specs)
        self.assertIn("platform", specs)
        self.assertIn("architecture", specs)
        self.assertIn("processor", specs)
        self.assertIn("cpu_cores_logical", specs)
        self.assertIn("ram_gb_total", specs)
        self.assertIn("python_version", specs)
        self.assertIsInstance(specs.get("cpu_cores_logical", 0), int)

    def test_get_endpoint_metrics(self):
        mock_route1 = MagicMock()
        mock_route1.path = "/security/scan"
        mock_route1.methods = ["POST"]

        mock_route2 = MagicMock()
        mock_route2.path = "/agent/run"
        mock_route2.methods = ["GET"]

        mock_app = MagicMock()
        mock_app.routes = [mock_route1, mock_route2]

        mock_app_module = MagicMock()
        mock_app_module.app = mock_app

        with patch.dict(sys.modules, {"app": MagicMock(), "app.main": mock_app_module}):
            metrics = generate_metrics.get_endpoint_metrics()
            self.assertEqual(metrics["total_kavach_routes"], 2)
            self.assertIn("mounted_subapplications", metrics)
            self.assertEqual(metrics["breakdown_by_subsystem"]["core_security"], 1)
            self.assertEqual(metrics["breakdown_by_subsystem"]["agent_orchestration"], 1)

    def test_get_pipeline_definition(self):
        mock_state_module = MagicMock()
        mock_state_module.WorkflowStage = MockWorkflowStage

        with patch.dict(sys.modules, {"app": MagicMock(), "app.agent": MagicMock(), "app.agent.state": mock_state_module}):
            pipeline = generate_metrics.get_pipeline_definition()
            self.assertEqual(pipeline["active_stages_count"], 6)
            self.assertEqual(pipeline["terminal_states_count"], 3)
            self.assertEqual(pipeline["total_enum_stages_defined"], len(MockWorkflowStage))

    def test_run_evaluators(self):
        mock_detector_module = MagicMock()
        mock_detector_module.detect_pii.side_effect = lambda text: ["pii_found"] if "sensitive" in text else []

        sample_corpus = json.dumps([
            {"text": "sensitive data", "sensitive": True, "entity_type": "PAN"},
            {"text": "clean data", "sensitive": False, "entity_type": "safe"}
        ])

        with patch.dict(sys.modules, {"app": MagicMock(), "app.security": MagicMock(), "app.security.detector": mock_detector_module}):
            with patch("builtins.open", mock_open(read_data=sample_corpus)):
                res = generate_metrics.run_evaluators()
                self.assertIn("v1_dataset", res)
                self.assertIn("v2_held_out_dataset", res)
                self.assertEqual(res["v1_dataset"]["sample_count"], 2)
                self.assertEqual(res["v1_dataset"]["overall_metrics"]["precision"], 1.0)
                self.assertEqual(res["v1_dataset"]["overall_metrics"]["recall"], 1.0)

    def test_run_red_team_benchmark(self):
        mock_simulator_module = MagicMock()
        mock_simulator_module.run_cyber_attack_simulation.return_value = {
            "total_attacks_tested": 15,
            "attacks_intercepted": 15,
            "interception_rate_percent": 100.0,
        }
        mock_simulator_module.CYBER_ATTACK_CORPUS = [1] * 15

        with patch.dict(sys.modules, {"app": MagicMock(), "app.security": MagicMock(), "app.security.cyber_attack_simulator": mock_simulator_module}):
            res = generate_metrics.run_red_team_benchmark()
            self.assertEqual(res["total_attack_vectors"], 15)
            self.assertEqual(res["attacks_intercepted"], 15)
            self.assertEqual(res["interception_rate_percent"], 100.0)

    def test_run_latency_benchmarks(self):
        mock_detector_module = MagicMock()
        mock_detector_module.detect_pii.return_value = []

        mock_secret_module = MagicMock()
        mock_secret_module.detect_secrets.return_value = []

        mock_orchestrator_module = MagicMock()
        mock_orchestrator_module.run_workflow.return_value = {}

        modules_patch = {
            "app": MagicMock(),
            "app.security": MagicMock(),
            "app.security.detector": mock_detector_module,
            "app.security.secret_detector": mock_secret_module,
            "app.agent": MagicMock(),
            "app.agent.orchestrator": mock_orchestrator_module,
        }

        with patch.dict(sys.modules, modules_patch):
            res = generate_metrics.run_latency_benchmarks(num_runs=3)
            self.assertEqual(res["benchmark_runs_count"], 3)
            self.assertIn("pii_detector_latency", res)
            self.assertIn("secret_detector_latency", res)
            self.assertIn("agent_workflow_e2e_latency", res)
            self.assertEqual(res["pii_detector_latency"]["runs"], 3)

    def test_get_test_suite_inventory(self):
        inv = generate_metrics.get_test_suite_inventory()
        self.assertIn("deterministic_verification_suites", inv)
        self.assertIn("full_repository_pytest_inventory", inv)
        self.assertEqual(inv["deterministic_verification_suites"]["total_deterministic_tests"], 300)

    def test_render_markdown(self):
        metrics = {
            "metadata": {
                "generated_at": "2025-01-01T00:00:00Z",
                "git_commit_hash": "abc1234",
                "source_of_truth_script": "scripts/generate_metrics.py",
                "principle": "SSOT"
            },
            "machine_specs": {
                "os": "Linux 5.4",
                "architecture": "x86_64",
                "processor": "Intel",
                "cpu_cores_logical": 8,
                "ram_gb_total": 16.0,
                "python_version": "3.10.0"
            },
            "test_inventory": {
                "deterministic_verification_suites": {"total_deterministic_tests": 300},
                "full_repository_pytest_inventory": {"total_pytest_tests_repository": 641}
            },
            "endpoints": {
                "total_kavach_routes": 10,
                "mounted_subapplications": {"/bank": "Bank", "/results": "Results"},
                "total_endpoints_all_platforms": 32,
                "breakdown_by_subsystem": {
                    "core_security": 2,
                    "agent_orchestration": 2,
                    "threat_intel_and_v3": 2,
                    "adk_and_crew": 2,
                    "rag_and_ingestion": 1,
                    "observability_and_eval": 1,
                    "system_and_static": 0
                }
            },
            "pipeline_architecture": {
                "active_stages_count": 6,
                "terminal_states_count": 3
            },
            "evaluators": {
                "v1_dataset": {
                    "dataset_name": "v1.json",
                    "sample_count": 50,
                    "authorship": "Author",
                    "overall_metrics": {"precision": 1.0, "recall": 1.0, "f1": 1.0, "true_positives": 50, "false_positives": 0, "false_negatives": 0, "true_negatives": 0}
                },
                "v2_held_out_dataset": {
                    "dataset_name": "v2.json",
                    "sample_count": 45,
                    "authorship": "Author V2",
                    "overall_metrics": {"precision": 0.9, "recall": 1.0, "f1": 0.95, "true_positives": 25, "false_positives": 3, "false_negatives": 0, "true_negatives": 17},
                    "known_edge_case_notes": "None"
                }
            },
            "red_team_simulation": {
                "total_attack_vectors": 15,
                "attacks_intercepted": 15,
                "interception_rate_percent": 100.0,
                "dataset_caveat": "None"
            },
            "latency_benchmarks": {
                "pii_detector_latency": {"runs": 30, "median_ms": 1.0, "p95_ms": 2.0, "min_ms": 0.5, "max_ms": 3.0},
                "secret_detector_latency": {"runs": 30, "median_ms": 1.0, "p95_ms": 2.0, "min_ms": 0.5, "max_ms": 3.0},
                "agent_workflow_e2e_latency": {"runs": 30, "median_ms": 10.0, "p95_ms": 20.0, "min_ms": 5.0, "max_ms": 30.0}
            }
        }
        md = generate_metrics.render_markdown(metrics)
        self.assertIn("# KAVACH System Metrics (Single Source of Truth)", md)
        self.assertIn("abc1234", md)
        self.assertIn("Linux 5.4", md)


if __name__ == "__main__":
    unittest.main()
