"""Extracted 5-Act Null Horizon // Subjugator Singularity Campaign Director."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Callable


class Stage(IntEnum):
    ACT1_REPAIR_SURVEY = 0
    ACT2_SURVIVOR_STEALTH = 1
    ACT3_MONOLITH_HAVEN = 2
    ACT4_ORBITAL_RELAY = 3
    ACT5_SANCTUARY_GATE = 4
    FREE_SANDBOX_EPOCH = 5


@dataclass(frozen=True)
class StageDefinition:
    stage: Stage
    nms_mission_id: str
    chapter: str
    title: str
    objective: str
    lore_title: str
    lore_body: str
    npc_steering_goal: str


STAGE_DEFS: tuple[StageDefinition, ...] = (
    StageDefinition(
        stage=Stage.ACT1_REPAIR_SURVEY,
        nms_mission_id="NH_ACT1_AWAKEN",
        chapter="ACT I // NULL HORIZON AWAKENING",
        title="Survey Ecosystem & Synthesize Plating",
        objective="Scan 2 local specimens with Analysis Visor, mine Ferrite/Carbon, and craft 1x Metal Plating.",
        lore_title="Unnetworked Analog Chassis",
        lore_body="Unlike automated fleets subverted by the Subjugator lattice, your analog skiff runs on mechanical fly-by-wire linkages.",
        npc_steering_goal="Urge the traveler to scan nearby flora/minerals, mine Ferrite Dust, and craft Metal Plating before Subjugator sweeps arrive.",
    ),
    StageDefinition(
        stage=Stage.ACT2_SURVIVOR_STEALTH,
        nms_mission_id="NH_ACT2_STATIC",
        chapter="ACT II // GHOST UNDER THE CRUST",
        title="Contact Pathfinder & Evade Orbital Sweep",
        objective="Speak with a frontier contact and shelter underground inside a cave or terrain shelter during the Subjugator sweep.",
        lore_title="The Subjugator Sweep",
        lore_body="Orbital Subjugator arrays hunt thermal signatures; subterranean caverns and camouflaged bases mask transponder reflections.",
        npc_steering_goal="Warn the traveler that Sentinel/Subjugator orbital radar is sweeping the surface and tell them to take cover inside a cavern.",
    ),
    StageDefinition(
        stage=Stage.ACT3_MONOLITH_HAVEN,
        nms_mission_id="NH_ACT3_LEXICON",
        chapter="ACT III // ARCHITECTS OF THE VOID",
        title="Decipher Knowledge Monolith & Deploy Haven",
        objective="Interact with an Ancient Monolith/Knowledge Stone to learn alien glyphs and establish a Base Computer + Solar Power.",
        lore_title="Survivor Haven Network",
        lore_body="Isolated planetary sanctuaries shield rescued engineers, enabling solar-powered telemetry relays hidden beneath planetary storms.",
        npc_steering_goal="Direct the traveler to an Ancient Monolith to decode Subjugator frequencies and deploy a powered Base Computer shelter.",
    ),
    StageDefinition(
        stage=Stage.ACT4_ORBITAL_RELAY,
        nms_mission_id="NH_ACT4_RELAY",
        chapter="ACT IV // BREAKING ATMOSPHERE",
        title="Launch to Orbit & Dock at Space Station",
        objective="Launch your starship into orbit, dock at the system Space Station, and access the Galactic Trade Terminal.",
        lore_title="Galactic Mercantile Drift",
        lore_body="Independent Space Relays maintain barter economies across shattered frontier sectors despite Subjugator blockades.",
        npc_steering_goal="Tell the traveler to break atmosphere now, dock at the orbital Space Station, and check the trade relay for jump supplies.",
    ),
    StageDefinition(
        stage=Stage.ACT5_SANCTUARY_GATE,
        nms_mission_id="NH_ACT5_EVAC",
        chapter="ACT V // SANCTUARY EVACUATION",
        title="Hyperdrive Warp & Open Sanctuary Gate",
        objective="Craft/load a Warp Cell, warp to a neighboring star system, and confront Sentinel interceptors or reach the Anomaly/Gate.",
        lore_title="Beyond the Null Horizon",
        lore_body="Escorted civilian pods clearing the frontier Jump-Gate seed new unnetworked colonies beyond Subjugator reach.",
        npc_steering_goal="Direct the traveler to fuel their Hyperdrive, warp into the next star system, and clear the Sanctuary Gate corridor.",
    ),
    StageDefinition(
        stage=Stage.FREE_SANDBOX_EPOCH,
        nms_mission_id="NH_SANDBOX_EPOCH",
        chapter="ENDLESS FRONTIER // PATHFINDER EPOCH",
        title="Explore Uncharted Systems & Expand Syndicate",
        objective="All primary protocols complete. Freely warp galaxies, excavate worlds, build bases, trade, and battle Subjugator fleets.",
        lore_title="Pathfinder Ascendant",
        lore_body="The cosmos remains yours to chart across infinite worlds.",
        npc_steering_goal="Treat the traveler as an experienced Pathfinder and weave lore/rumors from the frontier into your reply.",
    ),
)


def default_progress() -> dict[str, Any]:
    return {
        "scans": 0,
        "mined": 0,
        "crafted_plating": 0,
        "talked_npc": False,
        "evaded_sweep": False,
        "learned_words": 0,
        "built_haven": False,
        "reached_orbit": False,
        "docked_station_or_traded": False,
        "warped_star": False,
        "activated_gate_or_sentinel": False,
    }


@dataclass
class StoryDirector:
    current_stage: Stage = Stage.ACT1_REPAIR_SURVEY
    branch_choice: str = "undecided"
    progress: dict[str, Any] = field(default_factory=default_progress)
    lore_entries: list[dict[str, str]] = field(default_factory=list)
    on_chapter_completed: Callable[[int, int, int], None] | None = None

    def __post_init__(self) -> None:
        if not self.lore_entries:
            self._unlock_stage_lore(0)

    def reset_campaign(self) -> None:
        self.current_stage = Stage.ACT1_REPAIR_SURVEY
        self.branch_choice = "undecided"
        self.progress = default_progress()
        self.lore_entries.clear()
        self._unlock_stage_lore(0)

    def current_definition(self) -> StageDefinition:
        idx = max(0, min(int(self.current_stage), len(STAGE_DEFS) - 1))
        return STAGE_DEFS[idx]

    def general_direction(self) -> str:
        """One bearing for the contact. The mission log keeps the exact steps."""
        if self.branch_choice == "escape":
            return (
                "You're running. Hunters still show up, with a long null interval between them. "
                "A new system is the way out, and the crew calls it a quiet star. "
                "Lifeless worlds change in patches. The ground breaks up, and strange buildings show up as you travel. "
                "Iris is at a ruin, Keel is at a crashed freighter, and Vess is inside a shelter. "
                "They come only if you ask. Sable is not coming with you. "
                "You can change to fighting whenever you want. "
                "The ship wants you to stand in this solar system. Every warp you wait, the next one gets worse."
            )
        if self.branch_choice == "fight":
            return (
                "Hold this place and leave a base standing. "
                "Then they come back harder, and you have to destroy each wave. "
                "Iris, Keel, and Vess come only if you find them and ask. "
                "You can switch back to running. "
                "If one of them is on a call, their animal stays up the whole time. "
                "The ship wants you to stand in this solar system. Every warp you wait, the next one gets worse."
            )
        return (
            "Get to your ship and take the call. "
            "You can run or stay and fight, and you can change that later. "
            "Iris, Keel, and Vess come only if you find them and ask. "
            "The ship wants you to stand in this solar system. Every warp you wait, the next one gets worse."
        )

    def get_current_info(self) -> dict[str, Any]:
        defn = self.current_definition()
        chapter = defn.chapter
        title = defn.title
        mission_id = defn.nms_mission_id
        if self.branch_choice == "escape":
            chapter = "BRANCH A // GHOST RUN (ESCAPE)"
            title = "Keep Running"
            mission_id = "NH_GO_ESCAPE"
        elif self.branch_choice == "fight":
            chapter = "BRANCH B // STAND & FIGHT"
            title = "Stand and Fight"
            mission_id = "NH_GO_FIGHT"
        elif self.current_stage == Stage.ACT1_REPAIR_SURVEY:
            title = "Answer the Ultimatum"
        direction = self.general_direction()
        return {
            "stage": int(self.current_stage),
            "branch_choice": self.branch_choice,
            "nms_mission_id": mission_id,
            "chapter": chapter,
            "title": title,
            "objective": direction,
            "direction": direction,
            "npc_steering_goal": direction,
            "progress": dict(self.progress),
        }

    def record_event(self, event_name: str, amount: int = 1) -> None:
        if event_name == "chose_escape":
            self.branch_choice = "escape"
        elif event_name == "chose_fight":
            self.branch_choice = "fight"
        elif event_name == "reset_branch":
            self.branch_choice = "undecided"
        elif event_name == "scan_discovery":
            self.progress["scans"] += amount
        elif event_name == "resource_mined":
            self.progress["mined"] += amount
        elif event_name == "crafted_metal_plating":
            self.progress["crafted_plating"] += amount
        elif event_name == "talked_npc":
            self.progress["talked_npc"] = True
        elif event_name == "evaded_sweep":
            self.progress["evaded_sweep"] = True
        elif event_name == "word_learned":
            self.progress["learned_words"] += amount
        elif event_name == "built_haven":
            self.progress["built_haven"] = True
        elif event_name == "reached_orbit":
            self.progress["reached_orbit"] = True
        elif event_name in ("docked_station", "trade_completed"):
            self.progress["docked_station_or_traded"] = True
        elif event_name == "warped_star":
            self.progress["warped_star"] = True
        elif event_name in ("activated_gate", "sentinel_destroyed"):
            self.progress["activated_gate_or_sentinel"] = True
        self._evaluate_progression()

    def _evaluate_progression(self) -> None:
        advanced = True
        while advanced:
            advanced = False
            if self.current_stage == Stage.ACT1_REPAIR_SURVEY:
                if self.progress["scans"] >= 2 and (
                    self.progress["crafted_plating"] >= 1 or self.progress["mined"] >= 15
                ):
                    self._advance_to(Stage.ACT2_SURVIVOR_STEALTH, 5000, 75)
                    advanced = True
            elif self.current_stage == Stage.ACT2_SURVIVOR_STEALTH:
                if self.progress["talked_npc"] and self.progress["evaded_sweep"]:
                    self._advance_to(Stage.ACT3_MONOLITH_HAVEN, 7500, 110)
                    advanced = True
            elif self.current_stage == Stage.ACT3_MONOLITH_HAVEN:
                if self.progress["learned_words"] >= 1 and self.progress["built_haven"]:
                    self._advance_to(Stage.ACT4_ORBITAL_RELAY, 10000, 150)
                    advanced = True
            elif self.current_stage == Stage.ACT4_ORBITAL_RELAY:
                if self.progress["reached_orbit"] and self.progress["docked_station_or_traded"]:
                    self._advance_to(Stage.ACT5_SANCTUARY_GATE, 15000, 220)
                    advanced = True
            elif self.current_stage == Stage.ACT5_SANCTUARY_GATE:
                if self.progress["warped_star"] and self.progress["activated_gate_or_sentinel"]:
                    self._advance_to(Stage.FREE_SANDBOX_EPOCH, 35000, 500)
                    advanced = True

    def _advance_to(self, next_stage: Stage, reward_units: int, reward_nanites: int) -> None:
        prev_idx = int(self.current_stage)
        self.current_stage = next_stage
        self._unlock_stage_lore(int(next_stage))
        if self.on_chapter_completed is not None:
            self.on_chapter_completed(prev_idx, reward_units, reward_nanites)

    def _unlock_stage_lore(self, idx: int) -> None:
        if 0 <= idx < len(STAGE_DEFS):
            d = STAGE_DEFS[idx]
            self.lore_entries.append(
                {
                    "chapter": d.chapter,
                    "title": d.lore_title,
                    "body": d.lore_body,
                }
            )
