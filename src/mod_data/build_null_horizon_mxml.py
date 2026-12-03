"""Builds Null Horizon MXML mod data files (LOCTABLE.MXML & MODMISSIONTABLE.MXML).

Targets No Man's Sky Worlds-era (build 26924890 / MBINCompiler 7.15+) loose mod layout:
  GAMEDATA/MODS/NullHorizon/
    LOCTABLE.MXML
    METADATA/SIMULATION/MISSIONS/TABLES/MODMISSIONTABLE.MBIN (compiled via MBINCompiler)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from null_horizon.kobolds import LOC_ENTRIES as KOBOLD_LOC_ENTRIES  # noqa: E402
from null_horizon.crew_presence import (  # noqa: E402
    ENCOUNTER_CREW,
    ENCOUNTER_IRIS,
    ENCOUNTER_KEEL,
    ENCOUNTER_TOWN,
    ENCOUNTER_VESS,
    write_scenes,
)
from null_horizon.dragons import (  # noqa: E402
    BODY as DRAGON_BODY,
    HUNT_MISSION,
    JOIN_REWARD,
    LOC_ENTRIES as DRAGON_LOC_ENTRIES,
    WYRM_ENCOUNTER,
    WYRM_HEART,
    WYRM_MISSION,
)
from null_horizon.lang import GAME_LANGUAGES, localised  # noqa: E402


LOC_ENTRIES: list[tuple[str, str]] = [
    # Initial Single Mission: The Ultimatum (only Null Horizon mission active on start)
    ("NH_ACT1_TITLE_1", "Null Horizon: Run or fight"),
    ("NH_ACT1_SUB_1", "They already know this system"),
    (
        "NH_ACT1_DESC_1",
        "Get to your ship and take the call. You can run, or you can stay and fight, and you can switch later. You start alone. Iris is at a ruin, Keel is at a wreck, and Vess is in a shelter. They only come if you ask.",
    ),
    ("NH_ACT1_OBJ", "Answer the call"),
    ("NH_ACT1_MSG_COMMS", "Get in your ship and take the call. You're on your own for now."),
    ("NH_ACT1_OSD_COMMS", "Incoming call"),
    # Branch Choice Dialog (GcAlienPuzzleTable inside NH_ACT1_AWAKEN)
    ("NH_ULT_TITLE", "Run or fight"),
    (
        "NH_ULT_TEXT",
        "They've got this system. You can run, or you can fight. You can change your mind later. Iris, Keel, and Vess aren't with you until you find them and ask.",
    ),
    ("NH_ULT_OPT_ESCAPE", "I'm running"),
    ("NH_ULT_OPT_FIGHT", "I'm staying to fight"),
    (
        "NH_ULT_RES_ESCAPE",
        "Alright. You're running. They'll still send someone, just slower. Find Iris, Keel, and Vess yourself.",
    ),
    (
        "NH_ULT_RES_FIGHT",
        "Alright. You're fighting. Shoot the first hunters. Iris, Keel, and Vess still have to be found.",
    ),
    # Branch A: Ghost Run (Escape & Keep Running)
    ("NH_ESC_TITLE_1", "Null Horizon: Ghost Run"),
    ("NH_ESC_SUB_1", "Keep moving"),
    (
        "NH_ESC_DESC_1",
        "You're running. A hunter still shows up now and then, with a long quiet between them. Iris is at a ruin, Keel is at a crashed freighter, and Vess is inside a shelter. Ask them. When they're with you, leave for a new system. The crew calls that one a quiet star.",
    ),
    ("NH_ESC_OBJ", "Run, then leave with whoever came"),
    ("NH_ESC_MSG_WARP", "Open the galaxy map and warp to another system"),
    ("NH_ESC_MSG_SHELTER", "Find a shelter and get inside"),
    ("NH_ESC_MSG_STATION", "Dock at the space station"),
    # Branch B: Stand & Fight (Stay & Fight)
    ("NH_FGT_TITLE_1", "Null Horizon: Stand and fight"),
    ("NH_FGT_SUB_1", "Hold this place"),
    (
        "NH_FGT_DESC_1",
        "You're fighting. Kill the hunters, go to a monolith, and put down a base. After that they come back harder, and you have to wipe each wave. Iris, Keel, and Vess still aren't with you until you ask them.",
    ),
    ("NH_FGT_OBJ", "Clear the hunters and hold the sector"),
    ("NH_FGT_MSG_COMBAT", "Destroy the hunters"),
    ("NH_FGT_MSG_MONO", "Find a monolith and use it"),
    ("NH_FGT_MSG_BASE", "Place a base computer, or any base part"),
    ("NH_SWARM_TITLE_1", "Null Horizon: They're coming back"),
    ("NH_SWARM_SUB_1", "Four waves"),
    (
        "NH_SWARM_DESC_1",
        "You put a base down, so they answer. Four waves: flankers, gunships, a harvester, then the swarm. Kill the wave you're on before the next one shows.",
    ),
    ("NH_SWARM_OBJ", "Destroy this wave"),
    ("NH_SUBJ_MSG", "Take the call. They're not done."),
    ("NH_SUBJ_TITLE", "The sweep"),
    ("NH_SUBJ_TEXT", "You built on my sweep. I don't hate you. I've got you on a list. The scouts are gone. I'm coming back, and it gets worse each time."),
    ("NH_SUBJ_OPT", "Then come on"),
    ("NH_SWARM_MSG_T2", "Wave 2. Kill the flankers."),
    ("NH_SWARM_MSG_T3", "Wave 3. Kill the gunships."),
    ("NH_SWARM_MSG_T4", "Wave 4. Kill the harvester."),
    ("NH_SWARM_MSG_T5", "Wave 5. Kill the swarm."),
    ("NH_PURSUE_TITLE_1", "Null Horizon: Slow sweep"),
    ("NH_PURSUE_SUB_1", "They still come"),
    (
        "NH_PURSUE_DESC_1",
        "Running doesn't stop them. Sable calls the gap a borrowed quiet. One hunter, then a null interval, then another. Three of them. Slower than a fight.",
    ),
    ("NH_PURSUE_OBJ", "Wait out the gap"),
    ("NH_PURSUE_MSG_1", "Null interval. The first hunter hasn't caught up."),
    ("NH_PURSUE_MSG_2", "Null interval. That was one ship. The next one is late."),
    ("NH_PURSUE_MSG_3", "Null interval. Last hunter before you have to leave."),
    ("NH_EVAC_TITLE_1", "Null Horizon: Quiet star"),
    ("NH_EVAC_SUB_1", "Leave together"),
    (
        "NH_EVAC_DESC_1",
        "This call is only for the people who said yes. If someone never joined, they're still out there. Then you warp, and one hunter is still late.",
    ),
    ("NH_EVAC_OBJ", "Leave with whoever joined"),
    ("NH_EVAC_MSG", "Take the call. Whoever talks stays on it the whole time."),
    ("NH_EVAC_IRIS_TITLE", "Iris"),
    ("NH_EVAC_IRIS_TEXT", "Iris. The caches can burn. I cannot. I joined you, so I'm aboard."),
    ("NH_EVAC_KEEL_OPT", "Keel, you're with me"),
    ("NH_EVAC_KEEL_TITLE", "Keel"),
    ("NH_EVAC_KEEL_TEXT", "Keel. I joined you. I left the dock dark. If they follow, they'll be slow."),
    ("NH_EVAC_VESS_OPT", "Vess, you're with me"),
    ("NH_EVAC_VESS_TITLE", "Vess"),
    ("NH_EVAC_VESS_TEXT", "Vess. I joined you. The shelter's empty. Find us a quiet star."),
    ("NH_EVAC_WARP_OPT", "Warp out"),
    ("NH_EVAC_MSG_WARP", "Warp to a new system with the people who joined"),
    ("NH_EVAC_SABLE_TITLE", "Sable"),
    ("NH_EVAC_SABLE_TEXT", "I only write down the names that joined. If someone's missing, the list is short. You can still go. I won't name the star."),
    ("NH_EVAC_IRIS_OPT", "Iris, you're with me"),
    ("NH_EVAC_MSG_BUOY", "Get to the radio mast. That's the muster point."),
    ("NH_SABLE_TITLE_1", "Null Horizon: Sable"),
    ("NH_SABLE_SUB_1", "She stays here"),
    (
        "NH_SABLE_DESC_1",
        "Sable isn't coming with you. She keeps a list of people the sweep hasn't named. Your people are Iris, Keel, and Vess, and you have to go find them.",
    ),
    ("NH_SABLE_OBJ", "Sable isn't crew"),
    ("NH_SABLE_MSG", "Talk to Sable. She won't hand the others over."),
    ("NH_SABLE_TITLE", "Sable"),
    ("NH_SABLE_TEXT", "I'm Sable. I'm not coming with you. I write down people the sweep hasn't named. Iris, Keel, and Vess aren't mine to give. Go ask them."),
    ("NH_BORROW_MSG", "Sable's on the line."),
    ("NH_BORROW_TITLE", "Sable"),
    ("NH_BORROW_TEXT", "This quiet is borrowed. Use it. A hunter is late. Late isn't gone."),
    ("NH_BORROW_OPT", "I'll use it"),
    ("NH_LAT2_MSG", "They're updating your file."),
    ("NH_LAT2_TITLE", "Filed again"),
    ("NH_LAT2_TEXT", "The flankers are gone. I filed you again. You are no longer a rumor."),
    ("NH_LAT2_OPT", "Fine"),
    ("NH_LAT3_MSG", "Another update."),
    ("NH_LAT3_TITLE", "This is costing them"),
    ("NH_LAT3_TEXT", "The gunships are scrap. You're costing me, and I don't have a column for that."),
    ("NH_LAT3_OPT", "Fine"),
    ("NH_LAT4_MSG", "They lost the page."),
    ("NH_LAT4_TITLE", "Not on the list"),
    ("NH_LAT4_TEXT", "The harvester's quiet. You're not in the index. I don't like that."),
    ("NH_LAT4_OPT", "Good"),
    ("NH_CREW_TITLE_1", "Null Horizon: You start alone"),
    ("NH_CREW_SUB_1", "Go find them"),
    (
        "NH_CREW_DESC_1",
        "You start alone. Iris is at a ruin. Keel is at a crashed freighter. Vess is inside a shelter. Open this and I'll send you to them. They aren't with you until they say yes.",
    ),
    ("NH_CREW_OBJ", "Find the three and ask"),
    ("NH_CREW_MSG", "Open this when you want to go find them."),
    ("NH_CREW_TITLE", "You start alone"),
    ("NH_CREW_TEXT", "I'm not handing you Iris, Keel, or Vess. Iris is at a ruin. Keel is at a crashed freighter. Vess is in a shelter. Go ask each of them. If one already talked and didn't join, I can send you back."),
    ("NH_CREW_OPT", "Send me to them"),
    ("NH_CREW_HOW_TITLE", "Ask them"),
    ("NH_CREW_HOW_TEXT", "If they say yes, they join. You'll see their animal for the whole call. Hatch the egg and summon them from the companion register. That's them, walking with you."),
    ("NH_CREW_HOW_OPT", "I'll go ask"),
    ("NH_LEDGER_TITLE_1", "Null Horizon: Two stops"),
    ("NH_LEDGER_SUB_1", "A stone, then a spire"),
    (
        "NH_LEDGER_DESC_1",
        "Optional. A plaque, then an observatory. This isn't the main job. The main job is still the sweep, and finding the three.",
    ),
    ("NH_LEDGER_OBJ", "Visit the plaque and the observatory"),
    ("NH_LEDGER_MSG_STONE", "Get to the plaque."),
    ("NH_LEDGER_MSG_SPIRE", "Get to the observatory."),
    ("NH_VIGIL_TITLE_1", "Null Horizon: Hold a shelter"),
    ("NH_VIGIL_SUB_1", "Just the building"),
    (
        "NH_VIGIL_DESC_1",
        "Optional. Go inside a shelter and wait. Vess herself only joins if you find her and ask.",
    ),
    ("NH_VIGIL_OBJ", "Wait inside a shelter"),
    ("NH_VIGIL_MSG_DOOR", "Find a shelter and go inside."),
    ("NH_VIGIL_MSG_QUIET", "Stay a minute."),
    ("NH_MONO_TITLE_1", "Null Horizon: A monolith"),
    ("NH_MONO_SUB_1", "You don't have to read it"),
    (
        "NH_MONO_DESC_1",
        "Optional. Visit a monolith. Keel only joins if you find him and ask.",
    ),
    ("NH_MONO_OBJ", "Reach a monolith"),
    ("NH_MONO_MSG", "Get to a monolith. Read it or don't."),
    ("NH_SCOUT_TITLE_1", "Null Horizon: One ship"),
    ("NH_SCOUT_SUB_1", "You can ignore it"),
    (
        "NH_SCOUT_DESC_1",
        "Optional. One of their ships shows up. You don't have to kill it.",
    ),
    ("NH_SCOUT_OBJ", "Outlast the one ship"),
    # Shared Survey Prompt Hints
    ("NH_SURVEY_OSD", "Signal"),
    ("NH_SURVEY_HUD", "Null Horizon sweep"),
    ("NH_SW_TITLE_1", "Null Horizon: Change Protocol"),
    ("NH_SW_SUB_1", "Switch whenever you want"),
    (
        "NH_SW_DESC_1",
        "Open this from the log when you want to switch between running and fighting. Pick Close this, or press back, and the call ends.",
    ),
    ("NH_SW_OBJ", "Switch, or close the call"),
    ("NH_SW_MSG", "The call closes when you pick Close this."),
    ("NH_SW_TITLE", "Change your mind"),
    ("NH_SW_TEXT", "You can switch. Run, or stay and fight. Close this when you're done."),
    ("NH_SW_OPT_STAY", "Close this"),
    ("NH_SW_OPT_ESC", "I'm running"),
    ("NH_SW_OPT_FGT", "I'm fighting"),
    ("NH_SW_RES_ESCAPE", "You're running. Close this call."),
    ("NH_SW_RES_FIGHT", "You're fighting. Close this call."),
    ("NH_FIN_TITLE_1", "Null Horizon: The gate"),
    ("NH_FIN_SUB_1", "Last stop"),
    (
        "NH_FIN_DESC_1",
        "Running and fighting both end here. Warp on, then find a portal. That portal is the gate.",
    ),
    ("NH_FIN_OBJ", "Reach the portal"),
    ("NH_FIN_MSG_WARP", "Warp to another system"),
    ("NH_FIN_MSG_GATE", "Get to the portal. That's the gate."),
    ("NH_SITE_TITLE_1", "Null Horizon: Other places"),
    ("NH_SITE_SUB_1", "Optional stops"),
    (
        "NH_SITE_DESC_1",
        "Optional. A wreck, a ruin, an observatory, a radio tower, a plaque, and a big building. None of this is the main job.",
    ),
    ("NH_SITE_OBJ", "Visit the marked places"),
    ("NH_SITE_MSG_WRECK", "Get to the crashed freighter."),
    ("NH_SITE_MSG_RUIN", "Get to the ruin."),
    ("NH_SITE_MSG_SPIRE", "Get to the observatory."),
    ("NH_SITE_MSG_MAST", "Get to the radio tower."),
    ("NH_SITE_MSG_STONE", "Get to the plaque."),
    ("NH_SITE_MSG_TRADE", "Get to the big building."),
    ("NH_ORB_TITLE_1", "Null Horizon: Off the ground"),
    ("NH_ORB_SUB_1", "A station and a dead hull"),
    ("NH_ORB_DESC_1", "Optional. Dock at the station, then visit a derelict freighter."),
    ("NH_ORB_OBJ", "Visit the station and the hull"),
    ("NH_ORB_MSG_DOCK", "Dock at the space station."),
    ("NH_ORB_MSG_HULL", "Get to the derelict freighter."),
    ("NH_IRIS_TITLE_1", "Null Horizon: Find Iris"),
    ("NH_IRIS_SUB_1", "She's at a ruin"),
    ("NH_IRIS_DESC_1", "Iris hasn't joined you. She's at a ruin. Ask her. Her glasswing stays on the call the whole time. Hatch the egg and summon her from the companion register."),
    ("NH_IRIS_OBJ", "Find Iris and ask"),
    ("NH_IRIS_MSG", "Iris isn't with you. Get to the ruin and ask."),
    ("NH_IRIS_TITLE", "Iris"),
    ("NH_IRIS_TEXT", "I'm Iris. I'm not on your ship. I've been at this ruin. Ask, and I'll come. The glasswing is me."),
    ("NH_IRIS_OPT", "Join my crew"),
    ("NH_IRIS_JOIN_TITLE", "Iris is coming"),
    ("NH_IRIS_JOIN_TEXT", "I'll come. Hatch the glasswing egg and summon me. I'll walk with you. Keel and Vess are still out there."),
    ("NH_IRIS_JOIN_OPT", "Iris is with me"),
    ("NH_KEEL_TITLE_1", "Null Horizon: Find Keel"),
    ("NH_KEEL_SUB_1", "He's at a wreck"),
    ("NH_KEEL_DESC_1", "Keel hasn't joined you. He's at a crashed freighter. Ask him. His bird stays on the call the whole time. Hatch the egg and summon him from the companion register."),
    ("NH_KEEL_OBJ", "Find Keel and ask"),
    ("NH_KEEL_MSG", "Keel isn't with you. Get to the crashed freighter and ask."),
    ("NH_KEEL_TITLE", "Keel"),
    ("NH_KEEL_TEXT", "I'm Keel. I'm not on your ship. I've been at this wreck. Ask, and I'll come. The bird is me."),
    ("NH_KEEL_OPT", "Join my crew"),
    ("NH_KEEL_JOIN_TITLE", "Keel is coming"),
    ("NH_KEEL_JOIN_TEXT", "I'll come. Hatch the egg and summon me. I'll walk with you. Iris and Vess are still out there."),
    ("NH_KEEL_JOIN_OPT", "Keel is with me"),
    ("NH_VESS_TITLE_1", "Null Horizon: Find Vess"),
    ("NH_VESS_SUB_1", "She's in a shelter"),
    ("NH_VESS_DESC_1", "Vess hasn't joined you. She's inside a shelter. Ask her. Her crab stays on the call the whole time. Hatch the egg and summon her from the companion register."),
    ("NH_VESS_OBJ", "Find Vess and ask"),
    ("NH_VESS_MSG", "Vess isn't with you. Go inside the shelter and ask."),
    ("NH_VESS_TITLE", "Vess"),
    ("NH_VESS_TEXT", "I'm Vess. I'm not on your ship. I've been in this shelter. Ask, and I'll come. The crab is me."),
    ("NH_VESS_OPT", "Join my crew"),
    ("NH_VESS_JOIN_TITLE", "Vess is coming"),
    ("NH_VESS_JOIN_TEXT", "I'll come. Hatch the egg and summon me. I'll walk with you. Iris and Keel are still out there."),
    ("NH_VESS_JOIN_OPT", "Vess is with me"),
    ("NH_TOWN_TITLE_1", "Null Horizon: The settlement"),
    ("NH_TOWN_SUB_1", "People live here"),
    ("NH_TOWN_DESC_1", "Optional. Go to a planetary settlement. People and animals should be in the square while you're there."),
    ("NH_TOWN_OBJ", "Walk through the settlement"),
    ("NH_TOWN_MSG", "Get to the settlement."),
    ("NH_TOWN_TITLE", "We live here"),
    ("NH_TOWN_TEXT", "We live here. It looks empty from the air. It isn't. We're not your crew."),
    ("NH_TOWN_OPT", "Alright"),
    ("NH_TOWN_STAY", "Stay in the square a bit. You'll see us."),
    ("NH_SABLE_SIDE_OPT", "What else is there?"),
    ("NH_SABLE_SIDE_TITLE", "Other marks"),
    ("NH_SABLE_SIDE_TEXT", "Those are optional. The actual story is the sweep, and the three people you still have to find."),
    ("NH_SABLE_SIDE_DONE", "Got it"),
    ("NH_SABLE_CLOSE", "I'll find them myself"),
    ("NH_SW_CLOSE", "Close the call"),
    ("NH_SHIP_TITLE_1", "Null Horizon: The ship"),
    ("NH_SHIP_SUB_1", "It wants you to stay"),
    ("NH_SHIP_DESC_1", "After every warp the ship calls. It wants you to stand in this solar system. It gets meaner every time you leave."),
    ("NH_SHIP_OBJ", "The ship calls after each warp"),
    ("NH_SHIP_MSG", "The ship goes quiet until you warp."),
    ("NH_SHIP_WHO", "Ship"),
    ("NH_SHIP_HANG", "Hang up"),
    ("NH_SHIP_X1", "Oh, you warped. Cute. You can stand in this solar system. I checked. Every warp you spend running makes the next one worse, and you just paid the first bit. Stay and fight, or jump again and let me enjoy being right."),
    ("NH_SHIP_X2", "Second jump. The last system would have held. You can stand in this solar system too. The longer you wait, the meaner they get. I'm not angry. I'm keeping score, and the score is unkind."),
    ("NH_SHIP_X3", "Three warps. You could have planted your feet in any of them. You can stand in this solar system, the one actually under you. Leave, and the next welcome is worse because you waited. I'll still be here. Unfortunately."),
    ("NH_SHIP_X4", "I did the math while you were being brave with the hyperdrive. Every warp adds a tooth. You can stand in this solar system. The next one will not be kinder, because you waited. Stand your ground, or give me another chance to say I told you so."),
    ("NH_SHIP_X5", "Still flying. Adorable. You can stand in this solar system. You won't. Every warp you wait, the next system gets worse, and I get meaner, which is the only part of this I like. Hang up and fight, or hang up and run. I will not be nicer."),
]



def _loc_table(entries: tuple[tuple[str, str], ...] | list[tuple[str, str]]) -> str:
    rows: list[str] = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkLocalisationTable">',
        '\t<Property name="Table">',
    ]
    for loc_id, text in entries:
        e_id = escape(loc_id)
        columns = localised(loc_id, text)
        rows.append(f'\t\t<Property name="Table" value="TkLocalisationEntry" _id="{e_id}">')
        rows.append(f'\t\t\t<Property name="Id" value="{e_id}" />')
        for language in GAME_LANGUAGES:
            rows.append(f'\t\t\t<Property name="{language}" value="{escape(columns[language])}" />')
        rows.append('\t\t</Property>')
    rows.extend(['\t</Property>', '</Data>'])
    return "\n".join(rows) + "\n"


def build_loctable_mxml() -> str:
    return _loc_table(LOC_ENTRIES)


def build_dragon_loctable_mxml() -> str:
    """Text for the dragons are cool mod. Null Horizon does not ship these lines."""
    return _loc_table((*DRAGON_LOC_ENTRIES, *KOBOLD_LOC_ENTRIES))


def _scan_event_xml(
    idx: int,
    name: str,
    search_type: str,
    building_class: str,
    end_type: str = "Interact",
) -> str:
    return f'''\t\t\t\t<Property name="ScanEvents" value="GcScanEventData" _index="{idx}">
\t\t\t\t\t<Property name="Name" value="{name}" />
\t\t\t\t\t<Property name="ForceOverridesAll" value="false" />
\t\t\t\t\t<Property name="SurveyDistance" value="40.000000" />
\t\t\t\t\t<Property name="SurveyDiscoveryOSDMessage" value="NH_SURVEY_OSD" />
\t\t\t\t\t<Property name="SurveyHUDName" value="NH_SURVEY_HUD" />
\t\t\t\t\t<Property name="EventStartType" value="Special" />
\t\t\t\t\t<Property name="EventEndType" value="{end_type}" />
\t\t\t\t\t<Property name="EventPriority" value="Regular" />
\t\t\t\t\t<Property name="BuildingLocation" value="Nearest" />
\t\t\t\t\t<Property name="SearchType" value="{search_type}" />
\t\t\t\t\t<Property name="SpecificBuildingClass" value="GcBuildingClassification">
\t\t\t\t\t\t<Property name="BuildingClass" value="{building_class}" />
\t\t\t\t\t</Property>
\t\t\t\t\t<Property name="SolarSystemLocation" value="LocalOrNear" />
\t\t\t\t</Property>'''


def _stage_wrap(idx: int, inner_stage_type: str, inner_props: str) -> str:
    return f'''\t\t\t\t<Property name="Stages" value="GcGenericMissionStage" _index="{idx}">
\t\t\t\t\t<Property name="Stage" value="{inner_stage_type}">
\t\t\t\t\t\t<Property name="{inner_stage_type}">
{inner_props}
\t\t\t\t\t\t</Property>
\t\t\t\t\t</Property>
\t\t\t\t</Property>'''


def _puzzle_option_xml(
    idx: int,
    name: str,
    text: str,
    rewards: list[str],
    next_interaction: str,
    keep_open: bool,
    mark_complete: bool,
    back_out: bool = False,
) -> str:
    if rewards:
        rew_xml = "\t\t\t\t\t\t\t\t<Property name=\"Rewards\">\n" + "\n".join(
            f'\t\t\t\t\t\t\t\t\t<Property name="Rewards" value="{r}" _index="{i}" />'
            for i, r in enumerate(rewards)
        ) + "\n\t\t\t\t\t\t\t\t</Property>"
    else:
        rew_xml = '\t\t\t\t\t\t\t\t<Property name="Rewards" />'
    return f'''\t\t\t\t\t\t\t<Property name="Options" value="GcAlienPuzzleOption" _index="{idx}">
\t\t\t\t\t\t\t\t<Property name="Name" value="{name}" />
\t\t\t\t\t\t\t\t<Property name="Text" value="{text}" />
\t\t\t\t\t\t\t\t<Property name="IsAlien" value="false" />
\t\t\t\t\t\t\t\t<Property name="ResponseLanguageOverride" value="GcAlienRace">
\t\t\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t<Property name="Cost" value="" />
{rew_xml}
\t\t\t\t\t\t\t\t<Property name="Mood" value="GcAlienMood">
\t\t\t\t\t\t\t\t\t<Property name="Mood" value="Neutral" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t<Property name="Prop" value="GcNPCPropType">
\t\t\t\t\t\t\t\t\t<Property name="NPCProp" value="DontCare" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t<Property name="OverrideWithAlienWord" value="false" />
\t\t\t\t\t\t\t\t<Property name="AlienWordSpecificRace" value="GcAlienRace">
\t\t\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t<Property name="ReseedInteractionOnUse" value="false" />
\t\t\t\t\t\t\t\t<Property name="KeepOpen" value="{"true" if keep_open else "false"}" />
\t\t\t\t\t\t\t\t<Property name="DisplayCost" value="false" />
\t\t\t\t\t\t\t\t<Property name="TruncateCost" value="false" />
\t\t\t\t\t\t\t\t<Property name="MarkInteractionComplete" value="{"true" if mark_complete else "false"}" />
\t\t\t\t\t\t\t\t<Property name="NextInteraction" value="{next_interaction}" />
\t\t\t\t\t\t\t\t<Property name="SelectedOnBackOut" value="{"true" if back_out else "false"}" />
\t\t\t\t\t\t\t</Property>'''


def _puzzle_entry_xml(entry_id: str, title: str, text: str, options_xml: str, idx: int = 0) -> str:
    return f'''\t\t\t\t\t<Property name="Table" value="GcAlienPuzzleEntry" _id="{entry_id}" _index="{idx}">
\t\t\t\t\t\t<Property name="ProgressionIndex" value="-1" />
\t\t\t\t\t\t<Property name="MinProgressionForSelection" value="0" />
\t\t\t\t\t\t<Property name="Id" value="{entry_id}" />
\t\t\t\t\t\t<Property name="Race" value="GcAlienRace">
\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="Type" value="GcInteractionType">
\t\t\t\t\t\t\t<Property name="InteractionType" value="None" />
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="Category" value="GcAlienPuzzleCategory">
\t\t\t\t\t\t\t<Property name="AlienPuzzleCategory" value="Default" />
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="AdditionalOptions" value="None" />
\t\t\t\t\t\t<Property name="Title" value="{title}" />
\t\t\t\t\t\t<Property name="Text" value="{text}" />
\t\t\t\t\t\t<Property name="TextAlien" value="" />
\t\t\t\t\t\t<Property name="TranslateAlienText" value="false" />
\t\t\t\t\t\t<Property name="TranslationBrackets" value="false" />
\t\t\t\t\t\t<Property name="ForceLongTextSplitting" value="false" />
\t\t\t\t\t\t<Property name="ProgressiveDialogue" value="true" />
\t\t\t\t\t\t<Property name="RequiresScanEvent" value="" />
\t\t\t\t\t\t<Property name="Options">
{options_xml}
\t\t\t\t\t\t</Property>
\t\t\t\t\t</Property>'''


def _mission_xml(
    mission_id: str,
    title_fmt: str,
    sub_fmt: str,
    desc_fmt: str,
    obj_id: str,
    autostart: str,
    dialog_xml: str,
    scan_events_xml: str,
    rewards_xml: str,
    inner_stages_xml: str,
    restart_on_completion: bool = False,
    extra: str = "",
) -> str:
    return f'''\t\t<Property name="Missions" value="GcGenericMissionSequence" _id="{mission_id}">
\t\t\t<Property name="MissionID" value="{mission_id}" />
\t\t\t<Property name="MissionClass" value="Secondary" />
\t\t\t<Property name="MissionIsCritical" value="false" />
\t\t\t<Property name="MissionObjective" value="{obj_id}" />
\t\t\t<Property name="MissionTitles" value="GcNumberedTextList">
\t\t\t\t<Property name="Format" value="{title_fmt}" />
\t\t\t\t<Property name="Count" value="1" />
\t\t\t</Property>
\t\t\t<Property name="MissionSubtitles" value="GcNumberedTextList">
\t\t\t\t<Property name="Format" value="{sub_fmt}" />
\t\t\t\t<Property name="Count" value="1" />
\t\t\t</Property>
\t\t\t<Property name="MissionDescriptions" value="GcNumberedTextList">
\t\t\t\t<Property name="Format" value="{desc_fmt}" />
\t\t\t\t<Property name="Count" value="1" />
\t\t\t</Property>
\t\t\t<Property name="MissionCategory" value="GcMissionCategory">
\t\t\t\t<Property name="MissionCategory" value="Mission" />
\t\t\t</Property>
\t\t\t<Property name="AutoStart" value="{autostart}" />
\t\t\t<Property name="RestartOnCompletion" value="{"true" if restart_on_completion else "false"}" />
\t\t\t<Property name="CancelSetsComplete" value="false" />
{extra}{dialog_xml}
{scan_events_xml}
{rewards_xml}
\t\t\t<Property name="StartConditionTest" value="GcMissionConditionTest">
\t\t\t\t<Property name="ConditionTest" value="AllTrue" />
\t\t\t</Property>
\t\t\t<Property name="StartingConditions" />
\t\t\t<Property name="Stages">
\t\t\t\t<Property name="Stages" value="GcGenericMissionStage" _index="0">
\t\t\t\t\t<Property name="Stage" value="GcMissionSequenceGroup">
\t\t\t\t\t\t<Property name="GcMissionSequenceGroup">
\t\t\t\t\t\t\t<Property name="Silent" value="false" />
\t\t\t\t\t\t\t<Property name="ObjectiveID" value="{obj_id}" />
\t\t\t\t\t\t\t<Property name="ObjectiveTipID" value="{desc_fmt.replace('%d', '1')}" />
\t\t\t\t\t\t\t<Property name="Stages">
{inner_stages_xml}
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t</Property>
\t\t\t\t</Property>
\t\t\t</Property>
\t\t</Property>'''



def _contact_mission(mission_id: str, prefix: str, rewards_xml: str, encounter_id: str | None = None) -> str:
    """One holo contact. Pin it and the speaker's animal stays for the whole hail."""
    leave = _puzzle_option_xml(0, "ALL_REQUEST_LEAVE", "", [], "", False, True)
    dialog_id = prefix + "_DLG"
    dialog = "\n".join([
        '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">',
        '\t\t\t\t<Property name="Table">',
        _puzzle_entry_xml(dialog_id, prefix + "_TITLE", prefix + "_TEXT", leave, 0),
        '\t\t\t\t</Property>',
        '\t\t\t</Property>',
    ])
    if encounter_id:
        stages = "\n".join([
            _wait_until_current(0, prefix + "_MSG"),
            _presence_stage(1, encounter_id),
            _hail_stage(2, prefix + "_MSG", dialog_id, True, prefix, True),
            _clear_presence_stage(3),
        ])
        rewards_xml = _clear_presence_rewards()
    else:
        stages = _stage_wrap(
            0,
            "GcMissionSequenceCommunicator",
            '\t\t\t\t\t\t\t<Property name="Message" value="' + prefix + '_MSG" />\n'
            '\t\t\t\t\t\t\t<Property name="VRMessage" value="' + prefix + '_MSG" />\n'
            '\t\t\t\t\t\t\t<Property name="OptionalWaitMessage" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="OSDMessage" value="NH_ACT1_OSD_COMMS" />\n'
            '\t\t\t\t\t\t\t<Property name="Comms" value="GcPlayerCommunicatorMessage">\n'
            '\t\t\t\t\t\t\t\t<Property name="Dialog" value="' + dialog_id + '" />\n'
            '\t\t\t\t\t\t\t\t<Property name="ShowHologram" value="true" />\n'
            '\t\t\t\t\t\t\t\t<Property name="CommunicatorType" value="HoloNoone" />\n'
            '\t\t\t\t\t\t\t\t<Property name="RaceOverride" value="GcAlienRace">\n'
            '\t\t\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />\n'
            '\t\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t\t<Property name="ShipHUDOverride" value="HUD_INC_MYSTERY" />\n'
            '\t\t\t\t\t\t\t\t<Property name="HailAudioOverride" value="GcAudioWwiseEvents">\n'
            '\t\t\t\t\t\t\t\t\t<Property name="AkEvent" value="INVALID_EVENT" />\n'
            '\t\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t<Property name="AutoOpen" value="false" />\n'
            '\t\t\t\t\t\t\t<Property name="UsePulseEncounterObjectAsAttachment" value="false" />\n'
            '\t\t\t\t\t\t\t<Property name="MinTimeInSpaceBeforeCall" value="0.000000" />\n'
            '\t\t\t\t\t\t\t<Property name="FormatDialogIDWithSeasonData" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="DebugText" value="' + prefix + '" />',
        )
    return _mission_xml(
        mission_id,
        prefix + "_TITLE_%d",
        prefix + "_SUB_%d",
        prefix + "_DESC_%d",
        prefix + "_OBJ",
        "AllModes",
        dialog,
        '\t\t\t<Property name="ScanEvents" />',
        rewards_xml,
        stages,
    )

