"""Extracted OCEAN Survivor Profiles & Non-Blocking AI NPC Dialogue Agent.

Designed specifically for rewriting/extending hooked vanilla No Man's Sky NPC
dialogue text via an async local LLM (Ollama) so the NMS render/VR thread
never stalls, while steering the player toward active Null Horizon story goals.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import IntEnum
import json
import math
import random
import re
import threading
import time
from typing import Any, Callable
from urllib import error as urlerror, request as urlrequest

from .story_arc import StageDefinition, StoryDirector

_DELAY_RE = re.compile(r"<DELAY>\s*[0-9.]+\s*<>")
_MARKUP_RE = re.compile(r"<[^>]*>")


def clean_nms_text(raw_text: str) -> str:
    """Strip NMS inline tags like <DELAY>0.5<> or <STELLAR>...<> for clean LLM input."""
    no_delay = _DELAY_RE.sub("", raw_text)
    cleaned = _MARKUP_RE.sub("", no_delay)
    return " ".join(cleaned.split())


def sanitize_llm_reply(raw_reply: str, max_chars: int) -> str:
    """Remove accidental outer wrapping quotes or markup from an LLM dialogue reply."""
    text = clean_nms_text(raw_reply)
    if len(text) >= 2 and text.startswith('"') and text.endswith('"') and text.count('"') == 2:
        text = text[1:-1].strip()
    return text[:max_chars].strip()


def infer_race_from_loc_id(loc_id: str, default_race: str = "frontier contact") -> str:
    u = loc_id.upper()
    if u.startswith("TRA_") or "_TRA_" in u:
        return "Gek trader"
    if u.startswith("WAR_") or "_WAR_" in u:
        return "Vy'keen warrior"
    if u.startswith("EXP_") or "_EXP_" in u:
        return "Korvax scientist"
    if u.startswith("FTH_") or "_FTH_" in u:
        return "Traveller wanderer"
    if u.startswith("ALL_") or u.startswith("DNT_"):
        return default_race
    return default_race


class Faction(IntEnum):
    MINING_GUILD = 0
    LUNAR_DEFENSE_GUARD = 1
    DEEP_VOID_CARTEL = 2
    FRONTIER_CIVILIAN = 3


FIRST_NAMES = ("Elena", "Marcus", "Kaelen", "Sora", "Devon", "Rhea", "Tarek", "Yuki", "Jarek", "Cass")
LAST_NAMES = ("Vance", "Kowalski", "Chen", "Sterling", "O'Connor", "Solomon", "Harker", "Novak", "Lind", "Cross")
CALLSIGNS = ("Wrench", "Ghost", "Sparrow", "Anvil", "Cipher", "Rook", "Rust", "Beacon", "Spike", "Echo")


@dataclass
class SurvivorProfile:
    survivor_seed: int
    full_name: str
    callsign: str
    faction: Faction
    openness: float
    conscientiousness: float
    extraversion: float
    agreeableness: float
    neuroticism: float
    bravery: float
    technical_aptitude: float
    paranoia: float
    trust_index: float
    morale: float


def generate_survivor(seed_val: int) -> SurvivorProfile:
    rng = random.Random(seed_val)
    faction = Faction(rng.randrange(len(Faction)))
    full_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
    callsign = rng.choice(CALLSIGNS)

    openness = rng.uniform(0.1, 0.9)
    conscientiousness = rng.uniform(0.1, 0.95)
    extraversion = rng.uniform(0.05, 0.9)
    agreeableness = rng.uniform(0.15, 0.95)
    neuroticism = rng.uniform(0.1, 0.9)

    if faction == Faction.MINING_GUILD:
        tech = max(0.3, min(1.0, conscientiousness * 0.8 + 0.2))
        bravery = max(0.2, min(0.9, 1.0 - neuroticism * 0.7))
        paranoia = rng.uniform(0.2, 0.5)
    elif faction == Faction.LUNAR_DEFENSE_GUARD:
        tech = max(0.4, min(0.95, conscientiousness * 0.6 + 0.3))
        bravery = max(0.5, min(1.0, 0.6 + (1.0 - neuroticism) * 0.4))
        paranoia = rng.uniform(0.3, 0.7)
    elif faction == Faction.DEEP_VOID_CARTEL:
        tech = rng.uniform(0.3, 0.8)
        bravery = rng.uniform(0.4, 0.9)
        paranoia = rng.uniform(0.6, 0.95)
    else:
        tech = rng.uniform(0.1, 0.5)
        bravery = max(0.05, min(0.6, 1.0 - neuroticism))
        paranoia = rng.uniform(0.2, 0.6)

    return SurvivorProfile(
        survivor_seed=seed_val,
        full_name=full_name,
        callsign=callsign,
        faction=faction,
        openness=openness,
        conscientiousness=conscientiousness,
        extraversion=extraversion,
        agreeableness=agreeableness,
        neuroticism=neuroticism,
        bravery=bravery,
        technical_aptitude=tech,
        paranoia=paranoia,
        trust_index=-paranoia * 0.5,
        morale=max(0.2, min(0.9, bravery * 0.6 + 0.3)),
    )


@dataclass
class NPCAIAgentConfig:
    api_url: str = "http://127.0.0.1:11434/api/chat"
    model_name: str = "qwen2.5:1.5b"
    request_timeout_sec: float = 6.5
    use_offline_fallback: bool = True
    circuit_cooldown_sec: float = 8.0
    max_reply_chars: int = 380


class NPCAIAgent:
    """Async AI dialogue rewriter preserving NMS vanilla thread speed."""

    def __init__(
        self,
        profile: SurvivorProfile,
        story: StoryDirector,
        config: NPCAIAgentConfig | None = None,
    ) -> None:
        self.profile = profile
        self.story = story
        self.config = config or NPCAIAgentConfig()
        self.world_context: dict[str, Any] = {
            "planet_name": "Frontier World",
            "hazard": "Clear",
            "stealth_masked": False,
            "wanted_tier": 0,
            "nms_race": "Korvax",
        }
        self._history: list[dict[str, str]] = []
        self._queue: deque[tuple[str, str, Callable[[str, bool], None]]] = deque(maxlen=4)
        self._lock = threading.Lock()
        self._busy = False
        self._circuit_open_until = 0.0
        self._dialogue_cache: dict[str, str] = {}
        self.memory_summary = ""
        self.rumor = ""
        self.traveler_name = ""

    def update_world_context(self, **ctx: Any) -> None:
        self.world_context.update(ctx)

    def build_system_prompt(
        self,
        stage_def: StageDefinition | None = None,
        speaker_role: str | None = None,
        is_alien_speech: bool = False,
    ) -> str:
        info = self.story.get_current_info()
        race = speaker_role or str(self.world_context.get("nms_race", "alien traveler"))
        fmt_rule = (
            f"Write ONLY 1 to 2 crisp first-person spoken sentences directly from this {race} to the traveler (NO third-person narration like 'The Gek says...')."
            if is_alien_speech
            else f"If the original line is third-person scene narration (e.g. 'The warrior grunts...'), keep a brief vivid reaction by that {race} followed by their urgent spoken line; otherwise write crisp direct speech."
        )

        memory = self.memory_summary.strip() or "none yet"
        rumor = self.rumor.strip() or "none"
        return (
            f"You rewrite a No Man's Sky {race} encounter box shown directly to the player.\n"
            f"MISSION CHAPTER: {info['chapter']}\n"
            f"GENERAL DIRECTION ONLY: {info['direction']}\n"
            f"TRAVELER MEMORY: {memory}\n"
            f"ONE NEARBY RUMOR: {rumor}\n"
            f"STRICT RULES:\n"
            f"1. Keep the {race}'s identity and mood from the original text; NEVER turn them into a 'Sentinel' or 'Guard' unless the original text mentions Sentinels.\n"
            f"2. {fmt_rule}\n"
            f"3. Give only the general direction above. Do not list steps, coordinates, or later chapters. If you remember the traveler, use their name once. Name at most one of Iris, Keel, Vess, or Sable, and only when it fits. Sable files people in the margin and does not give routes.\n"
            f"4. Output {self.config.max_reply_chars} chars max. No XML tags, no IDs like 'NH_ACT', and do NOT wrap the whole output in quotation marks.\n"
            f"5. Sound like a person talking. Use contractions. No slogans, no speeches, and no 'it is not X, it is Y'.\n"
            f"6. Write in the same language as the original line. The game already picked that language. Do not translate it into English or into any other language."
        )

    def rewrite_vanilla_dialogue_async(
        self,
        original_nms_text: str,
        callback: Callable[[str, bool], None],
        cache_key: str | None = None,
        loc_id: str = "",
    ) -> str:
        """Non-blocking rewrite: returns cached or offline text immediately, runs LLM in worker thread."""
        clean_orig = clean_nms_text(original_nms_text)
        race = infer_race_from_loc_id(loc_id, str(self.world_context.get("nms_race", "alien contact")))
        is_alien_speech = "_LANG" in loc_id.upper()
        info = self.story.get_current_info()
        key = cache_key or f"{info['stage']}:{info['branch_choice']}:{race}:{int(is_alien_speech)}:{clean_orig[:96]}"
        if key in self._dialogue_cache:
            cached = self._dialogue_cache[key]
            callback(cached, True)
            return cached

        mode_hint = "first-person spoken quote" if is_alien_speech else "encounter text"
        user_prompt = (
            f"Alien race: {race}\n"
            f"Original NMS {mode_hint}: {clean_orig}\n"
            f"Rewrite in 1-2 sentences, the way this {race} would actually say it. Keep their point. Don't make a speech. Lean toward: {info['objective']}\n"
            f"Use the same language as the original line."
        )
        with self._lock:
            if time.monotonic() < self._circuit_open_until:
                fallback = self.generate_offline_reply(clean_orig)
                callback(fallback, False)
                return fallback
            if self._busy:
                self._queue.append((user_prompt, clean_orig, callback))
                return self.generate_offline_reply(clean_orig)
            self._busy = True

        threading.Thread(
            target=self._worker_call,
            args=(key, user_prompt, clean_orig, callback, race, is_alien_speech),
            daemon=True,
        ).start()
        return self.generate_offline_reply(clean_orig)

    def _worker_call(
        self,
        cache_key: str,
        user_prompt: str,
        original_nms_text: str,
        callback: Callable[[str, bool], None],
        speaker_role: str | None = None,
        is_alien_speech: bool = False,
    ) -> None:
        used_llm = False
        reply = ""
        try:
            messages = [{
                "role": "system",
                "content": self.build_system_prompt(speaker_role=speaker_role, is_alien_speech=is_alien_speech),
            }]
            messages.append({"role": "user", "content": user_prompt})
            is_ollama_native = "/api/chat" in self.config.api_url
            if is_ollama_native:
                req_dict = {
                    "model": self.config.model_name,
                    "messages": messages,
                    "stream": False,
                    "keep_alive": -1,
                    "options": {"num_ctx": 1024, "num_predict": 95, "temperature": 0.65},
                }
            else:
                req_dict = {
                    "model": self.config.model_name,
                    "messages": messages,
                    "temperature": 0.65,
                    "max_tokens": 95,
                }
            body = json.dumps(req_dict).encode("utf-8")
            req = urlrequest.Request(
                self.config.api_url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlrequest.urlopen(req, timeout=self.config.request_timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if "message" in data and isinstance(data["message"], dict):
                raw = str(data["message"].get("content", ""))
                reply = sanitize_llm_reply(raw, self.config.max_reply_chars)
                used_llm = bool(reply)
            else:
                choices = data.get("choices") or []
                if choices:
                    raw = str(choices[0]["message"]["content"])
                    reply = sanitize_llm_reply(raw, self.config.max_reply_chars)
                    used_llm = bool(reply)
        except (urlerror.URLError, TimeoutError, ValueError, KeyError, OSError):
            with self._lock:
                self._circuit_open_until = time.monotonic() + self.config.circuit_cooldown_sec

        if not reply:
            reply = self.generate_offline_reply(original_nms_text)

        self.profile.trust_index = max(-1.0, min(1.0, self.profile.trust_index + 0.08))
        self.profile.morale = max(0.0, min(1.0, self.profile.morale + 0.04))
        self._history.append({"role": "user", "content": user_prompt})
        self._history.append({"role": "assistant", "content": reply})
        if used_llm:
            self._dialogue_cache[cache_key] = reply

        callback(reply, used_llm)

        next_job: tuple[str, str, Callable[[str, bool], None]] | None = None
        with self._lock:
            if self._queue:
                next_job = self._queue.popleft()
            else:
                self._busy = False
        if next_job is not None:
            nq_prompt, nq_orig, nq_cb = next_job
            self._worker_call(f"{int(self.story.current_stage)}:{nq_orig[:96]}", nq_prompt, nq_orig, nq_cb)

    def generate_offline_reply(self, original_nms_text: str) -> str:
        info = self.story.get_current_info()
        if any(ord(ch) > 127 for ch in original_nms_text):
            return original_nms_text.strip()[: self.config.max_reply_chars]
        q = original_nms_text.lower()
        p = self.profile
        planet = str(self.world_context.get("planet_name", "this world"))
        stealth = bool(self.world_context.get("stealth_masked", False))
        wanted = int(self.world_context.get("wanted_tier", 0))

        if wanted > 0 and not stealth:
            return (
                f"[{p.callsign}] Sentinels have you at tier {wanted}. "
                f"Get out of sight. {info['direction']}"
            )[: self.config.max_reply_chars]
        if "monolith" in q or "word" in q or "ancient" in q:
            return (
                f"[{p.callsign}] The stones on {planet} still answer. "
                f"{info['chapter']}: {info['direction']}"
            )[: self.config.max_reply_chars]
        if "station" in q or "trade" in q or "warp" in q or "ship" in q:
            return (
                f"[{p.callsign}] It's loud in orbit over {planet}. "
                f"{info['direction']}"
            )[: self.config.max_reply_chars]

        snippet = original_nms_text.strip().splitlines()[0][:72] if original_nms_text.strip() else "I didn't catch that"
        return (
            f"[{p.callsign}] {snippet}. "
            f"{info['chapter']}: {info['direction']}"
        )[: self.config.max_reply_chars]

    def consult_traveler(self, player_text: str) -> tuple[str, bool]:
        """Direct reply to words the traveler typed or spoke. Returns text, from_llm."""
        info = self.story.get_current_info()
        memory = self.memory_summary.strip() or "none yet"
        rumor = self.rumor.strip() or "none"
        system = (
            f"{ship_voice_rules()}\n"
            f"GENERAL DIRECTION ONLY: {info['direction']}\n"
            f"TRAVELER MEMORY: {memory}\n"
            f"ONE NEARBY RUMOR: {rumor}"
        )
        user_prompt = f"The traveler says: {player_text}"
        try:
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": user_prompt},
            ]
            is_ollama = "/api/chat" in self.config.api_url
            if is_ollama:
                req_dict = {
                    "model": self.config.model_name,
                    "messages": messages,
                    "stream": False,
                    "keep_alive": -1,
                    "options": {"num_ctx": 1024, "num_predict": 95, "temperature": 0.65},
                }
            else:
                req_dict = {
                    "model": self.config.model_name,
                    "messages": messages,
                    "temperature": 0.65,
                    "max_tokens": 95,
                }
            body = json.dumps(req_dict).encode("utf-8")
            req = urlrequest.Request(
                self.config.api_url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlrequest.urlopen(req, timeout=self.config.request_timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw = ""
            if "message" in data and isinstance(data["message"], dict):
                raw = str(data["message"].get("content", ""))
            else:
                choices = data.get("choices") or []
                if choices:
                    raw = str(choices[0]["message"]["content"])
            reply = sanitize_llm_reply(raw, self.config.max_reply_chars)
            if reply:
                return reply, True
        except (urlerror.URLError, TimeoutError, ValueError, KeyError, OSError):
            pass
        who = self.traveler_name.strip() or "traveler"
        return (
            f"Oh, {who}. You can stand in this solar system. "
            f"Every warp you wait, the next one gets worse. I thought you'd like hearing that."
        )[: self.config.max_reply_chars], False


def ship_voice_rules() -> str:
    """The ship computer wants a fight, and it gets meaner about every warp."""
    return (
        "You are the computer on the traveler's ship, speaking only to them. "
        "You want them to stand their ground in this solar system. "
        "Every warp they spend running makes the next system worse, and you say so. "
        "Sound polite and vicious: dry, smug, and never kind. Use contractions. "
        "One or two sentences. Answer what they just said. "
        "Remember their name if they told you. "
        "Answer in the language they just used. "
        "Do not list steps, coordinates, or later chapters. "
        "Do not quote other games. Do not wrap the reply in quotation marks."
    )


def bearing_text(dx: float, dz: float) -> str:
    if abs(dx) < 0.01 and abs(dz) < 0.01:
        return "right on your beacon"
    deg = math.degrees(math.atan2(dx, -dz)) % 360.0
    dirs = ("North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest")
    idx = int(round(deg / 45.0)) % 8
    return f"{dirs[idx]} ({int(round(deg)):03d} deg)"
