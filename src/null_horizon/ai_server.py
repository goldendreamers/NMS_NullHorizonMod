"""Local HTTP AI Dialogue & Mission State Server for NMS Proxy DLL.

Runs natively on the Linux Mint host (outside Steam Proton) at 127.0.0.1:17420,
receiving hooked NMS string IDs + original vanilla text and returning concise,
in-character Null Horizon steering dialogue backed by GPU Ollama with fast fallback.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
from typing import Any

from pathlib import Path

from .alien_lexicon import AlienFaction, AlienLexicon
from .npc_ai_agent import NPCAIAgent, NPCAIAgentConfig, generate_survivor
from .proc_structures import one_rumor, structures_for_seed
from .story_arc import Stage, StoryDirector
from .traveler_memory import TravelerMemory


_TALK_PAGE = (Path(__file__).resolve().parent / "talk_page.html").read_text(encoding="utf-8")
_DEFAULT_MEMORY = Path.home() / "nms_mod_work" / "state" / "traveler_memory.json"


class NullHorizonServiceState:
    def __init__(
        self,
        config: NPCAIAgentConfig | None = None,
        sync_wait_sec: float = 1.8,
        memory_path: Path | None = _DEFAULT_MEMORY,
    ) -> None:
        self.story = StoryDirector()
        self.lexicon = AlienLexicon()
        self.survivor = generate_survivor(313)
        self.agent = NPCAIAgent(self.survivor, self.story, config or NPCAIAgentConfig())
        self.memory = TravelerMemory.load(memory_path)
        if self.memory.branch in ("escape", "fight", "undecided"):
            self.story.branch_choice = self.memory.branch
        self.sync_wait_sec = sync_wait_sec
        self.history: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def _apply_memory_to_agent(self) -> None:
        self.story.branch_choice = self.memory.branch if self.memory.branch in ("escape", "fight") else self.story.branch_choice
        if self.memory.branch in ("escape", "fight", "undecided"):
            self.story.branch_choice = self.memory.branch
        self.agent.memory_summary = self.memory.summary()
        self.agent.traveler_name = self.memory.name
        self.agent.rumor = one_rumor(self.memory.seed or 1, len(self.memory.turns))

    def handle_rewrite(self, payload: dict[str, Any]) -> dict[str, Any]:
        loc_id = str(payload.get("loc_id", "")).strip()
        orig_text = str(payload.get("orig_text", "")).strip()
        race = str(payload.get("race", self.agent.world_context.get("nms_race", "Korvax")))
        planet = str(payload.get("planet", self.agent.world_context.get("planet_name", "Frontier World")))
        branch = str(payload.get("branch", "")).strip().lower()
        if branch in ("undecided", "escape", "fight"):
            with self._lock:
                self.memory.note_game_branch(branch)
                self._apply_memory_to_agent()
        elif "act" in payload:
            try:
                act_num = int(payload["act"])
                if 1 <= act_num <= 6:
                    with self._lock:
                        self.story.current_stage = Stage(act_num - 1)
            except (TypeError, ValueError):
                pass
        with self._lock:
            self._apply_memory_to_agent()
        self.agent.update_world_context(nms_race=race, planet_name=planet)

        # Wait up to sync_wait_sec on worker thread (keeps NMS dialogue synchronous-ready
        # when interaction opens while capping any slow LLM stall cleanly via offline fallback).
        done = threading.Event()
        result_box: dict[str, Any] = {}

        def _cb(reply: str, from_llm: bool) -> None:
            result_box["text"] = reply
            result_box["from_llm"] = from_llm
            done.set()

        fallback = self.agent.rewrite_vanilla_dialogue_async(orig_text, _cb, loc_id=loc_id)
        if not done.wait(timeout=self.sync_wait_sec):
            text = fallback
            from_llm = False
        else:
            text = str(result_box.get("text") or fallback)
            from_llm = bool(result_box.get("from_llm", False))

        with self._lock:
            self.story.record_event("talked_npc")
            info = self.story.get_current_info()
            entry = {
                "ts": time.strftime("%H:%M:%S"),
                "loc_id": loc_id,
                "orig": orig_text[:120],
                "rewritten": text,
                "from_llm": from_llm,
                "chapter": info["chapter"],
            }
            self.history.append(entry)
            if len(self.history) > 30:
                self.history.pop(0)

        return {
            "text": text,
            "from_llm": from_llm,
            "chapter": info["chapter"],
            "objective": info["objective"],
            "callsign": self.survivor.callsign,
        }

    def handle_talk(self, payload: dict[str, Any]) -> dict[str, Any]:
        text = str(payload.get("text", "")).strip()
        if not text:
            return {"error": "empty", "text": ""}
        with self._lock:
            requested = self.memory.remember_player_line(text)
            self._apply_memory_to_agent()
        reply, from_llm = self.agent.consult_traveler(text)
        who = self.memory.name.strip()
        if who and who.lower() not in reply.lower():
            reply = f"{who} — {reply}" if reply else reply
        note = ""
        if requested in ("escape", "fight"):
            label = "Ghost Run" if requested == "escape" else "Stand & Fight"
            note = (
                f"I will speak as if you chose {label}. "
                "In the game log, open Null Horizon: Change Protocol and pick that path so the quest matches."
            )
        with self._lock:
            self.memory.remember_agent_line(reply)
            info = self.story.get_current_info()
        return {
            "text": reply,
            "from_llm": from_llm,
            "note": note,
            "name": self.memory.name,
            "branch": info["branch_choice"],
            "direction": info["direction"],
        }

    def handle_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        event_name = str(payload.get("event", "")).strip()
        amount = int(payload.get("amount", 1))
        with self._lock:
            if event_name:
                self.story.record_event(event_name, amount)
            if "planet_name" in payload or "hazard" in payload or "wanted_tier" in payload or "stealth_masked" in payload:
                ctx_updates = {
                    k: payload[k]
                    for k in ("planet_name", "hazard", "wanted_tier", "stealth_masked", "nms_race")
                    if k in payload
                }
                self.agent.update_world_context(**ctx_updates)
            return self.status_dict()

    def status_dict(self) -> dict[str, Any]:
        self._apply_memory_to_agent()
        info = self.story.get_current_info()
        sites = [
            {"kind": s.kind, "name": s.name, "bearing": s.bearing, "building": s.building_class}
            for s in structures_for_seed(self.memory.seed or 1)
        ]
        return {
            "survivor": f"{self.survivor.full_name} ({self.survivor.callsign})",
            "trust": round(self.survivor.trust_index, 2),
            "morale": round(self.survivor.morale, 2),
            "story": info,
            "memory_name": self.memory.name,
            "memory": self.memory.summary(),
            "structures": sites,
            "world": dict(self.agent.world_context),
            "recent": list(self.history[-8:]),
        }


def make_server(host: str, port: int, state: NullHorizonServiceState) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, data: dict[str, Any]) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/talk":
                raw = _TALK_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            elif path == "/status" or path == "/":
                self._send_json(200, state.status_dict())
            elif path == "/health":
                self._send_json(200, {"ok": True})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self) -> None:
            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                payload = json.loads(body) if body.strip() else {}
            except (ValueError, UnicodeDecodeError):
                self._send_json(400, {"error": "invalid json"})
                return

            if self.path == "/rewrite":
                self._send_json(200, state.handle_rewrite(payload))
            elif self.path == "/talk":
                self._send_json(200, state.handle_talk(payload))
            elif self.path == "/event":
                self._send_json(200, state.handle_event(payload))
            else:
                self._send_json(404, {"error": "not found"})

    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Null Horizon NMS AI Dialogue Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=17420)
    parser.add_argument("--model", default="qwen2.5:1.5b")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434/api/chat")
    parser.add_argument("--sync-wait-ms", type=int, default=6500)
    args = parser.parse_args()

    cfg = NPCAIAgentConfig(
        api_url=args.ollama_url,
        model_name=args.model,
        request_timeout_sec=max(0.5, args.sync_wait_ms / 1000.0),
    )
    state = NullHorizonServiceState(cfg, sync_wait_sec=args.sync_wait_ms / 1000.0)
    server = make_server(args.host, args.port, state)
    print(f"[NullHorizon] Listening on http://{args.host}:{args.port} (model={args.model})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