def _xml(tabs: int, body: str) -> str:
    return ("\t" * tabs) + body


def _pirate_stage(idx: int, squads: int, attack: str) -> str:
    props = "\n".join([
        _xml(7, '<Property name="PirateSpawnType" value="ProbeSuccess" />'),
        _xml(7, f'<Property name="NumSquads" value="{squads}" />'),
        _xml(7, f'<Property name="AttackDefinition" value="{attack}" />'),
        _xml(7, '<Property name="RewardMessageOverride" value="" />'),
        _xml(7, '<Property name="Silent" value="true" />'),
        _xml(7, '<Property name="DistanceOverride" value="-1800.000000" />'),
        _xml(7, '<Property name="ForceSpawn" value="true" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequencePirates", props)


def _wait_stage(idx: int, seconds: str, message: str) -> str:
    # This game build's wait stage has no player-facing Message field.
    # The mission objective carries the null-interval line. `message` stays in the call for the log.
    del message
    props = "\n".join([
        _xml(7, '<Property name="DebugText" value="Null interval" />'),
        _xml(7, f'<Property name="Time" value="{seconds}" />'),
        _xml(7, '<Property name="SuppressMessages" value="false" />'),
        _xml(7, '<Property name="MultiplyTimeBySeasonValue" value="false" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWait", props)


def _destroy_wave_stage(idx: int, message: str) -> str:
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, '<Property name="ConditionTest" value="GcMissionConditionTest">'),
        _xml(8, '<Property name="ConditionTest" value="AllTrue" />'),
        _xml(7, "</Property>"),
        _xml(7, '<Property name="Conditions">'),
        _xml(8, '<Property name="Conditions" value="GcMissionConditionWaitForPirates" _index="0">'),
        _xml(9, '<Property name="GcMissionConditionWaitForPirates">'),
        _xml(10, '<Property name="LivingPirates" value="0" />'),
        _xml(10, '<Property name="CountHostileTraders" value="false" />'),
        _xml(10, '<Property name="CompleteOnlyInSpace" value="false" />'),
        _xml(10, '<Property name="CareAboutAttackingPlayer" value="false" />'),
        _xml(10, '<Property name="CheckAllFireteamMembers" value="false" />'),
        _xml(10, '<Property name="Test" value="TkEqualityEnum">'),
        _xml(11, '<Property name="EqualityEnum" value="Equal" />'),
        _xml(10, "</Property>"),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForConditions", props)


def _hail_stage(idx: int, message: str, dialog_id: str, auto_open: bool, debug: str, attach_creature: bool = False) -> str:
    auto = "true" if auto_open else "false"
    hologram = "false" if attach_creature else "true"
    attached = "true" if attach_creature else "false"
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, f'<Property name="VRMessage" value="{message}" />'),
        _xml(7, '<Property name="OptionalWaitMessage" value="" />'),
        _xml(7, '<Property name="OSDMessage" value="NH_ACT1_OSD_COMMS" />'),
        _xml(7, '<Property name="Comms" value="GcPlayerCommunicatorMessage">'),
        _xml(8, f'<Property name="Dialog" value="{dialog_id}" />'),
        _xml(8, f'<Property name="ShowHologram" value="{hologram}" />'),
        _xml(8, '<Property name="CommunicatorType" value="HoloNoone" />'),
        _xml(8, '<Property name="RaceOverride" value="GcAlienRace">'),
        _xml(9, '<Property name="AlienRace" value="None" />'),
        _xml(8, "</Property>"),
        _xml(8, '<Property name="ShipHUDOverride" value="HUD_INC_MYSTERY" />'),
        _xml(8, '<Property name="HailAudioOverride" value="GcAudioWwiseEvents">'),
        _xml(9, '<Property name="AkEvent" value="INVALID_EVENT" />'),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
        _xml(7, f'<Property name="AutoOpen" value="{auto}" />'),
        _xml(7, f'<Property name="UsePulseEncounterObjectAsAttachment" value="{attached}" />'),
        _xml(7, '<Property name="MinTimeInSpaceBeforeCall" value="0.000000" />'),
        _xml(7, '<Property name="FormatDialogIDWithSeasonData" value="" />'),
        _xml(7, f'<Property name="DebugText" value="{debug}" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceCommunicator", props)


def _wait_until_current(idx: int, message: str) -> str:
    """Do not summon anyone until the player has this mission pinned."""
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, '<Property name="ConditionTest" value="GcMissionConditionTest">'),
        _xml(8, '<Property name="ConditionTest" value="AllTrue" />'),
        _xml(7, "</Property>"),
        _xml(7, '<Property name="Conditions">'),
        _xml(8, '<Property name="Conditions" value="GcMissionConditionIsCurrentMission" _index="0">'),
        _xml(9, '<Property name="GcMissionConditionIsCurrentMission" />'),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForConditions", props)


def _presence_stage(idx: int, encounter_id: str) -> str:
    """Bring the speaker's animal in before the hail opens, and leave it there."""
    props = "\n".join([
        _xml(7, '<Property name="Message" value="" />'),
        _xml(7, '<Property name="MessageNoShip" value="" />'),
        _xml(7, '<Property name="MessageNotPulsing" value="" />'),
        _xml(7, '<Property name="MessageSignalBlocked" value="" />'),
        _xml(7, '<Property name="MessageEncounterReady" value="" />'),
        _xml(7, '<Property name="ShipHUDOverrideWhenReady" value="" />'),
        _xml(7, '<Property name="MinTimeInPulse" value="0.000000" />'),
        _xml(7, f'<Property name="PulseEncounterID" value="{encounter_id}" />'),
        _xml(7, '<Property name="TakeEncounterIDFromSeasonData" value="false" />'),
        _xml(7, '<Property name="AllowAnyEncounter" value="false" />'),
        _xml(7, '<Property name="Silent" value="true" />'),
        _xml(7, '<Property name="AllowOutsideShipInSpace" value="false" />'),
        _xml(7, '<Property name="AllowAnywhere" value="true" />'),
        _xml(7, '<Property name="EnsureClearOfSolarSystemObjects" value="false" />'),
        _xml(7, '<Property name="ExtraEncounterIDs" />'),
        _xml(7, f'<Property name="DebugText" value="{encounter_id}" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceCreateSpecificPulseEncounter", props)


def _clear_presence_stage(idx: int) -> str:
    props = "\n".join([
        _xml(7, '<Property name="Message" value="" />'),
        _xml(7, '<Property name="Reward" value="R_NH_VISCLR" />'),
        _xml(7, '<Property name="DoMissionBoardOverride" value="false" />'),
        _xml(7, '<Property name="Silent" value="true" />'),
        _xml(7, '<Property name="RewardInventoryOverride" value="None" />'),
        _xml(7, '<Property name="DebugText" value="Clear hail animals" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceReward", props)


def _reward_entry(reward_id: str, items_xml: str) -> str:
    return "\n".join([
        _xml(4, f'<Property name="Rewards" value="GcGenericRewardTableEntry" _id="{reward_id}">'),
        _xml(5, f'<Property name="Id" value="{reward_id}" />'),
        _xml(5, '<Property name="List" value="GcRewardTableItemList">'),
        _xml(6, '<Property name="RewardChoice" value="GiveAll" />'),
        _xml(6, '<Property name="OverrideZeroSeed" value="false" />'),
        _xml(6, '<Property name="UseInventoryChoiceOverride" value="false" />'),
        _xml(6, '<Property name="IncrementStat" value="" />'),
        _xml(6, '<Property name="List">'),
        items_xml,
        _xml(6, "</Property>"),
        _xml(5, "</Property>"),
        _xml(4, "</Property>"),
    ])


def _rewards_block(*entries: str) -> str:
    return "\n".join([_xml(3, '<Property name="Rewards">'), *entries, _xml(3, "</Property>")])


def _pulse_clear_entry() -> str:
    item = "\n".join([
        _xml(7, '<Property name="List" value="GcRewardTableItem" _index="0">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="" />'),
        _xml(8, '<Property name="Reward" value="GcRewardCleanUpPulseEncounter">'),
        _xml(9, '<Property name="GcRewardCleanUpPulseEncounter" />'),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])
    return _reward_entry("R_NH_VISCLR", item)


def _clear_presence_rewards() -> str:
    return _rewards_block(_pulse_clear_entry())


_DROPPED_MISSIONS = (
    "NH_SITES",
    "NH_ORBIT",
    "NH_LEDGER",
    "NH_VIGIL",
    "NH_MONO",
    "NH_SCOUT",
    "NH_TOWN",
    "NH_SABLE",
)


def _complete_mission_item(index: int, mission_id: str) -> str:
    return "\n".join([
        _xml(7, f'<Property name="List" value="GcRewardTableItem" _index="{index}">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="" />'),
        _xml(8, '<Property name="Reward" value="GcRewardCompleteMission">'),
        _xml(9, '<Property name="GcRewardCompleteMission">'),
        _xml(10, f'<Property name="Mission" value="{mission_id}" />'),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])


def _quiet_reward_entry() -> str:
    items = "\n".join(
        _complete_mission_item(index, mission_id)
        for index, mission_id in enumerate(_DROPPED_MISSIONS)
    )
    return _reward_entry("R_NH_QUIET", items)


def _start_mission_item(index: int, mission_id: str, restart: bool) -> str:
    flag = "true" if restart else "false"
    return "\n".join([
        _xml(7, f'<Property name="List" value="GcRewardTableItem" _index="{index}">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="" />'),
        _xml(8, '<Property name="Reward" value="GcRewardMission">'),
        _xml(9, '<Property name="GcRewardMission">'),
        _xml(10, f'<Property name="Mission" value="{mission_id}" />'),
        _xml(10, '<Property name="SetAsSelected" value="false" />'),
        _xml(10, f'<Property name="Restart" value="{flag}" />'),
        _xml(10, '<Property name="FailRewardIfMissionActive" value="false" />'),
        _xml(10, '<Property name="AlreadyActiveFailureMessage" value="" />'),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])


def _start_scan_stage(idx: int, event: str) -> str:
    return _stage_wrap(idx, "GcMissionSequenceStartScanEvent", "\n".join([
        _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
        _xml(7, f'<Property name="Event" value="{event}" />'),
        _xml(7, '<Property name="Time" value="1.000000" />'),
    ]))


def _goto_stage(idx: int, event: str, message: str, distance: str, inside: bool = False) -> str:
    lines = [
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, f'<Property name="Event" value="{event}" />'),
        _xml(7, f'<Property name="Distance" value="{distance}" />'),
        _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
    ]
    if inside:
        lines.append(_xml(7, '<Property name="RequireInsideToEnd" value="true" />'))
    return _stage_wrap(idx, "GcMissionSequenceGetToScanEvent", "\n".join(lines))


def _warp_stage(idx: int, message: str) -> str:
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, '<Property name="Amount" value="1" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForWarps", props)


def _rearm_stage(idx: int, mission_id: str, debug: str) -> str:
    """Start a mission again without pinning it or opening a call."""
    props = "\n".join([
        _xml(7, '<Property name="Message" value="" />'),
        _xml(7, f'<Property name="DebugText" value="{debug}" />'),
        _xml(7, f'<Property name="MissionID" value="{mission_id}" />'),
        _xml(7, '<Property name="MakeCurrent" value="false" />'),
        _xml(7, '<Property name="Restart" value="true" />'),
        _xml(7, '<Property name="Forced" value="false" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceStartMission", props)


def _chain_stage(idx: int, mission_id: str, debug: str) -> str:
    props = "\n".join([
        _xml(7, '<Property name="Message" value="" />'),
        _xml(7, f'<Property name="DebugText" value="{debug}" />'),
        _xml(7, f'<Property name="MissionID" value="{mission_id}" />'),
        _xml(7, '<Property name="MakeCurrent" value="true" />'),
        _xml(7, '<Property name="Restart" value="false" />'),
        _xml(7, '<Property name="Forced" value="false" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceStartMission", props)


def _strike_rewards() -> str:
    return "\n".join([
        _xml(3, '<Property name="Rewards">'),
        _xml(4, '<Property name="Rewards" value="GcGenericRewardTableEntry" _id="R_NH_STRIKE">'),
        _xml(5, '<Property name="Id" value="R_NH_STRIKE" />'),
        _xml(5, '<Property name="List" value="GcRewardTableItemList">'),
        _xml(6, '<Property name="RewardChoice" value="GiveAll" />'),
        _xml(6, '<Property name="OverrideZeroSeed" value="false" />'),
        _xml(6, '<Property name="UseInventoryChoiceOverride" value="false" />'),
        _xml(6, '<Property name="IncrementStat" value="" />'),
        _xml(6, '<Property name="List">'),
        _xml(7, '<Property name="List" value="GcRewardTableItem" _index="0">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="wanted" />'),
        _xml(8, '<Property name="Reward" value="GcRewardWantedLevel">'),
        _xml(9, '<Property name="GcRewardWantedLevel">'),
        _xml(10, '<Property name="Message" value="" />'),
        _xml(10, '<Property name="Level" value="4" />'),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
        _xml(6, "</Property>"),
        _xml(5, "</Property>"),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])


def _pursuit_mission() -> str:
    """Three single hunters. Sable names the first gap borrowed quiet."""
    borrow = _puzzle_option_xml(0, "NH_BORROW_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_BORROW_DLG", "NH_BORROW_TITLE", "NH_BORROW_TEXT", borrow, 0),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _wait_stage(0, "45.000000", "NH_PURSUE_MSG_1"),
        _hail_stage(1, "NH_BORROW_MSG", "NH_BORROW_DLG", True, "Borrowed quiet"),
        _pirate_stage(2, 1, "NH_RECON"),
        _wait_stage(3, "120.000000", "NH_PURSUE_MSG_2"),
        _pirate_stage(4, 1, "NH_RECON"),
        _wait_stage(5, "180.000000", "NH_PURSUE_MSG_3"),
        _pirate_stage(6, 1, "NH_RECON"),
    ])
    return _mission_xml(
        "NH_PURSUE",
        "NH_PURSUE_TITLE_%d",
        "NH_PURSUE_SUB_%d",
        "NH_PURSUE_DESC_%d",
        "NH_PURSUE_OBJ",
        "None",
        dialog,
        _xml(3, '<Property name="ScanEvents" />'),
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _swarm_mission() -> str:
    """The lattice answers a haven, refiles you after each loss, and still has to be destroyed."""
    opt = _puzzle_option_xml(0, "NH_SUBJ_OPT", "", ["R_NH_STRIKE"], "", False, True)
    stay2 = _puzzle_option_xml(0, "NH_LAT2_OPT", "", [], "", False, True)
    stay3 = _puzzle_option_xml(0, "NH_LAT3_OPT", "", [], "", False, True)
    stay4 = _puzzle_option_xml(0, "NH_LAT4_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_SUBJ_DLG", "NH_SUBJ_TITLE", "NH_SUBJ_TEXT", opt, 0),
        _puzzle_entry_xml("NH_LAT2_DLG", "NH_LAT2_TITLE", "NH_LAT2_TEXT", stay2, 1),
        _puzzle_entry_xml("NH_LAT3_DLG", "NH_LAT3_TITLE", "NH_LAT3_TEXT", stay3, 2),
        _puzzle_entry_xml("NH_LAT4_DLG", "NH_LAT4_TITLE", "NH_LAT4_TEXT", stay4, 3),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _hail_stage(0, "NH_SUBJ_MSG", "NH_SUBJ_DLG", True, "Subjugator"),
        _pirate_stage(1, 2, "NH_FLANK"),
        _destroy_wave_stage(2, "NH_SWARM_MSG_T2"),
        _hail_stage(3, "NH_LAT2_MSG", "NH_LAT2_DLG", True, "Refile"),
        _pirate_stage(4, 3, "NH_GUN"),
        _destroy_wave_stage(5, "NH_SWARM_MSG_T3"),
        _hail_stage(6, "NH_LAT3_MSG", "NH_LAT3_DLG", True, "Refile"),
        _pirate_stage(7, 3, "NH_HARV"),
        _destroy_wave_stage(8, "NH_SWARM_MSG_T4"),
        _hail_stage(9, "NH_LAT4_MSG", "NH_LAT4_DLG", True, "Refile"),
        _pirate_stage(10, 4, "NH_SWARM"),
        _destroy_wave_stage(11, "NH_SWARM_MSG_T5"),
        _chain_stage(12, "NH_FINALE", "Sanctuary gate"),
    ])
    return _mission_xml(
        "NH_SWARM",
        "NH_SWARM_TITLE_%d",
        "NH_SWARM_SUB_%d",
        "NH_SWARM_DESC_%d",
        "NH_SWARM_OBJ",
        "None",
        dialog,
        _xml(3, '<Property name="ScanEvents" />'),
        _strike_rewards(),
        stages,
    )


def _evac_mission() -> str:
    """Sable stamps the leaving. The crew meets at a radio mast, then one hull jumps."""
    to_iris = _puzzle_option_xml(0, "NH_EVAC_IRIS_OPT", "", [], "NH_EVAC_IRIS", False, False)
    to_keel = _puzzle_option_xml(0, "NH_EVAC_KEEL_OPT", "", [], "NH_EVAC_KEEL", False, False)
    to_vess = _puzzle_option_xml(0, "NH_EVAC_VESS_OPT", "", [], "NH_EVAC_VESS", False, False)
    leave = _puzzle_option_xml(0, "NH_EVAC_WARP_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_EVAC_DLG", "NH_EVAC_SABLE_TITLE", "NH_EVAC_SABLE_TEXT", to_iris, 0),
        _puzzle_entry_xml("NH_EVAC_IRIS", "NH_EVAC_IRIS_TITLE", "NH_EVAC_IRIS_TEXT", to_keel, 1),
        _puzzle_entry_xml("NH_EVAC_KEEL", "NH_EVAC_KEEL_TITLE", "NH_EVAC_KEEL_TEXT", to_vess, 2),
        _puzzle_entry_xml("NH_EVAC_VESS", "NH_EVAC_VESS_TITLE", "NH_EVAC_VESS_TEXT", leave, 3),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, "SE_NH_MUSTER", "FindBuildingClass", "RadioTower", "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _wait_until_current(0, "NH_EVAC_MSG"),
        _presence_stage(1, ENCOUNTER_CREW),
        _hail_stage(2, "NH_EVAC_MSG", "NH_EVAC_DLG", True, "Crew muster", True),
        _clear_presence_stage(3),
        _stage_wrap(4, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_MUSTER" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(5, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_EVAC_MSG_BUOY" />'),
            _xml(7, '<Property name="Event" value="SE_NH_MUSTER" />'),
            _xml(7, '<Property name="Distance" value="40.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
        ])),
        _pirate_stage(6, 1, "NH_RECON"),
        _warp_stage(7, "NH_EVAC_MSG_WARP"),
        _chain_stage(8, "NH_FINALE", "Quiet star gate"),
    ])
    return _mission_xml(
        "NH_EVAC",
        "NH_EVAC_TITLE_%d",
        "NH_EVAC_SUB_%d",
        "NH_EVAC_DESC_%d",
        "NH_EVAC_OBJ",
        "None",
        dialog,
        scans,
        _clear_presence_rewards(),
        stages,
    )


def _pet_reward_item(index: int, name: str, species: str, creature: str, biome: str, scale: str, species_seed: int, genus_seed: int) -> str:
    """One companion egg. The name is the person. The creature type is their species."""
    egg = "\n".join([
        _xml(8, '<Property name="Reward" value="GcRewardSpecificPetEgg">'),
        _xml(9, '<Property name="GcRewardSpecificPetEgg">'),
        _xml(10, '<Property name="ImmediatelyHatchable" value="true" />'),
        _xml(10, '<Property name="EggData">'),
        _xml(11, f'<Property name="Scale" value="{scale}" />'),
        _xml(11, '<Property name="CreatureID" value="" />'),
        _xml(11, f'<Property name="SpeciesSeed" value="{species_seed}" />'),
        _xml(11, f'<Property name="GenusSeed" value="{genus_seed}" />'),
        _xml(11, f'<Property name="CreatureSeed" value="{species_seed + 2}" />'),
        _xml(11, f'<Property name="CreatureSecondarySeed" value="{species_seed + 3}" />'),
        _xml(11, f'<Property name="ColourBaseSeed" value="{species_seed + 4}" />'),
        _xml(11, f'<Property name="BoneScaleSeed" value="{species_seed + 5}" />'),
        _xml(11, f'<Property name="CustomSpeciesName" value="{species}" />'),
        _xml(11, '<Property name="AllowUnmodifiedReroll" value="false" />'),
        _xml(11, '<Property name="Predator" value="false" />'),
        _xml(11, '<Property name="HasFur" value="false" />'),
        _xml(11, '<Property name="Biome">'),
        _xml(12, f'<Property name="Biome" value="{biome}" />'),
        _xml(11, "</Property>"),
        _xml(11, '<Property name="CreatureType">'),
        _xml(12, f'<Property name="CreatureType" value="{creature}" />'),
        _xml(11, "</Property>"),
        _xml(11, f'<Property name="CustomName" value="{name}" />'),
        _xml(11, '<Property name="Trust" value="1.000000" />'),
        _xml(11, '<Property name="EggModified" value="true" />'),
        _xml(11, '<Property name="HasBeenSummoned" value="false" />'),
        _xml(10, "</Property>"),
        _xml(10, '<Property name="ForceSpecialMessage" value="false" />'),
        _xml(10, '<Property name="SpecialMessageProdID" value="" />'),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
    ])
    return "\n".join([
        _xml(7, f'<Property name="List" value="GcRewardTableItem" _index="{index}">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="" />'),
        egg,
        _xml(7, "</Property>"),
    ])


def _find_rewards() -> str:
    """Sending the player out restarts a finished hail so they can ask again."""
    items = [
        _start_mission_item(0, "NH_NPC_IRIS", True),
        _start_mission_item(1, "NH_NPC_KEEL", True),
        _start_mission_item(2, "NH_NPC_VESS", True),
    ]
    items.extend(
        _complete_mission_item(index + 3, mission_id)
        for index, mission_id in enumerate(_DROPPED_MISSIONS)
    )
    return _rewards_block(_reward_entry("R_NH_FIND", "\n".join(items)))


def _crew_mission() -> str:
    """You start alone. This hail sends you to find the three. It does not give them to you."""
    give = _puzzle_option_xml(0, "NH_CREW_OPT", "", ["R_NH_FIND"], "NH_CREW_HOW", False, False)
    done = _puzzle_option_xml(0, "NH_CREW_HOW_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_CREW_DLG", "NH_CREW_TITLE", "NH_CREW_TEXT", give, 0),
        _puzzle_entry_xml("NH_CREW_HOW", "NH_CREW_HOW_TITLE", "NH_CREW_HOW_TEXT", done, 1),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    stages = _hail_stage(0, "NH_CREW_MSG", "NH_CREW_DLG", False, "Find the crew")
    return _mission_xml(
        "NH_CREW",
        "NH_CREW_TITLE_%d",
        "NH_CREW_SUB_%d",
        "NH_CREW_DESC_%d",
        "NH_CREW_OBJ",
        "AllModes",
        dialog,
        _xml(3, '<Property name="ScanEvents" />'),
        _find_rewards(),
        stages,
    )


def _recruit_mission(
    mission_id: str,
    prefix: str,
    encounter_id: str,
    scan_name: str,
    building: str,
    distance: str,
    reward_id: str,
    egg: tuple[str, str, str, str, str, int, int],
    inside: bool = False,
) -> str:
    """Go to where they stayed, ask them to join, and keep their animal up for the whole hail."""
    name, species, creature, biome, scale, species_seed, genus_seed = egg
    ask = _puzzle_option_xml(0, prefix + "_OPT", "", [reward_id], prefix + "_JOIN", False, False)
    joined = _puzzle_option_xml(0, prefix + "_JOIN_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml(prefix + "_DLG", prefix + "_TITLE", prefix + "_TEXT", ask, 0),
        _puzzle_entry_xml(prefix + "_JOIN", prefix + "_JOIN_TITLE", prefix + "_JOIN_TEXT", joined, 1),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, scan_name, "FindBuildingClass", building, "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _start_scan_stage(0, scan_name),
        _goto_stage(1, scan_name, prefix + "_MSG", distance, inside),
        _presence_stage(2, encounter_id),
        _hail_stage(3, prefix + "_MSG", prefix + "_DLG", True, prefix, True),
        _clear_presence_stage(4),
    ])
    rewards = _rewards_block(
        _pulse_clear_entry(),
        _reward_entry(reward_id, _pet_reward_item(0, name, species, creature, biome, scale, species_seed, genus_seed)),
    )
    return _mission_xml(
        mission_id,
        prefix + "_TITLE_%d",
        prefix + "_SUB_%d",
        prefix + "_DESC_%d",
        prefix + "_OBJ",
        "None",
        dialog,
        scans,
        rewards,
        stages,
    )


def _sable_mission() -> str:
    """Sable is not crew. She does not add extra jobs to the log."""
    stay = _puzzle_option_xml(0, "NH_SABLE_CLOSE", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_SABLE_DLG", "NH_SABLE_TITLE", "NH_SABLE_TEXT", stay, 0),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    stages = _hail_stage(0, "NH_SABLE_MSG", "NH_SABLE_DLG", False, "Sable")
    return _mission_xml(
        "NH_SABLE",
        "NH_SABLE_TITLE_%d",
        "NH_SABLE_SUB_%d",
        "NH_SABLE_DESC_%d",
        "NH_SABLE_OBJ",
        "None",
        dialog,
        _xml(3, '<Property name="ScanEvents" />'),
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _town_mission() -> str:
    """A settlement square with animals in it for the visit, then the corner goes quiet."""
    leave = _puzzle_option_xml(0, "NH_TOWN_OPT", "", [], "", False, True)
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_TOWN_DLG", "NH_TOWN_TITLE", "NH_TOWN_TEXT", leave, 0),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, "SE_NH_TOWN", "FindBuildingClass", "Settlement_Hub", "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _start_scan_stage(0, "SE_NH_TOWN"),
        _goto_stage(1, "SE_NH_TOWN", "NH_TOWN_MSG", "50.000000"),
        _presence_stage(2, ENCOUNTER_TOWN),
        _hail_stage(3, "NH_TOWN_MSG", "NH_TOWN_DLG", True, "Settlement", True),
        _wait_stage(4, "180.000000", "NH_TOWN_STAY"),
        _clear_presence_stage(5),
    ])
    return _mission_xml(
        "NH_TOWN",
        "NH_TOWN_TITLE_%d",
        "NH_TOWN_SUB_%d",
        "NH_TOWN_DESC_%d",
        "NH_TOWN_OBJ",
        "None",
        dialog,
        scans,
        _clear_presence_rewards(),
        stages,
    )


def _ledger_mission() -> str:
    """Sable files a stone and a spire. Bearings, not a drawn route."""
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, "SE_NH_FILE", "FindBuildingClass", "Plaque", "Proximity"),
        _scan_event_xml(1, "SE_NH_PAGE", "FindBuildingClass", "Observatory", "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_FILE" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(1, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_LEDGER_MSG_STONE" />'),
            _xml(7, '<Property name="Event" value="SE_NH_FILE" />'),
            _xml(7, '<Property name="Distance" value="30.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
        ])),
        _stage_wrap(2, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_PAGE" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(3, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_LEDGER_MSG_SPIRE" />'),
            _xml(7, '<Property name="Event" value="SE_NH_PAGE" />'),
            _xml(7, '<Property name="Distance" value="40.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
        ])),
    ])
    return _mission_xml(
        "NH_LEDGER",
        "NH_LEDGER_TITLE_%d",
        "NH_LEDGER_SUB_%d",
        "NH_LEDGER_DESC_%d",
        "NH_LEDGER_OBJ",
        "None",
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">') + "\n"
        + _xml(4, '<Property name="Table" />') + "\n"
        + _xml(3, "</Property>"),
        scans,
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _vigil_mission() -> str:
    """Vess's short quiet inside a shelter."""
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, "SE_NH_DOOR", "FindBuildingClass", "Shelter", "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_DOOR" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(1, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_VIGIL_MSG_DOOR" />'),
            _xml(7, '<Property name="Event" value="SE_NH_DOOR" />'),
            _xml(7, '<Property name="Distance" value="25.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
            _xml(7, '<Property name="RequireInsideToEnd" value="true" />'),
        ])),
        _wait_stage(2, "25.000000", "NH_VIGIL_MSG_QUIET"),
    ])
    return _mission_xml(
        "NH_VIGIL",
        "NH_VIGIL_TITLE_%d",
        "NH_VIGIL_SUB_%d",
        "NH_VIGIL_DESC_%d",
        "NH_VIGIL_OBJ",
        "None",
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">') + "\n"
        + _xml(4, '<Property name="Table" />') + "\n"
        + _xml(3, "</Property>"),
        scans,
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _monolith_mission() -> str:
    """Keel wants the monolith seen before the lattice files it."""
    scans = "\n".join([
        _xml(3, '<Property name="ScanEvents">'),
        _scan_event_xml(0, "SE_NH_MONO", "FindBuildingClass", "Monolith", "Proximity"),
        _xml(3, "</Property>"),
    ])
    stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_MONO" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(1, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_MONO_MSG" />'),
            _xml(7, '<Property name="Event" value="SE_NH_MONO" />'),
            _xml(7, '<Property name="Distance" value="40.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
        ])),
    ])
    return _mission_xml(
        "NH_MONO",
        "NH_MONO_TITLE_%d",
        "NH_MONO_SUB_%d",
        "NH_MONO_DESC_%d",
        "NH_MONO_OBJ",
        "None",
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">') + "\n"
        + _xml(4, '<Property name="Table" />') + "\n"
        + _xml(3, "</Property>"),
        scans,
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _scout_mission() -> str:
    """One lattice reader. The player can outlast it."""
    stages = "\n".join([
        _pirate_stage(0, 1, "NH_RECON"),
        _wait_stage(1, "40.000000", "NH_SCOUT_OBJ"),
    ])
    return _mission_xml(
        "NH_SCOUT",
        "NH_SCOUT_TITLE_%d",
        "NH_SCOUT_SUB_%d",
        "NH_SCOUT_DESC_%d",
        "NH_SCOUT_OBJ",
        "None",
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">') + "\n"
        + _xml(4, '<Property name="Table" />') + "\n"
        + _xml(3, "</Property>"),
        _xml(3, '<Property name="ScanEvents" />'),
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


def _ship_missions() -> tuple[str, str]:
    """After every warp the ship calls, meaner each time, then stays mean."""
    hang = _puzzle_option_xml(0, "NH_SHIP_HANG", "", [], "", False, True, True)
    pages = [
        _puzzle_entry_xml(f"NH_SHIP_D{n}", "NH_SHIP_WHO", f"NH_SHIP_X{n}", hang, n - 1)
        for n in range(1, 6)
    ]
    dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        *pages,
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    late_dialog = "\n".join([
        _xml(3, '<Property name="Dialog" value="GcAlienPuzzleTable">'),
        _xml(4, '<Property name="Table">'),
        _puzzle_entry_xml("NH_SHIP_D5", "NH_SHIP_WHO", "NH_SHIP_X5", hang, 0),
        _xml(4, "</Property>"),
        _xml(3, "</Property>"),
    ])
    empty_scans = _xml(3, '<Property name="ScanEvents" />')
    empty_rewards = _xml(3, '<Property name="Rewards" />')
    stages = []
    for n in range(1, 6):
        stages.append(_warp_stage(len(stages), "NH_SHIP_MSG"))
        stages.append(_hail_stage(len(stages), "NH_SHIP_MSG", f"NH_SHIP_D{n}", True, "Ship"))
    stages.append(_rearm_stage(len(stages), "NH_SHIP2", "Keep the ship mean"))
    first = _mission_xml(
        "NH_SHIP",
        "NH_SHIP_TITLE_%d",
        "NH_SHIP_SUB_%d",
        "NH_SHIP_DESC_%d",
        "NH_SHIP_OBJ",
        "AllModes",
        dialog,
        empty_scans,
        empty_rewards,
        "\n".join(stages),
    )
    late = _mission_xml(
        "NH_SHIP2",
        "NH_SHIP_TITLE_%d",
        "NH_SHIP_SUB_%d",
        "NH_SHIP_DESC_%d",
        "NH_SHIP_OBJ",
        "None",
        late_dialog,
        empty_scans,
        empty_rewards,
        "\n".join([
            _warp_stage(0, "NH_SHIP_MSG"),
            _hail_stage(1, "NH_SHIP_MSG", "NH_SHIP_D5", True, "Ship, still"),
            _rearm_stage(2, "NH_SHIP2", "The ship calls again"),
        ]),
    )
    return first, late


_CORVETTE_PARTS = (
    "Cockpit", "Hab", "Gear", "Gun", "Shield", "Hull", "Access",
    "Wing", "Engine", "Reactor", "Connector", "Decor", "Interior", "TractorBeam",
)


def _reward_item(index: int, reward_xml: str) -> str:
    return "\n".join([
        _xml(7, f'<Property name="List" value="GcRewardTableItem" _index="{index}">'),
        _xml(8, '<Property name="PercentageChance" value="100.000000" />'),
        _xml(8, '<Property name="LabelID" value="" />'),
        reward_xml,
        _xml(7, "</Property>"),
    ])


def _wrapped_reward(type_name: str, inner: str) -> str:
    return "\n".join([
        _xml(8, f'<Property name="Reward" value="{type_name}">'),
        _xml(9, f'<Property name="{type_name}">'),
        inner,
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
    ])


def _wyrm_join_entry() -> str:
    """Install the fuel-free heart and hand over two parts of every corvette kind."""
    items = [
        _reward_item(0, _wrapped_reward("GcRewardSpecificTech", "\n".join([
            _xml(10, f'<Property name="TechId" value="{WYRM_HEART}" />'),
            _xml(10, '<Property name="AutoPin" value="true" />'),
            _xml(10, '<Property name="Silent" value="false" />'),
            _xml(10, '<Property name="HideInSeasonRewards" value="true" />'),
        ]))),
        _reward_item(1, _wrapped_reward("GcRewardMultiSpecificTechRecipes", "\n".join([
            _xml(10, '<Property name="TechIds">'),
            _xml(11, f'<Property name="TechIds" value="{WYRM_HEART}" _index="0" />'),
            _xml(10, "</Property>"),
            _xml(10, f'<Property name="DisplayTechId" value="{WYRM_HEART}" />'),
            _xml(10, '<Property name="SetName" value="Wyrm heart" />'),
            _xml(10, '<Property name="Silent" value="true" />'),
        ]))),
    ]
    for offset, category in enumerate(_CORVETTE_PARTS):
        items.append(_reward_item(2 + offset, _wrapped_reward("GcRewardCorvetteProduct", "\n".join([
            _xml(10, '<Property name="EligibleCategories" value="GcCorvettePartCategory">'),
            _xml(11, f'<Property name="CorvettePartCategory" value="{category}" />'),
            _xml(10, "</Property>"),
            _xml(10, '<Property name="AmountMin" value="2" />'),
            _xml(10, '<Property name="AmountMax" value="2" />'),
            _xml(10, '<Property name="ForceSpecialMessage" value="false" />'),
        ]))))
    return _reward_entry(JOIN_REWARD, "\n".join(items))


def _merchant_board() -> str:
    return "\n".join([
        '\t\t\t<Property name="IsProceduralAllowed" value="true" />',
        '\t\t\t<Property name="IsRecurring" value="true" />',
        '\t\t\t<Property name="MissionBoardOptions">',
        '\t\t\t\t<Property name="Type" value="GcMissionType">',
        '\t\t\t\t\t<Property name="MissionType" value="LocalPredators" />',
        '\t\t\t\t</Property>',
        '\t\t\t\t<Property name="Difficulty" value="GcMissionDifficulty">',
        '\t\t\t\t\t<Property name="MissionDifficulty" value="Hard" />',
        '\t\t\t\t</Property>',
        '\t\t\t\t<Property name="MinRank" value="0" />',
        '\t\t\t\t<Property name="CloseMissionGiver" value="false" />',
        '\t\t\t\t<Property name="IsGuildShopMission" value="false" />',
        '\t\t\t\t<Property name="IsPlanetProcMission" value="true" />',
        '\t\t\t\t<Property name="IsMultiplayerEventMission" value="false" />',
        '\t\t\t\t<Property name="RewardPenaltyOnAbandon" value="" />',
        '\t\t\t\t<Property name="Faction">',
        '\t\t\t\t\t<Property name="Faction" value="GcMissionFaction" _index="0">',
        '\t\t\t\t\t\t<Property name="MissionFaction" value="TradeGuild" />',
        '\t\t\t\t\t</Property>',
        '\t\t\t\t</Property>',
        '\t\t\t\t<Property name="Weighting" value="100" />',
        '\t\t\t</Property>',
        "",
    ])


def _carcass_stage(idx: int) -> str:
    props = "\n".join([
        _xml(7, '<Property name="Message" value="NH_HUNT_MSG" />'),
        _xml(7, '<Property name="ConditionTest" value="GcMissionConditionTest">'),
        _xml(8, '<Property name="ConditionTest" value="AllTrue" />'),
        _xml(7, "</Property>"),
        _xml(7, '<Property name="Conditions">'),
        _xml(8, '<Property name="Conditions" value="GcMissionConditionHasProduct" _index="0">'),
        _xml(9, '<Property name="GcMissionConditionHasProduct">'),
        _xml(10, '<Property name="Default" value="GcDefaultMissionProductEnum">'),
        _xml(11, '<Property name="DefaultProductType" value="None" />'),
        _xml(10, "</Property>"),
        _xml(10, f'<Property name="Product" value="{DRAGON_BODY}" />'),
        _xml(10, '<Property name="Amount" value="1" />'),
        _xml(10, '<Property name="UseDefaultAmount" value="false" />'),
        _xml(10, '<Property name="MustBeImmediatelyAccessible" value="false" />'),
        _xml(9, "</Property>"),
        _xml(8, "</Property>"),
        _xml(7, "</Property>"),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForConditions", props)


def _kobold_mastery_stage(idx: int) -> str:
    """The wyrm considers the traveller only after every kobold word-group is known."""
    from null_horizon.kobolds import MASTERY, RACE
    conditions = []
    for index, category in enumerate(MASTERY):
        conditions.append("\n".join([
            _xml(8, f'<Property name="Conditions" value="GcMissionConditionWordCategoryKnown" _index="{index}">'),
            _xml(9, '<Property name="GcMissionConditionWordCategoryKnown">'),
            _xml(10, '<Property name="Category" value="GcWordCategoryTableEnum">'),
            _xml(11, f'<Property name="wordcategorytableEnum" value="{category}" />'),
            _xml(10, "</Property>"),
            _xml(10, '<Property name="Race" value="GcAlienRace">'),
            _xml(11, f'<Property name="AlienRace" value="{RACE}" />'),
            _xml(10, "</Property>"),
            _xml(9, "</Property>"),
            _xml(8, "</Property>"),
        ]))
    props = "\n".join([
        _xml(7, '<Property name="Message" value="NH_WYRM_LEARN" />'),
        _xml(7, '<Property name="ConditionTest" value="GcMissionConditionTest">'),
        _xml(8, '<Property name="ConditionTest" value="AllTrue" />'),
        _xml(7, "</Property>"),
        _xml(7, '<Property name="Conditions">'),
        "\n".join(conditions),
        _xml(7, "</Property>"),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForConditions", props)


def _dragon_missions() -> tuple[str, str]:
    """Merchant guild hunt, then one conversation with the void wyrm."""
    empty_dialog = '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">\n\t\t\t\t<Property name="Table" />\n\t\t\t</Property>'
    empty_rewards = '\t\t\t<Property name="Rewards" />'
    empty_scans = '\t\t\t<Property name="ScanEvents" />'
    hunt = _mission_xml(
        HUNT_MISSION,
        "NH_HUNT_TITLE_%d",
        "NH_HUNT_SUB_%d",
        "NH_HUNT_DESC_%d",
        "NH_HUNT_OBJ",
        "None",
        empty_dialog,
        empty_scans,
        empty_rewards,
        "\n".join([
            _carcass_stage(0),
            _stage_wrap(1, "GcMissionSequenceStartMission", "\n".join([
                _xml(7, '<Property name="Message" value="" />'),
                _xml(7, '<Property name="DebugText" value="The void wyrm answers" />'),
                _xml(7, f'<Property name="MissionID" value="{WYRM_MISSION}" />'),
                _xml(7, '<Property name="MakeCurrent" value="true" />'),
                _xml(7, '<Property name="Restart" value="false" />'),
                _xml(7, '<Property name="Forced" value="false" />'),
            ])),
        ]),
        extra=_merchant_board(),
    )
    hear = _puzzle_option_xml(0, "NH_WYRM_OPT_HEAR", "", [], "", False, False)
    stay = _puzzle_option_xml(1, "NH_WYRM_OPT_STAY", "", [], "", False, False, True)
    consider = _puzzle_option_xml(0, "NH_WYRM_OPT_JOIN", "", [JOIN_REWARD], "", False, True)
    dialog = "\n".join([
        '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">',
        '\t\t\t\t<Property name="Table">',
        _puzzle_entry_xml("NH_WYRM_DLG", "NH_WYRM_HAIL_TITLE", "NH_WYRM_HAIL_TEXT", "\n".join([hear, stay])),
        _puzzle_entry_xml("NH_WYRM_YES", "NH_WYRM_HAIL_TITLE", "NH_WYRM_CONSIDER", "\n".join([consider, stay]), 1),
        '\t\t\t\t</Property>',
        '\t\t\t</Property>',
    ])
    wyrm = _mission_xml(
        WYRM_MISSION,
        "NH_WYRM_TITLE_%d",
        "NH_WYRM_SUB_%d",
        "NH_WYRM_DESC_%d",
        "NH_WYRM_OBJ",
        "None",
        dialog,
        empty_scans,
        _rewards_block(_wyrm_join_entry(), _pulse_clear_entry()),
        "\n".join([
            _presence_stage(0, WYRM_ENCOUNTER),
            _hail_stage(1, "NH_WYRM_OBJ", "NH_WYRM_DLG", True, "Void wyrm", True),
            _kobold_mastery_stage(2),
            _presence_stage(3, WYRM_ENCOUNTER),
            _hail_stage(4, "NH_WYRM_LEARN", "NH_WYRM_YES", True, "Void wyrm", True),
            _clear_presence_stage(5),
        ]),
    )
    return hunt, wyrm


def build_modmissiontable_mxml() -> str:
    # Mission 1: NH_ACT1_AWAKEN ("Null Horizon: The Ultimatum") — ONLY mission active initially
    ult_main_opts = "\n".join([
        _puzzle_option_xml(0, "NH_ULT_OPT_ESCAPE", "", ["R_NH_ESCAPE"], "NH_ULT_ESC", True, False),
        _puzzle_option_xml(1, "NH_ULT_OPT_FIGHT", "", ["R_NH_FIGHT"], "NH_ULT_FGT", True, False),
    ])
    ult_esc_opts = _puzzle_option_xml(0, "ALL_REQUEST_LEAVE", "", [], "", False, True)
    ult_fgt_opts = _puzzle_option_xml(0, "ALL_REQUEST_LEAVE", "", [], "", False, True)
    m1_dialog = "\n".join([
        '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">',
        '\t\t\t\t<Property name="Table">',
        _puzzle_entry_xml("NH_ULT_DLG", "NH_ULT_TITLE", "NH_ULT_TEXT", ult_main_opts, 0),
        _puzzle_entry_xml("NH_ULT_ESC", "NH_ULT_TITLE", "NH_ULT_RES_ESCAPE", ult_esc_opts, 1),
        _puzzle_entry_xml("NH_ULT_FGT", "NH_ULT_TITLE", "NH_ULT_RES_FIGHT", ult_fgt_opts, 2),
        '\t\t\t\t</Property>',
        '\t\t\t</Property>',
    ])
    m1_rewards = '''\t\t\t<Property name="Rewards">
\t\t\t\t<Property name="Rewards" value="GcGenericRewardTableEntry" _id="R_NH_ESCAPE">
\t\t\t\t\t<Property name="Id" value="R_NH_ESCAPE" />
\t\t\t\t\t<Property name="List" value="GcRewardTableItemList">
\t\t\t\t\t\t<Property name="RewardChoice" value="GiveAll" />
\t\t\t\t\t\t<Property name="OverrideZeroSeed" value="false" />
\t\t\t\t\t\t<Property name="UseInventoryChoiceOverride" value="false" />
\t\t\t\t\t\t<Property name="IncrementStat" value="" />
\t\t\t\t\t\t<Property name="List">
\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="0">
\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMissionMessage">
\t\t\t\t\t\t\t\t\t<Property name="GcRewardMissionMessage">
\t\t\t\t\t\t\t\t\t\t<Property name="MessageID" value="NH_CHOSE_ESCAPE" />
\t\t\t\t\t\t\t\t\t\t<Property name="BroadcastInMultiplayer" value="false" />
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="1">
\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_ESCAPE" />
\t\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="true" />
\t\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />
\t\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="2">
\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_SWITCH" />
\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />
\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="3">
\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_PURSUE" />
\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />
\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="4">
\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardWantedLevel">
\t\t\t\t\t\t\t\t<Property name="GcRewardWantedLevel">
\t\t\t\t\t\t\t\t\t<Property name="Message" value="" />
\t\t\t\t\t\t\t\t\t<Property name="Level" value="1" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t</Property>
\t\t\t\t</Property>
\t\t\t\t</Property>
\t\t\t\t<Property name="Rewards" value="GcGenericRewardTableEntry" _id="R_NH_FIGHT">
\t\t\t\t\t<Property name="Id" value="R_NH_FIGHT" />
\t\t\t\t\t<Property name="List" value="GcRewardTableItemList">
\t\t\t\t\t\t<Property name="RewardChoice" value="GiveAll" />
\t\t\t\t\t\t<Property name="OverrideZeroSeed" value="false" />
\t\t\t\t\t\t<Property name="UseInventoryChoiceOverride" value="false" />
\t\t\t\t\t\t<Property name="IncrementStat" value="" />
\t\t\t\t\t\t<Property name="List">
\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="0">
\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMissionMessage">
\t\t\t\t\t\t\t\t\t<Property name="GcRewardMissionMessage">
\t\t\t\t\t\t\t\t\t\t<Property name="MessageID" value="NH_CHOSE_FIGHT" />
\t\t\t\t\t\t\t\t\t\t<Property name="BroadcastInMultiplayer" value="false" />
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="1">
\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t\t<Property name="LabelID" value="wanted" />
\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardWantedLevel">
\t\t\t\t\t\t\t\t\t<Property name="GcRewardWantedLevel">
\t\t\t\t\t\t\t\t\t\t<Property name="Message" value="" />
\t\t\t\t\t\t\t\t\t\t<Property name="Level" value="3" />
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="2">
\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_FIGHT" />
\t\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="true" />
\t\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />
\t\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="3">
\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_SWITCH" />
\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />
\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t</Property>
\t\t\t\t</Property>
\t\t\t\t</Property>
\t\t\t</Property>'''
    m1_stages = _stage_wrap(
        0,
        "GcMissionSequenceCommunicator",
        '''\t\t\t\t\t\t\t<Property name="Message" value="NH_ACT1_MSG_COMMS" />
\t\t\t\t\t\t\t<Property name="VRMessage" value="NH_ACT1_MSG_COMMS" />
\t\t\t\t\t\t\t<Property name="OptionalWaitMessage" value="" />
\t\t\t\t\t\t\t<Property name="OSDMessage" value="NH_ACT1_OSD_COMMS" />
\t\t\t\t\t\t\t<Property name="Comms" value="GcPlayerCommunicatorMessage">
\t\t\t\t\t\t\t\t<Property name="Dialog" value="NH_ULT_DLG" />
\t\t\t\t\t\t\t\t<Property name="ShowHologram" value="true" />
\t\t\t\t\t\t\t\t<Property name="CommunicatorType" value="HoloNoone" />
\t\t\t\t\t\t\t\t<Property name="RaceOverride" value="GcAlienRace">
\t\t\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t<Property name="ShipHUDOverride" value="HUD_INC_MYSTERY" />
\t\t\t\t\t\t\t\t<Property name="HailAudioOverride" value="GcAudioWwiseEvents">
\t\t\t\t\t\t\t\t\t<Property name="AkEvent" value="INVALID_EVENT" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t<Property name="AutoOpen" value="true" />
\t\t\t\t\t\t\t<Property name="UsePulseEncounterObjectAsAttachment" value="false" />
\t\t\t\t\t\t\t<Property name="MinTimeInSpaceBeforeCall" value="0.000000" />
\t\t\t\t\t\t\t<Property name="FormatDialogIDWithSeasonData" value="" />
\t\t\t\t\t\t\t<Property name="DebugText" value="Null Horizon Ultimatum" />''',
    )
    m1 = _mission_xml(
        "NH_ACT1_AWAKEN",
        "NH_ACT1_TITLE_%d",
        "NH_ACT1_SUB_%d",
        "NH_ACT1_DESC_%d",
        "NH_ACT1_OBJ",
        "AllModes",
        m1_dialog,
        '\t\t\t<Property name="ScanEvents" />',
        m1_rewards,
        m1_stages,
    )

    empty_dialog = '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">\n\t\t\t\t<Property name="Table" />\n\t\t\t</Property>'
    empty_rewards = '\t\t\t<Property name="Rewards" />'

    # Branch A: NH_GO_ESCAPE (Ghost Run)
    esc_se = "\n".join([
        '\t\t\t<Property name="ScanEvents">',
        _scan_event_xml(0, "SE_NH_SHELTER", "FindBuildingClass", "Shelter", "Proximity"),
        _scan_event_xml(1, "SE_NH_STATION", "SpaceStation", "None", "Proximity"),
        '\t\t\t</Property>',
    ])
    esc_stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceWaitForWarps", '\t\t\t\t\t\t\t<Property name="Message" value="NH_ESC_MSG_WARP" />\n\t\t\t\t\t\t\t<Property name="Amount" value="1" />'),
        _stage_wrap(1, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_SHELTER" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(2, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_ESC_MSG_SHELTER" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_SHELTER" />\n\t\t\t\t\t\t\t<Property name="Distance" value="25.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />\n\t\t\t\t\t\t\t<Property name="RequireInsideToEnd" value="true" />'),
        _stage_wrap(3, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_STATION" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(4, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_ESC_MSG_STATION" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_STATION" />\n\t\t\t\t\t\t\t<Property name="Distance" value="120.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(5, "GcMissionSequenceStartMission", '\t\t\t\t\t\t\t<Property name="Message" value="" />\n\t\t\t\t\t\t\t<Property name="DebugText" value="Muster the crew" />\n\t\t\t\t\t\t\t<Property name="MissionID" value="NH_EVAC" />\n\t\t\t\t\t\t\t<Property name="MakeCurrent" value="true" />\n\t\t\t\t\t\t\t<Property name="Restart" value="false" />\n\t\t\t\t\t\t\t<Property name="Forced" value="false" />'),
    ])
    m_esc = _mission_xml(
        "NH_GO_ESCAPE",
        "NH_ESC_TITLE_%d",
        "NH_ESC_SUB_%d",
        "NH_ESC_DESC_%d",
        "NH_ESC_OBJ",
        "None",
        empty_dialog,
        esc_se,
        empty_rewards,
        esc_stages,
    )

    # Branch B: NH_GO_FIGHT (Stand & Fight)
    fgt_se = '\t\t\t<Property name="ScanEvents">\n' + _scan_event_xml(0, "SE_NH_MONOLITH", "FindBuildingClass", "Monolith", "Interact") + '\n\t\t\t</Property>'
    fgt_stages = "\n".join([
        _stage_wrap(
            0,
            "GcMissionSequencePirates",
            '\t\t\t\t\t\t\t<Property name="PirateSpawnType" value="ProbeSuccess" />\n\t\t\t\t\t\t\t<Property name="NumSquads" value="1" />\n\t\t\t\t\t\t\t<Property name="AttackDefinition" value="NH_FLANK" />\n\t\t\t\t\t\t\t<Property name="RewardMessageOverride" value="" />\n\t\t\t\t\t\t\t<Property name="Silent" value="true" />\n\t\t\t\t\t\t\t<Property name="DistanceOverride" value="-1800.000000" />\n\t\t\t\t\t\t\t<Property name="ForceSpawn" value="true" />',
        ),
        _stage_wrap(
            1,
            "GcMissionSequenceWaitForConditions",
            '''\t\t\t\t\t\t\t<Property name="Message" value="NH_FGT_MSG_COMBAT" />
\t\t\t\t\t\t\t<Property name="ConditionTest" value="GcMissionConditionTest">
\t\t\t\t\t\t\t\t<Property name="ConditionTest" value="AllTrue" />
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t<Property name="Conditions">
\t\t\t\t\t\t\t\t<Property name="Conditions" value="GcMissionConditionWaitForPirates" _index="0">
\t\t\t\t\t\t\t\t\t<Property name="GcMissionConditionWaitForPirates">
\t\t\t\t\t\t\t\t\t\t<Property name="LivingPirates" value="0" />
\t\t\t\t\t\t\t\t\t\t<Property name="CountHostileTraders" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="CompleteOnlyInSpace" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="CareAboutAttackingPlayer" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="CheckAllFireteamMembers" value="false" />
\t\t\t\t\t\t\t\t\t\t<Property name="Test" value="TkEqualityEnum">
\t\t\t\t\t\t\t\t\t\t\t<Property name="EqualityEnum" value="Equal" />
\t\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>''',
        ),
        _stage_wrap(2, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_MONOLITH" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(3, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_FGT_MSG_MONO" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_MONOLITH" />\n\t\t\t\t\t\t\t<Property name="Distance" value="25.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(4, "GcMissionSequenceWaitForStat", '\t\t\t\t\t\t\t<Property name="Message" value="NH_FGT_MSG_BASE" />\n\t\t\t\t\t\t\t<Property name="Stat" value="PARTS_PLACED" />\n\t\t\t\t\t\t\t<Property name="StatGroup" value="GLOBAL_STATS" />\n\t\t\t\t\t\t\t<Property name="Amount" value="1" />\n\t\t\t\t\t\t\t<Property name="AmountMax" value="-1" />'),
        _stage_wrap(5, "GcMissionSequenceStartMission", '\t\t\t\t\t\t\t<Property name="Message" value="" />\n\t\t\t\t\t\t\t<Property name="DebugText" value="Subjugator strikes back" />\n\t\t\t\t\t\t\t<Property name="MissionID" value="NH_SWARM" />\n\t\t\t\t\t\t\t<Property name="MakeCurrent" value="true" />\n\t\t\t\t\t\t\t<Property name="Restart" value="false" />\n\t\t\t\t\t\t\t<Property name="Forced" value="false" />'),
    ])
    m_fgt = _mission_xml(
        "NH_GO_FIGHT",
        "NH_FGT_TITLE_%d",
        "NH_FGT_SUB_%d",
        "NH_FGT_DESC_%d",
        "NH_FGT_OBJ",
        "None",
        empty_dialog,
        fgt_se,
        empty_rewards,
        fgt_stages,
    )

    sw_opts = "\n".join([
        _puzzle_option_xml(0, "NH_SW_OPT_STAY", "", ["R_NH_QUIET"], "", False, True, True),
        _puzzle_option_xml(1, "NH_SW_OPT_ESC", "", ["R_NH_TO_ESC"], "NH_SW_ESC", False, False),
        _puzzle_option_xml(2, "NH_SW_OPT_FGT", "", ["R_NH_TO_FGT"], "NH_SW_FGT", False, False),
    ])
    sw_leave = _puzzle_option_xml(0, "NH_SW_CLOSE", "", ["R_NH_QUIET"], "", False, True, True)
    sw_dialog = "\n".join([
        '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">',
        '\t\t\t\t<Property name="Table">',
        _puzzle_entry_xml("NH_SW_DLG", "NH_SW_TITLE", "NH_SW_TEXT", sw_opts, 0),
        _puzzle_entry_xml("NH_SW_ESC", "NH_SW_TITLE", "NH_SW_RES_ESCAPE", sw_leave, 1),
        _puzzle_entry_xml("NH_SW_FGT", "NH_SW_TITLE", "NH_SW_RES_FIGHT", sw_leave, 2),
        '\t\t\t\t</Property>',
        '\t\t\t</Property>',
    ])
    sw_rewards = (
        '\t\t\t<Property name="Rewards">\n'
        '\t\t\t\t<Property name="Rewards" value="GcGenericRewardTableEntry" _id="R_NH_TO_ESC">\n'
        '\t\t\t\t\t<Property name="Id" value="R_NH_TO_ESC" />\n'
        '\t\t\t\t\t<Property name="List" value="GcRewardTableItemList">\n'
        '\t\t\t\t\t\t<Property name="RewardChoice" value="GiveAll" />\n'
        '\t\t\t\t\t\t<Property name="OverrideZeroSeed" value="false" />\n'
        '\t\t\t\t\t\t<Property name="UseInventoryChoiceOverride" value="false" />\n'
        '\t\t\t\t\t\t<Property name="IncrementStat" value="" />\n'
        '\t\t\t\t\t\t<Property name="List">\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="0">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_ESCAPE" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="true" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="1">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_FIGHT" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="2">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_SWARM" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="3">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_PURSUE" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="4">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardWantedLevel">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardWantedLevel">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Message" value="" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Level" value="1" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t</Property>\n'
        '\t\t\t\t</Property>\n'
        '\t\t\t\t<Property name="Rewards" value="GcGenericRewardTableEntry" _id="R_NH_TO_FGT">\n'
        '\t\t\t\t\t<Property name="Id" value="R_NH_TO_FGT" />\n'
        '\t\t\t\t\t<Property name="List" value="GcRewardTableItemList">\n'
        '\t\t\t\t\t\t<Property name="RewardChoice" value="GiveAll" />\n'
        '\t\t\t\t\t\t<Property name="OverrideZeroSeed" value="false" />\n'
        '\t\t\t\t\t\t<Property name="UseInventoryChoiceOverride" value="false" />\n'
        '\t\t\t\t\t\t<Property name="IncrementStat" value="" />\n'
        '\t\t\t\t\t\t<Property name="List">\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="0">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_FIGHT" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="true" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Restart" value="true" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="1">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_GO_ESCAPE" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="2">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_PURSUE" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="3">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardCompleteMission">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_EVAC" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="4">\n'
        '\t\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />\n'
        '\t\t\t\t\t\t\t\t<Property name="LabelID" value="" />\n'
        '\t\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardWantedLevel">\n'
        '\t\t\t\t\t\t\t\t\t<Property name="GcRewardWantedLevel">\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Message" value="" />\n'
        '\t\t\t\t\t\t\t\t\t\t<Property name="Level" value="3" />\n'
        '\t\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t\t</Property>\n'
        '\t\t\t\t\t</Property>\n'
        '\t\t\t\t</Property>\n'
        + _quiet_reward_entry() + '\n'
        '\t\t\t</Property>'
    )
    sw_stages = "\n".join([
        _stage_wrap(
            0,
            "GcMissionSequenceCommunicator",
            '\t\t\t\t\t\t\t<Property name="Message" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="VRMessage" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="OptionalWaitMessage" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="OSDMessage" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="Comms" value="GcPlayerCommunicatorMessage">\n'
            '\t\t\t\t\t\t\t\t<Property name="Dialog" value="NH_SW_DLG" />\n'
            '\t\t\t\t\t\t\t\t<Property name="ShowHologram" value="true" />\n'
            '\t\t\t\t\t\t\t\t<Property name="CommunicatorType" value="HoloNoone" />\n'
            '\t\t\t\t\t\t\t\t<Property name="RaceOverride" value="GcAlienRace">\n'
            '\t\t\t\t\t\t\t\t\t<Property name="AlienRace" value="None" />\n'
            '\t\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t\t<Property name="ShipHUDOverride" value="HUD_INC_MYSTERY" />\n'
            '\t\t\t\t\t\t\t\t<Property name="HailAudioOverride" value="GcAudioWwiseEvents">\n'
            '\t\t\t\t\t\t\t\t\t<Property name="AkEvent" value="INVALID_EVENT" />\n'
            '\t\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t</Property>\n'
            '\t\t\t\t\t\t\t<Property name="AutoOpen" value="false" />\n'
            '\t\t\t\t\t\t\t<Property name="UsePulseEncounterObjectAsAttachment" value="false" />\n'
            '\t\t\t\t\t\t\t<Property name="MinTimeInSpaceBeforeCall" value="0.000000" />\n'
            '\t\t\t\t\t\t\t<Property name="FormatDialogIDWithSeasonData" value="" />\n'
            '\t\t\t\t\t\t\t<Property name="DebugText" value="Change Protocol" />',
        ),
        _stage_wrap(1, "GcMissionSequenceWait", "\n".join([
            _xml(7, '<Property name="DebugText" value="Let the call close" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
            _xml(7, '<Property name="SuppressMessages" value="true" />'),
            _xml(7, '<Property name="MultiplyTimeBySeasonValue" value="false" />'),
        ])),
        _stage_wrap(2, "GcMissionSequenceStartMission", "\n".join([
            _xml(7, '<Property name="Message" value="" />'),
            _xml(7, '<Property name="DebugText" value="Arm the switch again" />'),
            _xml(7, '<Property name="MissionID" value="NH_SWITCH" />'),
            _xml(7, '<Property name="MakeCurrent" value="false" />'),
            _xml(7, '<Property name="Restart" value="true" />'),
            _xml(7, '<Property name="Forced" value="false" />'),
        ])),
    ])
    m_sw = _mission_xml(
        "NH_SWITCH", "NH_SW_TITLE_%d", "NH_SW_SUB_%d", "NH_SW_DESC_%d", "NH_SW_OBJ",
        "AllModes", sw_dialog, '\t\t\t<Property name="ScanEvents" />', sw_rewards, sw_stages,
    )
    fin_se = "\n".join([
        '\t\t\t<Property name="ScanEvents">',
        _scan_event_xml(0, "SE_NH_PORTAL", "FindBuildingClass", "Portal", "Proximity"),
        '\t\t\t</Property>',
    ])
    fin_stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceWaitForWarps", '\t\t\t\t\t\t\t<Property name="Message" value="NH_FIN_MSG_WARP" />\n\t\t\t\t\t\t\t<Property name="Amount" value="1" />'),
        _stage_wrap(1, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_PORTAL" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(2, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_FIN_MSG_GATE" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_PORTAL" />\n\t\t\t\t\t\t\t<Property name="Distance" value="40.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
    ])
    m_fin = _mission_xml(
        "NH_FINALE", "NH_FIN_TITLE_%d", "NH_FIN_SUB_%d", "NH_FIN_DESC_%d", "NH_FIN_OBJ",
        "None", empty_dialog, fin_se, empty_rewards, fin_stages,
    )
    site_se = "\n".join([
        '\t\t\t<Property name="ScanEvents">',
        _scan_event_xml(0, "SE_NH_WRECK", "FindBuildingClass", "CrashedFreighter", "Proximity"),
        _scan_event_xml(1, "SE_NH_RUIN", "FindBuildingClass", "Ruin", "Proximity"),
        _scan_event_xml(2, "SE_NH_SPIRE", "FindBuildingClass", "Observatory", "Proximity"),
        _scan_event_xml(3, "SE_NH_MAST", "FindBuildingClass", "RadioTower", "Proximity"),
        _scan_event_xml(4, "SE_NH_STONE", "FindBuildingClass", "Plaque", "Proximity"),
        _scan_event_xml(5, "SE_NH_TRADE", "FindBuildingClass", "LargeBuilding", "Proximity"),
        '\t\t\t</Property>',
    ])
    site_stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_WRECK" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(1, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_WRECK" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_WRECK" />\n\t\t\t\t\t\t\t<Property name="Distance" value="80.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(2, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_RUIN" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(3, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_RUIN" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_RUIN" />\n\t\t\t\t\t\t\t<Property name="Distance" value="40.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(4, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_SPIRE" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(5, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_SPIRE" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_SPIRE" />\n\t\t\t\t\t\t\t<Property name="Distance" value="40.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(6, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_MAST" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(7, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_MAST" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_MAST" />\n\t\t\t\t\t\t\t<Property name="Distance" value="40.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(8, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_STONE" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(9, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_STONE" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_STONE" />\n\t\t\t\t\t\t\t<Property name="Distance" value="40.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(10, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_TRADE" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(11, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_SITE_MSG_TRADE" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_TRADE" />\n\t\t\t\t\t\t\t<Property name="Distance" value="80.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
    ])
    m_sites = _mission_xml(
        "NH_SITES", "NH_SITE_TITLE_%d", "NH_SITE_SUB_%d", "NH_SITE_DESC_%d",         "NH_SITE_OBJ",
        "None", empty_dialog, site_se, empty_rewards, site_stages,
    )
    orbit_se = "\n".join([
        '\t\t\t<Property name="ScanEvents">',
        _scan_event_xml(0, "SE_NH_DOCK", "SpaceStation", "None", "Proximity"),
        _scan_event_xml(1, "SE_NH_HULL", "FindBuildingClass", "CrashedFreighter", "Proximity"),
        '\t\t\t</Property>',
    ])
    orbit_stages = "\n".join([
        _stage_wrap(0, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_DOCK" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(1, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_ORB_MSG_DOCK" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_DOCK" />\n\t\t\t\t\t\t\t<Property name="Distance" value="120.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
        _stage_wrap(2, "GcMissionSequenceStartScanEvent", '\t\t\t\t\t\t\t<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_HULL" />\n\t\t\t\t\t\t\t<Property name="Time" value="1.000000" />'),
        _stage_wrap(3, "GcMissionSequenceGetToScanEvent", '\t\t\t\t\t\t\t<Property name="Message" value="NH_ORB_MSG_HULL" />\n\t\t\t\t\t\t\t<Property name="Event" value="SE_NH_HULL" />\n\t\t\t\t\t\t\t<Property name="Distance" value="150.000000" />\n\t\t\t\t\t\t\t<Property name="EndEventWhenReached" value="true" />'),
    ])
    m_orbit = _mission_xml(
        "NH_ORBIT", "NH_ORB_TITLE_%d", "NH_ORB_SUB_%d", "NH_ORB_DESC_%d",         "NH_ORB_OBJ",
        "None", empty_dialog, orbit_se, empty_rewards, orbit_stages,
    )
    m_iris = _recruit_mission(
        "NH_NPC_IRIS", "NH_IRIS", ENCOUNTER_IRIS, "SE_NH_IRIS", "Ruin", "40.000000", "R_NH_EGG_IRIS",
        ("Iris", "Glasswing", "Butterfly", "Lush", "0.550000", 4811, 4812),
    )
    m_keel = _recruit_mission(
        "NH_NPC_KEEL", "NH_KEEL", ENCOUNTER_KEEL, "SE_NH_KEEL", "CrashedFreighter", "80.000000", "R_NH_EGG_KEEL",
        ("Keel", "Dock Skimmer", "Bird", "Lush", "1.000000", 7721, 7722),
    )
    m_vess = _recruit_mission(
        "NH_NPC_VESS", "NH_VESS", ENCOUNTER_VESS, "SE_NH_VESS", "Shelter", "25.000000", "R_NH_EGG_VESS",
        ("Vess", "Haven Crab", "Crab", "Lush", "1.400000", 9031, 9032),
        inside=True,
    )
    m_sable = _sable_mission()
    m_crew = _crew_mission()
    m_town = _town_mission()
    m_ledger = _ledger_mission()
    m_vigil = _vigil_mission()
    m_mono = _monolith_mission()
    m_scout = _scout_mission()
    m_pursue = _pursuit_mission()
    m_swarm = _swarm_mission()
    m_evac = _evac_mission()
    m_ship, m_ship_late = _ship_missions()
    missions = "\n".join([
        m1, m_sw, m_sites, m_orbit, m_iris, m_keel, m_vess, m_sable,
        m_crew, m_town, m_ledger, m_vigil, m_mono, m_scout,
        m_esc, m_fgt, m_pursue, m_swarm, m_evac, m_fin,
        m_ship, m_ship_late,
    ])
    return _mission_document(missions)


def build_dragon_mission_mxml() -> str:
    """Hunt a dragon and the void wyrm. These missions belong to dragons are cool."""
    hunt, wyrm = _dragon_missions()
    return _mission_document("\n".join((hunt, wyrm)))


def _missions_body(document: str) -> str:
    start = document.index('\t<Property name="Missions">\n') + len('\t<Property name="Missions">\n')
    end = document.rindex("\t</Property>\n</Data>")
    return document[start:end].strip("\n")


def build_shared_loctable_mxml() -> str:
    """One text file for both mod folders. The game keeps a single localisation table."""
    return _loc_table((*LOC_ENTRIES, *DRAGON_LOC_ENTRIES, *KOBOLD_LOC_ENTRIES))


def build_shared_mission_mxml() -> str:
    """One mission file for both mod folders. The game keeps a single mission table."""
    story = _missions_body(build_modmissiontable_mxml())
    dragons = _missions_body(build_dragon_mission_mxml())
    return _mission_document(f"{story}\n{dragons}")


def _mission_document(missions: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<Data template="cGcMissionTable">\n'
        '\t<Property name="Missions">\n'
        f"{missions}\n"
        "\t</Property>\n"
        "</Data>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Output mod folder (e.g. GAMEDATA/MODS/NullHorizon)")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "LOCTABLE.MXML").write_text(build_shared_loctable_mxml(), encoding="utf-8")
    write_scenes(out)
    m_dir = out / "METADATA" / "SIMULATION" / "MISSIONS" / "TABLES"
    m_dir.mkdir(parents=True, exist_ok=True)
    (m_dir / "MODMISSIONTABLE.MXML").write_text(build_shared_mission_mxml(), encoding="utf-8")
    print(f"[NullHorizon] Generated the shared text and mission table under {out}")


if __name__ == "__main__":
    main()
