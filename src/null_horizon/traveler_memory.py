"""Persistent memory for the traveler talking to the local Null Horizon contact."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
import time
from pathlib import Path


_NAME_RE = re.compile(
    r"\b(?:my name is|call me)\s+([A-Za-z][A-Za-z'-]{0,23})\b",
    re.IGNORECASE,
)
_SWITCH_RE = re.compile(
    r"\b(?:switch|the other (?:one|path|choice)|change my (?:choice|mind)|other protocol)\b",
    re.IGNORECASE,
)
_FIGHT_RE = re.compile(r"\b(?:fight|fighting)\b|stand and fight|stay and fight", re.IGNORECASE)
_FLEE_RE = re.compile(
    r"\b(?:flee|fleeing|escape|run|running)\b|keep running|ghost run",
    re.IGNORECASE,
)


def detect_branch_request(text: str, current: str = "undecided") -> str | None:
    """Return escape or fight when the traveler asks to change protocol."""
    fight = _FIGHT_RE.search(text) is not None
    flee = _FLEE_RE.search(text) is not None
    if fight and not flee:
        return "fight"
    if flee and not fight:
        return "escape"
    if _SWITCH_RE.search(text) is not None:
        if current == "fight":
            return "escape"
        if current == "escape":
            return "fight"
    return None


@dataclass
class TravelerMemory:
    path: Path | None = None
    name: str = ""
    seed: int = 0
    branch: str = "undecided"
    branch_source: str = "game"
    game_branch: str = "undecided"
    turns: list[dict[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def set_player_branch(self, branch: str) -> None:
        if branch not in ("escape", "fight", "undecided"):
            return
        self.branch = branch
        self.branch_source = "player"
        self.save()

    def note_game_branch(self, branch: str) -> None:
        """Adopt the game's branch unless the traveler has a newer unspoken choice."""
        if branch not in ("escape", "fight", "undecided"):
            return
        previous = self.game_branch
        self.game_branch = branch
        if self.branch_source != "player":
            self.branch = branch
            self.branch_source = "game"
        elif branch == self.branch:
            self.branch_source = "game"
        elif previous not in ("", "undecided") and branch != previous:
            self.branch = branch
            self.branch_source = "game"
        self.save()

    def remember_player_line(self, text: str) -> str | None:
        clean = " ".join(text.split())
        if not clean:
            return None
        found = _NAME_RE.search(clean)
        if found:
            self.name = " ".join(found.group(1).split())[:24]
            if self.name not in self.notes:
                self.notes.append(f"name:{self.name}")
        requested = detect_branch_request(clean, self.branch)
        if requested is not None:
            self.set_player_branch(requested)
        self.turns.append({"role": "player", "text": clean[:280], "ts": time.strftime("%H:%M:%S")})
        self.turns = self.turns[-16:]
        self.notes = self.notes[-8:]
        self.save()
        return requested

    def remember_agent_line(self, text: str) -> None:
        clean = " ".join(text.split())
        if not clean:
            return
        self.turns.append({"role": "agent", "text": clean[:280], "ts": time.strftime("%H:%M:%S")})
        self.turns = self.turns[-16:]
        self.save()

    def summary(self, limit: int = 420) -> str:
        who = f"The traveler's name is {self.name}. " if self.name else ""
        recent = [t for t in self.turns if t.get("role") == "player"][-4:]
        said = " ".join(f"They said: {t['text']}" for t in recent)
        text = (who + said).strip()
        return text[:limit]

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "name": self.name,
            "seed": self.seed,
            "branch": self.branch,
            "branch_source": self.branch_source,
            "game_branch": self.game_branch,
            "turns": self.turns[-16:],
            "notes": self.notes[-8:],
        }
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    @classmethod
    def load(cls, path: Path | None) -> "TravelerMemory":
        mem = cls(path=path)
        if path is None or not path.exists():
            if mem.seed == 0:
                mem.seed = int(time.time()) % 100000
            return mem
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return mem
        mem.name = str(data.get("name", ""))[:24]
        mem.seed = int(data.get("seed") or mem.seed or 1)
        mem.branch = str(data.get("branch", "undecided"))
        mem.branch_source = str(data.get("branch_source", "game"))
        mem.game_branch = str(data.get("game_branch", "undecided"))
        turns = data.get("turns") or []
        if isinstance(turns, list):
            mem.turns = [t for t in turns if isinstance(t, dict)][-16:]
        notes = data.get("notes") or []
        if isinstance(notes, list):
            mem.notes = [str(n) for n in notes][-8:]
        return mem
