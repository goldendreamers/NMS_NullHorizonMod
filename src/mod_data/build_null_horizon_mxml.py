"""Builds Null Horizon MXML mod data files (LOCTABLE.MXML & MODMISSIONTABLE.MXML).

Targets No Man's Sky Worlds-era (build 26924890 / MBINCompiler 7.15+) loose mod layout:
  GAMEDATA/MODS/NullHorizon/
    LOCTABLE.MXML
    METADATA/SIMULATION/MISSIONS/TABLES/MODMISSIONTABLE.MBIN (compiled via MBINCompiler)
"""

from __future__ import annotations

import argparse
from pathlib import Path
from xml.sax.saxutils import escape


LOC_ENTRIES: list[tuple[str, str]] = [
    # Initial Single Mission: The Ultimatum (only Null Horizon mission active on start)
    ("NH_ACT1_TITLE_1", "Null Horizon: The Ultimatum"),
    ("NH_ACT1_SUB_1", "Subjugator Triangulation Inbound"),
    (
        "NH_ACT1_DESC_1",
        "Encrypted Null Horizon telemetry locks onto your analog suit. Launch into space in your Starship to answer your Holo-Communicator and choose whether to Escape & Keep Running or Stay & Fight.",
    ),
    ("NH_ACT1_OBJ", "ACT I // Answer Null Horizon Hail"),
    ("NH_ACT1_MSG_COMMS", "Launch into Space in your Starship to answer the Null Horizon Ultimatum [X]"),
    ("NH_ACT1_OSD_COMMS", "INCOMING NULL HORIZON INTERCEPT"),
    # Branch Choice Dialog (GcAlienPuzzleTable inside NH_ACT1_AWAKEN)
    ("NH_ULT_TITLE", "NULL HORIZON // TRANSMISSION INTERCEPT"),
    (
        "NH_ULT_TEXT",
        "Static tears open across your cockpit console. Subjugator hunter-killers are triangulation-locking your sector. Two survival protocols remain—make your call:",
    ),
    ("NH_ULT_OPT_ESCAPE", "Keep Running — Cut transponder power and escape the system"),
    ("NH_ULT_OPT_FIGHT", "Stay & Fight — Jam the lattice and engage incoming Subjugators"),
    (
        "NH_ULT_RES_ESCAPE",
        "Signal masked. Ghost Run coordinates uploaded—warp to a neighboring star system and disappear into the frontier.",
    ),
    (
        "NH_ULT_RES_FIGHT",
        "Lattice jammed! Subjugator raiders are dropping on your signature—destroy the squadron and seize an Ancient Monolith.",
    ),
    # Branch A: Ghost Run (Escape & Keep Running)
    ("NH_ESC_TITLE_1", "Null Horizon: Ghost Run"),
    ("NH_ESC_SUB_1", "Running Dark Across the Frontier"),
    (
        "NH_ESC_DESC_1",
        "You chose to run. Hunters still come, one at a time, with a long null interval between them. Mask your wake, dock, then leave with Iris, Keel, and Vess for a new star system. The crew calls that system a quiet star.",
    ),
    ("NH_ESC_OBJ", "GHOST RUN // Escape Subjugator Dragnet"),
    ("NH_ESC_MSG_WARP", "Open the Galaxy Map in space and warp to a neighboring star system"),
    ("NH_ESC_MSG_SHELTER", "Locate and reach a planetary Shelter to scrub residual tracking static"),
    ("NH_ESC_MSG_STATION", "Dock inside the system Space Station to go completely dark"),
    # Branch B: Stand & Fight (Stay & Fight)
    ("NH_FGT_TITLE_1", "Null Horizon: Stand & Fight"),
    ("NH_FGT_SUB_1", "Breaking the Subjugator Lattice"),
    (
        "NH_FGT_DESC_1",
        "You chose to stay and fight. Destroy the first hunter squadron, break a monolith cipher, and plant a haven. The lattice then strikes back in heavier waves. Destroy every ship in a wave before the next one comes.",
    ),
    ("NH_FGT_OBJ", "STAND & FIGHT // Clear Raiders & Hold Sector"),
    ("NH_FGT_MSG_COMBAT", "Destroy the pursuing Subjugator raiders in space combat"),
    ("NH_FGT_MSG_MONO", "Locate and commune with an Ancient Monolith to break the lattice cipher"),
    ("NH_FGT_MSG_BASE", "Construct a Base Computer or habitat part to anchor a Haven relay"),
    ("NH_SWARM_TITLE_1", "Null Horizon: Lattice Counterattack"),
    ("NH_SWARM_SUB_1", "The Subjugator strikes back"),
    (
        "NH_SWARM_DESC_1",
        "The lattice answers the haven. Four waves come in order: flankers, a gunship wing, a harvester, then the swarm. Destroy every ship in a wave before the next one arrives.",
    ),
    ("NH_SWARM_OBJ", "COUNTERATTACK // Destroy the wave"),
    ("NH_SUBJ_MSG", "Answer the Subjugator. The only way on is to fight it."),
    ("NH_SUBJ_TITLE", "SUBJUGATOR LATTICE"),
    ("NH_SUBJ_TEXT", "You planted a haven on my sweep. I do not hate you. I index you. Recon is gone. I am coming back, heavier each time."),
    ("NH_SUBJ_OPT", "Fight the lattice back"),
    ("NH_SWARM_MSG_T2", "Wave 2: destroy the flanker wing"),
    ("NH_SWARM_MSG_T3", "Wave 3: destroy the heavy gunship wing"),
    ("NH_SWARM_MSG_T4", "Wave 4: destroy the harvester"),
    ("NH_SWARM_MSG_T5", "Wave 5: destroy the Subjugator swarm"),
    ("NH_PURSUE_TITLE_1", "Null Horizon: Slow Sweep"),
    ("NH_PURSUE_SUB_1", "It still comes"),
    (
        "NH_PURSUE_DESC_1",
        "Running does not stop the lattice. Sable calls the gap a borrowed quiet. One hunter, then a null interval, then another. Three hunters. They are slower than a fight.",
    ),
    ("NH_PURSUE_OBJ", "SLOW SWEEP // Outlast the null interval"),
    ("NH_PURSUE_MSG_1", "Null interval. The first hunter is still catching up."),
    ("NH_PURSUE_MSG_2", "Null interval. One hunter is not the whole lattice. The next is already late."),
    ("NH_PURSUE_MSG_3", "Null interval. This is the last hunter until the crew musters."),
    ("NH_EVAC_TITLE_1", "Null Horizon: Quiet Star"),
    ("NH_EVAC_SUB_1", "Leave with the crew"),
    (
        "NH_EVAC_DESC_1",
        "Sable stamps the manifest and will not write the star's name. Iris, Keel, and Vess board at the muster buoy, a radio mast. Then you warp, with one hunter still late.",
    ),
    ("NH_EVAC_OBJ", "QUIET STAR // Warp out with the crew"),
    ("NH_EVAC_MSG", "Answer the crew. All three leave with you."),
    ("NH_EVAC_IRIS_TITLE", "IRIS // ABOARD"),
    ("NH_EVAC_IRIS_TEXT", "Iris. The caches can burn. I cannot. I am aboard."),
    ("NH_EVAC_KEEL_OPT", "Bring Keel aboard"),
    ("NH_EVAC_KEEL_TITLE", "KEEL // ABOARD"),
    ("NH_EVAC_KEEL_TEXT", "Keel. I left the dock dark. If the lattice follows, it follows slow."),
    ("NH_EVAC_VESS_OPT", "Bring Vess aboard"),
    ("NH_EVAC_VESS_TITLE", "VESS // ABOARD"),
    ("NH_EVAC_VESS_TEXT", "Vess. The haven is empty. Three of us, one hull. Find us a quiet star."),
    ("NH_EVAC_WARP_OPT", "Warp out with the crew"),
    ("NH_EVAC_MSG_WARP", "Warp to a new star system with Iris, Keel, and Vess aboard"),
    ("NH_EVAC_SABLE_TITLE", "SABLE // MANIFEST"),
    ("NH_EVAC_SABLE_TEXT", "Three names. One hull. I will not write the star. Ask your contact what the crew calls it. I will only write that you left."),
    ("NH_EVAC_IRIS_OPT", "Call Iris aboard"),
    ("NH_EVAC_MSG_BUOY", "Reach the radio mast. Sable calls it the muster buoy."),
    ("NH_SABLE_TITLE_1", "Null Horizon: Sable"),
    ("NH_SABLE_SUB_1", "Clerk of the margin"),
    (
        "NH_SABLE_DESC_1",
        "Sable keeps a paper margin the lattice cannot index. Open her hail when you want to know how you are filed. She will not draw a route.",
    ),
    ("NH_SABLE_OBJ", "MARGIN // Hear the clerk"),
    ("NH_SABLE_MSG", "Answer Sable, clerk of the margin"),
    ("NH_SABLE_TITLE", "SABLE // THE MARGIN"),
    ("NH_SABLE_TEXT", "Sable. I do not work for the lattice, and I do not fly your ship. I file the people it has not named. You are in the margin. That is a kindness and a warning."),
    ("NH_BORROW_MSG", "Sable is on the margin frequency."),
    ("NH_BORROW_TITLE", "SABLE // BORROWED QUIET"),
    ("NH_BORROW_TEXT", "The quiet you are standing in is borrowed. Spend it. A hunter is already late, which is not the same as gone."),
    ("NH_BORROW_OPT", "Spend the quiet"),
    ("NH_LAT2_MSG", "The lattice is rewriting your file."),
    ("NH_LAT2_TITLE", "SUBJUGATOR // REFILED"),
    ("NH_LAT2_TEXT", "Flankers are gone. I have refiled you. You are no longer a rumor."),
    ("NH_LAT2_OPT", "Stay unlisted"),
    ("NH_LAT3_MSG", "The lattice is rewriting your file again."),
    ("NH_LAT3_TITLE", "SUBJUGATOR // COST"),
    ("NH_LAT3_TEXT", "The gunships are scrap. You are costing me. I have no column for that."),
    ("NH_LAT3_OPT", "Stay unlisted"),
    ("NH_LAT4_MSG", "The lattice has lost the page."),
    ("NH_LAT4_TITLE", "SUBJUGATOR // UNLISTED"),
    ("NH_LAT4_TEXT", "The harvester is quiet. You are not in the index. I dislike that."),
    ("NH_LAT4_OPT", "Stay unlisted"),
    # Shared Survey Prompt Hints
    ("NH_SURVEY_OSD", "SUBJUGATOR SIGNAL DETECTED"),
    ("NH_SURVEY_HUD", "Null Horizon Signal Sweep"),
    ("NH_SW_TITLE_1", "Null Horizon: Change Protocol"),
    ("NH_SW_SUB_1", "The choice stays open"),
    (
        "NH_SW_DESC_1",
        "Open this whenever you want to stop running and fight, or stop fighting and run. The quest you pick replaces the one you are on, and the quest you leave is cleared from the log.",
    ),
    ("NH_SW_OBJ", "CHANGE PROTOCOL // Pick the other path"),
    ("NH_SW_MSG", "Answer the communicator to change between Ghost Run and Stand & Fight"),
    ("NH_SW_TITLE", "NULL HORIZON // CHANGE PROTOCOL"),
    ("NH_SW_TEXT", "Your last choice is not a lock. Keep the protocol you have, or take the other one now."),
    ("NH_SW_OPT_STAY", "Keep my current protocol"),
    ("NH_SW_OPT_ESC", "Change to Ghost Run — keep running"),
    ("NH_SW_OPT_FGT", "Change to Stand & Fight"),
    ("NH_SW_RES_ESCAPE", "Ghost Run is live. Put distance between you and the sweep."),
    ("NH_SW_RES_FIGHT", "Stand & Fight is live. Hold the sector."),
    ("NH_FIN_TITLE_1", "Null Horizon: Sanctuary Gate"),
    ("NH_FIN_SUB_1", "Beyond the sweep"),
    (
        "NH_FIN_DESC_1",
        "Running and fighting both end here. Warp onward and reach a planetary Portal. That portal is the sanctuary gate.",
    ),
    ("NH_FIN_OBJ", "SANCTUARY // Reach the gate"),
    ("NH_FIN_MSG_WARP", "Warp to another star system"),
    ("NH_FIN_MSG_GATE", "Reach the planetary Portal. That is the sanctuary gate."),
    ("NH_SITE_TITLE_1", "Null Horizon: Field Structures"),
    ("NH_SITE_SUB_1", "Marks on the frontier"),
    (
        "NH_SITE_DESC_1",
        "Structures are marked on this frontier: a Subjugator wreck, an analog cache, a listening spire, a radio mast, a boundary stone, and a trade spur.",
    ),
    ("NH_SITE_OBJ", "STRUCTURES // Visit the marked sites"),
    ("NH_SITE_MSG_WRECK", "Reach the crashed freighter. It is a Subjugator wreck."),
    ("NH_SITE_MSG_RUIN", "Reach the ruin. It is an analog cache."),
    ("NH_SITE_MSG_SPIRE", "Reach the observatory. It is a listening spire."),
    ("NH_SITE_MSG_MAST", "Reach the radio mast. It is still listening."),
    ("NH_SITE_MSG_STONE", "Reach the plaque. It is a boundary stone."),
    ("NH_SITE_MSG_TRADE", "Reach the large frontier building. The crew calls it a trade spur."),
    ("NH_ORB_TITLE_1", "Null Horizon: Orbital Marks"),
    ("NH_ORB_SUB_1", "Structures off the ground"),
    ("NH_ORB_DESC_1", "Two marks sit off the ground: the system's orbital dock, and a derelict hull."),
    ("NH_ORB_OBJ", "ORBIT // Visit the marked hulls"),
    ("NH_ORB_MSG_DOCK", "Dock at the space station. It is the orbital dock."),
    ("NH_ORB_MSG_HULL", "Reach the derelict freighter. It is a dead hull."),
    ("NH_IRIS_TITLE_1", "Null Horizon: Iris"),
    ("NH_IRIS_SUB_1", "Archivist of the caches"),
    ("NH_IRIS_DESC_1", "Iris keeps the analog caches and boundary stones. Open her hail when you want the ground archives, not a route."),
    ("NH_IRIS_OBJ", "IRIS // Hear the archivist"),
    ("NH_IRIS_MSG", "Answer Iris, archivist of the caches"),
    ("NH_IRIS_TITLE", "NULL HORIZON // IRIS"),
    ("NH_IRIS_TEXT", "Iris here. The stones and caches remember what the sweep tries to erase. I will not draw you a path."),
    ("NH_KEEL_TITLE_1", "Null Horizon: Keel"),
    ("NH_KEEL_SUB_1", "Pilot of the dark docks"),
    ("NH_KEEL_DESC_1", "Keel watches stations and derelict hulls. Open this hail when you want an orbital bearing."),
    ("NH_KEEL_OBJ", "KEEL // Hear the pilot"),
    ("NH_KEEL_MSG", "Answer Keel, pilot of the dark docks"),
    ("NH_KEEL_TITLE", "NULL HORIZON // KEEL"),
    ("NH_KEEL_TEXT", "Keel. If it floats and nobody claims it, I have seen it. Orbit is a rumor, not a corridor."),
    ("NH_VESS_TITLE_1", "Null Horizon: Vess"),
    ("NH_VESS_SUB_1", "Warden of the havens"),
    ("NH_VESS_DESC_1", "Vess keeps shelters and the decision to hold or run. Open this hail when the sector itself is the question."),
    ("NH_VESS_OBJ", "VESS // Hear the warden"),
    ("NH_VESS_MSG", "Answer Vess, warden of the havens"),
    ("NH_VESS_TITLE", "NULL HORIZON // VESS"),
    ("NH_VESS_TEXT", "Vess. A haven is a place you can leave. Hold it or abandon it. I will not choose for you."),
]



