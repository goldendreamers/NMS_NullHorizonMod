"""Tests for Null Horizon local HTTP server handling rewrite & mission events."""

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib import request as urlrequest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from null_horizon.ai_server import NullHorizonServiceState, make_server
from null_horizon.npc_ai_agent import NPCAIAgentConfig


class TestAIServer(unittest.TestCase):
    def test_rewrite_and_event_endpoints(self) -> None:
        cfg = NPCAIAgentConfig(api_url="http://127.0.0.1:59999/v1/chat/completions", request_timeout_sec=0.05)
        mem = Path(tempfile.mkdtemp()) / "mem.json"
        state = NullHorizonServiceState(cfg, sync_wait_sec=0.5, memory_path=mem)
        srv = make_server("127.0.0.1", 0, state)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            req = urlrequest.Request(
                f"http://127.0.0.1:{port}/rewrite",
                data=json.dumps({
                    "loc_id": "ALL_1_RADIO_DESC_1",
                    "orig_text": "The metallic traveller gazes silently at your multitool.",
                    "race": "Korvax",
                    "planet": "Aurelia IV",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlrequest.urlopen(req, timeout=2.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            self.assertIn("text", data)
            self.assertIn("ACT I", data["text"])

            ev_req = urlrequest.Request(
                f"http://127.0.0.1:{port}/event",
                data=json.dumps({"event": "scan_discovery", "amount": 2}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlrequest.urlopen(ev_req, timeout=2.0) as resp:
                st = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(st["story"]["progress"]["scans"], 2)

            talk = urlrequest.Request(
                f"http://127.0.0.1:{port}/talk",
                data=json.dumps({"text": "My name is Nimrod and I want to flee"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlrequest.urlopen(talk, timeout=2.0) as resp:
                spoken = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(spoken["name"], "Nimrod")
            self.assertEqual(spoken["branch"], "escape")
            self.assertIn("Nimrod", spoken["text"])
            self.assertIn("Change Protocol", spoken["note"])
            with urlrequest.urlopen(f"http://127.0.0.1:{port}/talk", timeout=2.0) as page:
                html = page.read().decode("utf-8")
            self.assertIn("Null Horizon contact", html)
            self.assertIn("SpeechRecognition", html)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
