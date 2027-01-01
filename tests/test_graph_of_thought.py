import importlib.util
import os
import sys
import unittest

# Safe sys.path and fallback import resolution
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
BACKEND_DIR = os.path.join(
    REPO_ROOT,
    "PRJ-IV &AgenticAi Final Work",
    "kavach_platform",
    "01_KAVACH_Platform",
    "backend",
)

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

try:
    from app.agent.graph_of_thought import (
        GraphOfThought,
        ThoughtState,
        ThoughtVertex,
        run_got_reasoning_pipeline,
    )
except ImportError:
    file_path = os.path.join(
        BACKEND_DIR, "app", "agent", "graph_of_thought.py"
    )
    spec = importlib.util.spec_from_file_location("graph_of_thought", file_path)
    if spec and spec.loader:
        got_module = importlib.util.module_from_spec(spec)
        sys.modules["graph_of_thought"] = got_module
        spec.loader.exec_module(got_module)
        GraphOfThought = got_module.GraphOfThought
        ThoughtState = got_module.ThoughtState
        ThoughtVertex = got_module.ThoughtVertex
        run_got_reasoning_pipeline = got_module.run_got_reasoning_pipeline


class TestThoughtVertex(unittest.TestCase):
    def test_vertex_initialization(self):
        vertex = ThoughtVertex(
            id="T-001",
            thought="Test thought",
            rationale="Test rationale",
            score=0.75,
        )
        self.assertEqual(vertex.id, "T-001")
        self.assertEqual(vertex.thought, "Test thought")
        self.assertEqual(vertex.rationale, "Test rationale")
        self.assertEqual(vertex.score, 0.75)
        self.assertEqual(vertex.state, ThoughtState.CANDIDATE)
        self.assertEqual(vertex.parent_ids, [])
        self.assertEqual(vertex.children_ids, [])

    def test_to_dict_conversion(self):
        vertex = ThoughtVertex(
            id="T-002",
            thought="Sample thought",
            rationale="Sample rationale",
            score=0.8888,
            state=ThoughtState.ACTIVE,
            parent_ids=["T-001"],
            metadata={"key": "val"},
        )
        vertex_dict = vertex.to_dict()
        self.assertEqual(vertex_dict["id"], "T-002")
        self.assertEqual(vertex_dict["score"], 0.889)
        self.assertEqual(vertex_dict["state"], "active")
        self.assertEqual(vertex_dict["parent_ids"], ["T-001"])
        self.assertEqual(vertex_dict["metadata"], {"key": "val"})


class TestGraphOfThought(unittest.TestCase):
    def setUp(self):
        self.got = GraphOfThought(task_goal="Mitigate security vulnerability")

    def test_add_thought_root(self):
        vertex = self.got.add_thought(
            thought="Root idea",
            rationale="Rationale",
            score=0.7,
        )
        self.assertEqual(vertex.id, "T-001")
        self.assertIn("T-001", self.got.vertices)
        self.assertIn("T-001", self.got.root_ids)

    def test_add_thought_with_parent(self):
        parent_vertex = self.got.add_thought(thought="Idea 1", score=0.6)
        child_vertex = self.got.add_thought(thought="Idea 2", score=0.8, parent_ids=[parent_vertex.id])
        self.assertNotIn(child_vertex.id, self.got.root_ids)
        self.assertIn(child_vertex.id, self.got.vertices[parent_vertex.id].children_ids)

    def test_aggregate_thoughts(self):
        parent1 = self.got.add_thought(thought="Idea 1", score=0.6)
        parent2 = self.got.add_thought(thought="Idea 2", score=0.7)
        aggregated = self.got.aggregate_thoughts(
            parent_vertex_ids=[parent1.id, parent2.id],
            synthesized_thought="Combined idea",
            rationale="Merges v1 and v2",
            score=0.9,
        )
        self.assertEqual(aggregated.state, ThoughtState.AGGREGATED)
        self.assertEqual(aggregated.parent_ids, [parent1.id, parent2.id])
        self.assertIn(aggregated.id, self.got.vertices[parent1.id].children_ids)
        self.assertIn(aggregated.id, self.got.vertices[parent2.id].children_ids)

    def test_aggregate_thoughts_invalid_parents(self):
        with self.assertRaises(ValueError):
            self.got.aggregate_thoughts(
                parent_vertex_ids=["INVALID_ID"],
                synthesized_thought="Fails",
                rationale="No parents",
                score=0.5,
            )

    def test_refine_thought(self):
        base_vertex = self.got.add_thought(thought="Base idea", score=0.5)
        refined = self.got.refine_thought(
            vertex_id=base_vertex.id,
            refined_thought="Refined idea",
            rationale="Improved precision",
            improved_score=0.85,
        )
        self.assertEqual(refined.state, ThoughtState.REFINED)
        self.assertEqual(refined.parent_ids, [base_vertex.id])
        self.assertEqual(refined.metadata["score_delta"], 0.35)

    def test_refine_thought_missing_vertex(self):
        with self.assertRaises(KeyError):
            self.got.refine_thought(
                vertex_id="NON_EXISTENT",
                refined_thought="Idea",
                rationale="Rationale",
                improved_score=0.9,
            )

    def test_prune_suboptimal(self):
        weak_candidate = self.got.add_thought(thought="Weak idea", score=0.2, state=ThoughtState.CANDIDATE)
        strong_active = self.got.add_thought(thought="Strong idea", score=0.8, state=ThoughtState.ACTIVE)
        terminal_weak = self.got.add_thought(thought="Terminal weak", score=0.1, state=ThoughtState.TERMINAL)

        pruned_ids = self.got.prune_suboptimal(threshold=0.5)
        self.assertEqual(pruned_ids, [weak_candidate.id])
        self.assertEqual(self.got.vertices[weak_candidate.id].state, ThoughtState.PRUNED)
        self.assertEqual(self.got.vertices[strong_active.id].state, ThoughtState.ACTIVE)
        self.assertEqual(self.got.vertices[terminal_weak.id].state, ThoughtState.TERMINAL)

    def test_get_best_path(self):
        step1 = self.got.add_thought(thought="Step 1", score=0.5)
        step2 = self.got.add_thought(thought="Step 2", score=0.8, parent_ids=[step1.id])
        best_path = self.got.get_best_path()
        self.assertEqual(len(best_path), 2)
        self.assertEqual(best_path[0]["id"], step1.id)
        self.assertEqual(best_path[1]["id"], step2.id)

    def test_get_best_path_empty(self):
        self.assertEqual(self.got.get_best_path(), [])

    def test_export_graph(self):
        root_vertex = self.got.add_thought(thought="Idea 1", score=0.7)
        _child_vertex = self.got.add_thought(thought="Idea 2", score=0.9, parent_ids=[root_vertex.id])
        exported = self.got.export_graph()
        self.assertEqual(exported["task_goal"], "Mitigate security vulnerability")
        self.assertEqual(exported["total_vertices"], 2)
        self.assertEqual(len(exported["nodes"]), 2)
        self.assertEqual(len(exported["edges"]), 1)
        self.assertEqual(exported["final_score"], 0.9)
        self.assertIn("GoT synthesized", exported["summary"])


class TestPipeline(unittest.TestCase):
    def test_run_got_reasoning_pipeline(self):
        result = run_got_reasoning_pipeline("Prevent SQL Injection")
        self.assertIn("task_goal", result)
        self.assertEqual(result["task_goal"], "Prevent SQL Injection")
        self.assertGreaterEqual(result["total_vertices"], 5)
        self.assertGreater(result["final_score"], 0.9)


if __name__ == "__main__":
    unittest.main()