def build_loctable_mxml() -> str:
    rows: list[str] = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkLocalisationTable">',
        '\t<Property name="Table">',
    ]
    for loc_id, text in LOC_ENTRIES:
        e_id = escape(loc_id)
        e_txt = escape(text)
        rows.extend([
            f'\t\t<Property name="Table" value="TkLocalisationEntry" _id="{e_id}">',
            f'\t\t\t<Property name="Id" value="{e_id}" />',
            f'\t\t\t<Property name="English" value="{e_txt}" />',
            f'\t\t\t<Property name="USEnglish" value="{e_txt}" />',
            '\t\t</Property>',
        ])
    rows.extend(['\t</Property>', '</Data>'])
    return "\n".join(rows) + "\n"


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
\t\t\t\t\t\t\t\t<Property name="SelectedOnBackOut" value="false" />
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
{dialog_xml}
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



def _contact_mission(mission_id: str, prefix: str, rewards_xml: str) -> str:
    """One holo contact. The player opens the hail from the log. It does not pop by itself."""
    leave = _puzzle_option_xml(0, "ALL_REQUEST_LEAVE", "", [], "", False, True)
    dialog_id = prefix + "_DLG"
    dialog = "\n".join([
        '\t\t\t<Property name="Dialog" value="GcAlienPuzzleTable">',
        '\t\t\t\t<Property name="Table">',
        _puzzle_entry_xml(dialog_id, prefix + "_TITLE", prefix + "_TEXT", leave, 0),
        '\t\t\t\t</Property>',
        '\t\t\t</Property>',
    ])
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


