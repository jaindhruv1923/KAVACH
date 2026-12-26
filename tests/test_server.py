import os
import sys
import unittest
from fastapi.testclient import TestClient

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
SERVER_DIR = os.path.join(
    WORKSPACE_ROOT,
    "PRJ-IV &AgenticAi Final Work",
    "kavach_platform",
    "02_Banking_and_Results_Dashboard",
    "implementation_banks",
)

for p in [WORKSPACE_ROOT, SERVER_DIR]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

from server import app


class TestServerEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_check(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("status"), "HEALTHY")

    def test_get_accounts(self):
        response = self.client.get("/api/bank/accounts")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("accounts", data)

    def test_scan_memo_safe(self):
        response = self.client.post("/api/scan-memo", json={"memo": "Payment for monthly invoice"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("is_safe", data)
        self.assertTrue(data["is_safe"])

    def test_mcp_tools_list(self):
        response = self.client.get("/api/mcp/tools")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("tools", data)
        self.assertGreater(len(data["tools"]), 0)

    def test_get_single_account_not_found(self):
        response = self.client.get("/api/accounts/NONEXISTENT999")
        self.assertEqual(response.status_code, 404)

    def test_transfer_funds_invalid_amount(self):
        response = self.client.post(
            "/api/transfer",
            json={
                "sender_acc": "SBIN00012345678",
                "receiver_acc": "ICIC00045678901",
                "amount": -100.0,
                "memo": "Invalid transfer"
            }
        )
        self.assertEqual(response.status_code, 422)

    def test_mcp_invoke_tool_invalid_transfer_negative_amount(self):
        response = self.client.post(
            "/api/mcp/invoke-tool",
            json={
                "tool_name": "bank_transfer",
                "arguments": {
                    "sender_acc": "SBIN00012345678",
                    "receiver_acc": "ICIC00045678901",
                    "amount": -500.0,
                    "memo": "Negative amount test"
                },
                "agent_role": "AUTONOMOUS_PAYMENT_AGENT"
            }
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("jsonrpc"), "2.0")
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
