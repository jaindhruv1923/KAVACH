import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../PRJ-IV &AgenticAi Final Work/kavach_platform/01_KAVACH_Platform/backend')))

from app.security.statutory_compliance import StatutoryRegulatoryEngine


class TestStatutoryRegulatoryEngine(unittest.TestCase):
    def setUp(self):
        self.engine = StatutoryRegulatoryEngine()

    def test_statutory_mappings_exist(self):
        self.assertIn("STAGE_01_SENTINEL_GATE", self.engine.STATUTORY_MAPPINGS)
        self.assertIn("STAGE_05_BHARAT_ESCROW", self.engine.STATUTORY_MAPPINGS)

    def test_generate_compliance_dossier_default(self):
        dossier = self.engine.generate_compliance_dossier({})
        self.assertEqual(dossier["workflow_id"], "WORKFLOW-GEN-8921")
        self.assertEqual(dossier["statutory_violations_detected"], 0)
        self.assertEqual(dossier["overall_legal_rating"], "FULL_STATUTORY_COMPLIANCE (100%)")
        self.assertGreater(dossier["evaluated_stages_count"], 0)
        self.assertIn("statutory_matrix", dossier)

    def test_generate_compliance_dossier_custom_metadata(self):
        metadata = {"workflow_id": "CUSTOM-WF-1234"}
        dossier = self.engine.generate_compliance_dossier(metadata)
        self.assertEqual(dossier["workflow_id"], "CUSTOM-WF-1234")
        self.assertIn("Republic of India (DPDP Act 2023, RBI)", dossier["jurisdictions_certified"])


if __name__ == "__main覚えてない__":
    unittest.main()
