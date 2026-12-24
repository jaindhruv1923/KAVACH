import sys
import os
import unittest

# Dynamic path setup for modules import
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
BACKEND_DIR = os.path.join(REPO_ROOT, "PRJ-IV &AgenticAi Final Work", "kavach_platform", "01_KAVACH_Platform", "backend")

for path in [REPO_ROOT, BACKEND_DIR]:
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from app.a2a.protocol import A2AMessage, A2AMessageType, A2APeerInfo, A2ABus, global_a2a_bus
except ImportError:
    from backend.app.a2a.protocol import A2AMessage, A2AMessageType, A2APeerInfo, A2ABus, global_a2a_bus


class TestA2AMessage(unittest.TestCase):
    def test_message_creation_and_signature(self):
        msg = A2AMessage(
            sender_agent_id="agent_a",
            receiver_agent_id="agent_b",
            message_type=A2AMessageType.HANDSHAKE,
            payload={"key": "value"}
        )
        self.assertIsNotNone(msg.message_id)
        self.assertIsNotNone(msg.conversation_id)
        self.assertIsNotNone(msg.signature)
        self.assertEqual(msg.sender_agent_id, "agent_a")
        self.assertEqual(msg.receiver_agent_id, "agent_b")

    def test_to_dict_and_from_dict(self):
        msg = A2AMessage(
            sender_agent_id="agent_a",
            receiver_agent_id="agent_b",
            message_type=A2AMessageType.TASK_DELEGATION,
            payload={"task": "scan"},
            conversation_id="conv-123",
            message_id="msg-123",
            timestamp=1000.0
        )
        dict_data = msg.to_dict()
        self.assertEqual(dict_data["message_id"], "msg-123")
        self.assertEqual(dict_data["message_type"], "TASK_DELEGATION")

        reconstructed = A2AMessage.from_dict(dict_data)
        self.assertEqual(reconstructed.message_id, "msg-123")
        self.assertEqual(reconstructed.sender_agent_id, "agent_a")
        self.assertEqual(reconstructed.receiver_agent_id, "agent_b")
        self.assertEqual(reconstructed.message_type, A2AMessageType.TASK_DELEGATION)
        self.assertEqual(reconstructed.payload, {"task": "scan"})


class TestA2APeerInfo(unittest.TestCase):
    def test_peer_info_to_dict(self):
        peer = A2APeerInfo("agent_1", "Gatekeeper", ["pii_detection"], "http://localhost:8000")
        pdict = peer.to_dict()
        self.assertEqual(pdict["agent_id"], "agent_1")
        self.assertEqual(pdict["role"], "Gatekeeper")
        self.assertEqual(pdict["capabilities"], ["pii_detection"])
        self.assertEqual(pdict["endpoint"], "http://localhost:8000")


class TestA2ABus(unittest.TestCase):
    def setUp(self):
        self.bus = A2ABus()

    def test_register_and_list_peers(self):
        self.bus.register_peer("agent_1", "role_1", ["cap_1"])
        peers = self.bus.list_peers()
        self.assertEqual(len(peers), 1)
        self.assertEqual(peers[0]["agent_id"], "agent_1")

    def test_subscribe_and_dispatch(self):
        received = []

        def handler(msg):
            received.append(msg)
            return A2AMessage(
                sender_agent_id=msg.receiver_agent_id,
                receiver_agent_id=msg.sender_agent_id,
                message_type=A2AMessageType.TASK_RESPONSE,
                payload={"status": "ok"},
                conversation_id=msg.conversation_id
            )

        self.bus.subscribe("agent_2", handler)

        msg = A2AMessage(
            sender_agent_id="agent_1",
            receiver_agent_id="agent_2",
            message_type=A2AMessageType.TASK_DELEGATION,
            payload={"do": "something"}
        )

        responses = self.bus.dispatch(msg)
        self.assertEqual(len(received), 1)
        self.assertEqual(len(responses), 1)
        self.assertEqual(responses[0].payload, {"status": "ok"})

    def test_dispatch_wildcard(self):
        called = []

        def handler1(msg):
            called.append("h1")
            return None

        def handler2(msg):
            called.append("h2")
            return None

        self.bus.subscribe("agent_1", handler1)
        self.bus.subscribe("agent_2", handler2)

        msg = A2AMessage(
            sender_agent_id="agent_0",
            receiver_agent_id="*",
            message_type=A2AMessageType.STATUS_HEARTBEAT,
            payload={}
        )
        self.bus.dispatch(msg)
        self.assertIn("h1", called)
        self.assertIn("h2", called)

    def test_dispatch_exception_handling(self):
        def faulty_handler(msg):
            raise RuntimeError("Handler failed")

        self.bus.subscribe("agent_err", faulty_handler)
        msg = A2AMessage(
            sender_agent_id="agent_0",
            receiver_agent_id="agent_err",
            message_type=A2AMessageType.STATUS_HEARTBEAT,
            payload={}
        )
        responses = self.bus.dispatch(msg)
        self.assertEqual(responses, [])

    def test_conduct_consensus_vote_approved(self):
        def voter_handler(msg):
            return A2AMessage(
                sender_agent_id=msg.receiver_agent_id,
                receiver_agent_id=msg.sender_agent_id,
                message_type=A2AMessageType.CONSENSUS_VOTE,
                payload={"vote": "APPROVE"},
                conversation_id=msg.conversation_id
            )

        self.bus.subscribe("voter_1", voter_handler)
        self.bus.subscribe("voter_2", voter_handler)

        result = self.bus.conduct_consensus_vote({"patch": "apply"}, ["voter_1", "voter_2"])
        self.assertTrue(result["consensus_reached"])
        self.assertEqual(result["final_verdict"], "APPROVED")

    def test_conduct_consensus_vote_rejected(self):
        def reject_handler(msg):
            return A2AMessage(
                sender_agent_id=msg.receiver_agent_id,
                receiver_agent_id=msg.sender_agent_id,
                message_type=A2AMessageType.CONSENSUS_VOTE,
                payload={"vote": "REJECT"},
                conversation_id=msg.conversation_id
            )

        self.bus.subscribe("voter_1", reject_handler)
        self.bus.subscribe("voter_2", reject_handler)

        result = self.bus.conduct_consensus_vote({"patch": "apply"}, ["voter_1", "voter_2"])
        self.assertFalse(result["consensus_reached"])
        self.assertEqual(result["final_verdict"], "REJECTED")


class TestGlobalA2ABus(unittest.TestCase):
    def test_global_bus_initial_peers(self):
        peers = global_a2a_bus.list_peers()
        peer_ids = [p["agent_id"] for p in peers]
        self.assertIn("sentinel_agent", peer_ids)
        self.assertIn("retriever_agent", peer_ids)
        self.assertIn("coder_agent", peer_ids)
        self.assertIn("auditor_agent", peer_ids)


if __name__ == "__main__":
    unittest.main()