def _pirate_stage(idx: int, squads: int) -> str:
    props = "\n".join([
        _xml(7, '<Property name="PirateSpawnType" value="ProbeSuccess" />'),
        _xml(7, f'<Property name="NumSquads" value="{squads}" />'),
        _xml(7, '<Property name="AttackDefinition" value="PIRATE" />'),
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


def _hail_stage(idx: int, message: str, dialog_id: str, auto_open: bool, debug: str) -> str:
    auto = "true" if auto_open else "false"
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, f'<Property name="VRMessage" value="{message}" />'),
        _xml(7, '<Property name="OptionalWaitMessage" value="" />'),
        _xml(7, '<Property name="OSDMessage" value="NH_ACT1_OSD_COMMS" />'),
        _xml(7, '<Property name="Comms" value="GcPlayerCommunicatorMessage">'),
        _xml(8, f'<Property name="Dialog" value="{dialog_id}" />'),
        _xml(8, '<Property name="ShowHologram" value="true" />'),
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
        _xml(7, '<Property name="UsePulseEncounterObjectAsAttachment" value="false" />'),
        _xml(7, '<Property name="MinTimeInSpaceBeforeCall" value="0.000000" />'),
        _xml(7, '<Property name="FormatDialogIDWithSeasonData" value="" />'),
        _xml(7, f'<Property name="DebugText" value="{debug}" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceCommunicator", props)


def _warp_stage(idx: int, message: str) -> str:
    props = "\n".join([
        _xml(7, f'<Property name="Message" value="{message}" />'),
        _xml(7, '<Property name="Amount" value="1" />'),
    ])
    return _stage_wrap(idx, "GcMissionSequenceWaitForWarps", props)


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
        _pirate_stage(2, 1),
        _wait_stage(3, "120.000000", "NH_PURSUE_MSG_2"),
        _pirate_stage(4, 1),
        _wait_stage(5, "180.000000", "NH_PURSUE_MSG_3"),
        _pirate_stage(6, 1),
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
        _pirate_stage(1, 2),
        _destroy_wave_stage(2, "NH_SWARM_MSG_T2"),
        _hail_stage(3, "NH_LAT2_MSG", "NH_LAT2_DLG", True, "Refile"),
        _pirate_stage(4, 3),
        _destroy_wave_stage(5, "NH_SWARM_MSG_T3"),
        _hail_stage(6, "NH_LAT3_MSG", "NH_LAT3_DLG", True, "Refile"),
        _pirate_stage(7, 3),
        _destroy_wave_stage(8, "NH_SWARM_MSG_T4"),
        _hail_stage(9, "NH_LAT4_MSG", "NH_LAT4_DLG", True, "Refile"),
        _pirate_stage(10, 4),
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
        _hail_stage(0, "NH_EVAC_MSG", "NH_EVAC_DLG", True, "Crew muster"),
        _stage_wrap(1, "GcMissionSequenceStartScanEvent", "\n".join([
            _xml(7, '<Property name="Table" value="GcScanEventTableType"><Property name="ScanTable" value="Tutorial" /></Property>'),
            _xml(7, '<Property name="Event" value="SE_NH_MUSTER" />'),
            _xml(7, '<Property name="Time" value="1.000000" />'),
        ])),
        _stage_wrap(2, "GcMissionSequenceGetToScanEvent", "\n".join([
            _xml(7, '<Property name="Message" value="NH_EVAC_MSG_BUOY" />'),
            _xml(7, '<Property name="Event" value="SE_NH_MUSTER" />'),
            _xml(7, '<Property name="Distance" value="40.000000" />'),
            _xml(7, '<Property name="EndEventWhenReached" value="true" />'),
        ])),
        _pirate_stage(3, 1),
        _warp_stage(4, "NH_EVAC_MSG_WARP"),
        _chain_stage(5, "NH_FINALE", "Quiet star gate"),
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
        _xml(3, '<Property name="Rewards" />'),
        stages,
    )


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
\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_SITES" />
\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="Restart" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="FailRewardIfMissionActive" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="AlreadyActiveFailureMessage" value="" />
\t\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t\t</Property>
\t\t\t\t\t\t</Property>
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="4">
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
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="5">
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
\t\t\t\t\t\t<Property name="List" value="GcRewardTableItem" _index="4">
\t\t\t\t\t\t\t<Property name="PercentageChance" value="100.000000" />
\t\t\t\t\t\t\t<Property name="LabelID" value="" />
\t\t\t\t\t\t\t<Property name="Reward" value="GcRewardMission">
\t\t\t\t\t\t\t\t<Property name="GcRewardMission">
\t\t\t\t\t\t\t\t\t<Property name="Mission" value="NH_SITES" />
\t\t\t\t\t\t\t\t\t<Property name="SetAsSelected" value="false" />
\t\t\t\t\t\t\t\t\t<Property name="Restart" value="false" />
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
            '\t\t\t\t\t\t\t<Property name="PirateSpawnType" value="ProbeSuccess" />\n\t\t\t\t\t\t\t<Property name="NumSquads" value="1" />\n\t\t\t\t\t\t\t<Property name="AttackDefinition" value="PIRATE" />\n\t\t\t\t\t\t\t<Property name="RewardMessageOverride" value="" />\n\t\t\t\t\t\t\t<Property name="Silent" value="true" />\n\t\t\t\t\t\t\t<Property name="DistanceOverride" value="-1800.000000" />\n\t\t\t\t\t\t\t<Property name="ForceSpawn" value="true" />',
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
        _puzzle_option_xml(0, "NH_SW_OPT_STAY", "", [], "", False, True),
        _puzzle_option_xml(1, "NH_SW_OPT_ESC", "", ["R_NH_TO_ESC"], "NH_SW_ESC", False, False),
        _puzzle_option_xml(2, "NH_SW_OPT_FGT", "", ["R_NH_TO_FGT"], "NH_SW_FGT", False, False),
    ])
    sw_leave = _puzzle_option_xml(0, "ALL_REQUEST_LEAVE", "", [], "", False, True)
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
        '\t\t\t</Property>'
    )
    sw_stages = _stage_wrap(
        0,
        "GcMissionSequenceCommunicator",
        '\t\t\t\t\t\t\t<Property name="Message" value="NH_SW_MSG" />\n'
        '\t\t\t\t\t\t\t<Property name="VRMessage" value="NH_SW_MSG" />\n'
        '\t\t\t\t\t\t\t<Property name="OptionalWaitMessage" value="" />\n'
        '\t\t\t\t\t\t\t<Property name="OSDMessage" value="NH_ACT1_OSD_COMMS" />\n'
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
    )
    m_sw = _mission_xml(
        "NH_SWITCH", "NH_SW_TITLE_%d", "NH_SW_SUB_%d", "NH_SW_DESC_%d", "NH_SW_OBJ",
        "AllModes", sw_dialog, '\t\t\t<Property name="ScanEvents" />', sw_rewards, sw_stages,
        restart_on_completion=True,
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
        "NH_SITES", "NH_SITE_TITLE_%d", "NH_SITE_SUB_%d", "NH_SITE_DESC_%d", "NH_SITE_OBJ",
        "AllModes", empty_dialog, site_se, empty_rewards, site_stages,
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
        "NH_ORBIT", "NH_ORB_TITLE_%d", "NH_ORB_SUB_%d", "NH_ORB_DESC_%d", "NH_ORB_OBJ",
        "AllModes", empty_dialog, orbit_se, empty_rewards, orbit_stages,
    )
    m_iris = _contact_mission("NH_NPC_IRIS", "NH_IRIS", empty_rewards)
    m_keel = _contact_mission("NH_NPC_KEEL", "NH_KEEL", empty_rewards)
    m_vess = _contact_mission("NH_NPC_VESS", "NH_VESS", empty_rewards)
    m_sable = _contact_mission("NH_SABLE", "NH_SABLE", empty_rewards)
    m_pursue = _pursuit_mission()
    m_swarm = _swarm_mission()
    m_evac = _evac_mission()
    missions = "\n".join([m1, m_sw, m_sites, m_orbit, m_iris, m_keel, m_vess, m_sable, m_esc, m_fgt, m_pursue, m_swarm, m_evac, m_fin])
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
    (out / "LOCTABLE.MXML").write_text(build_loctable_mxml(), encoding="utf-8")
    m_dir = out / "METADATA" / "SIMULATION" / "MISSIONS" / "TABLES"
    m_dir.mkdir(parents=True, exist_ok=True)
    (m_dir / "MODMISSIONTABLE.MXML").write_text(build_modmissiontable_mxml(), encoding="utf-8")
    print(f"[NullHorizon] Generated LOCTABLE.MXML and branching MODMISSIONTABLE.MXML under {out}")


if __name__ == "__main__":
    main()
