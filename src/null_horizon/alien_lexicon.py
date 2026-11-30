"""Extracted Faction Lexicon & Incremental Word Translator."""

from __future__ import annotations

from enum import IntEnum
import random


class AlienFaction(IntEnum):
    KORVEX_LATTICE = 0
    GEK_SYNDICATE = 1
    VYKRIEG_VANGUARD = 2
    FRONTIER_HOLDOUTS = 3


VOCABULARY: tuple[str, ...] = (
    "traveler",
    "starship",
    "planet",
    "warning",
    "sentinel",
    "warp",
    "trade",
    "friend",
    "mineral",
    "artifact",
    "station",
    "storm",
    "weapon",
    "help",
    "coordinates",
    "ancient",
    "signal",
    "void",
    "power",
    "units",
)

FACTION_PREFIXES: dict[AlienFaction, tuple[str, ...]] = {
    AlienFaction.KORVEX_LATTICE: ("ech", "kor", "syn", "vex", "dat", "cal"),
    AlienFaction.GEK_SYNDICATE: ("gek", "mrr", "plu", "tra", "kch", "zip"),
    AlienFaction.VYKRIEG_VANGUARD: ("grah", "kri", "vor", "drak", "thul", "gar"),
    AlienFaction.FRONTIER_HOLDOUTS: ("sol", "fre", "hav", "nom", "rid", "val"),
}


class AlienLexicon:
    def __init__(self) -> None:
        self._dictionaries: dict[AlienFaction, dict[str, str]] = {}
        self.learned_keys: set[str] = set()
        self._build_dictionaries()

    def _build_dictionaries(self) -> None:
        for faction, prefs in FACTION_PREFIXES.items():
            rng = random.Random(4099 + int(faction) * 733)
            mapping: dict[str, str] = {}
            for word in VOCABULARY:
                p1 = prefs[rng.randrange(len(prefs))]
                p2 = prefs[(rng.randrange(len(prefs)) + 2) % len(prefs)]
                mapping[word] = f"{p1}-{p2}"
            self._dictionaries[faction] = mapping

    def get_learned_count(self, faction: int = -1) -> int:
        if faction < 0:
            return len(self.learned_keys)
        prefix = f"{faction}:"
        return sum(1 for k in self.learned_keys if k.startswith(prefix))

    def learn_word(self, faction: AlienFaction, english_word: str) -> dict[str, object]:
        word = english_word.lower()
        dic = self._dictionaries.get(faction)
        if not dic or word not in dic:
            return {}
        key = f"{int(faction)}:{word}"
        self.learned_keys.add(key)
        return {
            "faction": int(faction),
            "english": word,
            "alien": dic[word],
            "total_learned": len(self.learned_keys),
        }

    def learn_random_unlearned_word(self, faction: AlienFaction, seed_val: int = 1) -> dict[str, object]:
        unlearned = [w for w in VOCABULARY if f"{int(faction)}:{w}" not in self.learned_keys]
        if not unlearned:
            return self.learn_word(faction, VOCABULARY[abs(seed_val) % len(VOCABULARY)])
        return self.learn_word(faction, unlearned[abs(seed_val) % len(unlearned)])

    def translate_text(self, faction: AlienFaction, english_text: str) -> dict[str, object]:
        dic = self._dictionaries.get(faction)
        if not dic:
            return {"text": english_text, "known_words": 0, "unknown_words": 0}
        out_tokens: list[str] = []
        known_count = 0
        unknown_count = 0

        for tok in english_text.split():
            clean = tok.lower().strip('",.!?:;')
            punct = tok[-1] if tok and tok[-1] in ",.!?:;" else ""
            if clean in dic:
                key = f"{int(faction)}:{clean}"
                if key in self.learned_keys:
                    known_count += 1
                    out_tokens.append(f"[{clean}]{punct}")
                else:
                    unknown_count += 1
                    out_tokens.append(f"{dic[clean]}{punct}")
            else:
                out_tokens.append(tok)

        return {
            "text": " ".join(out_tokens),
            "known_words": known_count,
            "unknown_words": unknown_count,
        }
