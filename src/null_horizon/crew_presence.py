"""Animals that stand in a hail for the whole conversation.

No Man's Sky shows one attached object for an entire communicator call.
A hail with one speaker uses that animal. A hail where more than one of
Iris, Keel, or Vess speaks uses one scene that already holds every speaker.
"""

from __future__ import annotations

from pathlib import Path

ENCOUNTER_IRIS = "NH_VIS_IRIS"
ENCOUNTER_KEEL = "NH_VIS_KEEL"
ENCOUNTER_VESS = "NH_VIS_VESS"
ENCOUNTER_CREW = "NH_VIS_CREW"
ENCOUNTER_TOWN = "NH_VIS_TOWN"

SCENE_ROOT = "MODELS/PLANETS/CREATURES/NULLHORIZON"
IRIS_SCENE = f"{SCENE_ROOT}/IRIS.SCENE.MBIN"
KEEL_SCENE = f"{SCENE_ROOT}/KEEL.SCENE.MBIN"
VESS_SCENE = f"{SCENE_ROOT}/VESS.SCENE.MBIN"
CREW_SCENE = f"{SCENE_ROOT}/CREW.SCENE.MBIN"
TOWN_SCENE = f"{SCENE_ROOT}/TOWN.SCENE.MBIN"

_BUTTERFLY = r"MODELS\PLANETS\CREATURES\BUTTERFLYRIG\BUTTERFLY.SCENE.MBIN"
_BIRD = r"MODELS\PLANETS\CREATURES\SMALLBIRD\BIRD.SCENE.MBIN"
_CRAB = r"MODELS\PLANETS\CREATURES\SPIDERRIG\HERMITCRAB.SCENE.MBIN"


def _transform(x: str, y: str, z: str, scale: str) -> str:
    return "\n".join([
        '\t\t<Property name="Transform" value="TkTransformData">',
        f'\t\t\t<Property name="TransX" value="{x}" />',
        f'\t\t\t<Property name="TransY" value="{y}" />',
        f'\t\t\t<Property name="TransZ" value="{z}" />',
        '\t\t\t<Property name="RotX" value="0.000000" />',
        '\t\t\t<Property name="RotY" value="0.000000" />',
        '\t\t\t<Property name="RotZ" value="0.000000" />',
        f'\t\t\t<Property name="ScaleX" value="{scale}" />',
        f'\t\t\t<Property name="ScaleY" value="{scale}" />',
        f'\t\t\t<Property name="ScaleZ" value="{scale}" />',
        "\t\t</Property>",
    ])


def _reference(index: int, name: str, scene: str, x: str, scale: str, z: str = "0.000000") -> str:
    return "\n".join([
        f'\t<Property name="Children" value="TkSceneNodeData" _index="{index}">',
        f'\t\t<Property name="Name" value="{name}" />',
        '\t\t<Property name="NameHash" value="0" />',
        '\t\t<Property name="Type" value="REFERENCE" />',
        _transform(x, "0.000000", z, scale),
        '\t\t<Property name="PlatformExclusion" value="0" />',
        '\t\t<Property name="Attributes">',
        '\t\t\t<Property name="Attributes" value="TkSceneNodeAttributeData" _index="0">',
        '\t\t\t\t<Property name="Name" value="SCENEGRAPH" />',
        f'\t\t\t\t<Property name="Value" value="{scene}" />',
        "\t\t\t</Property>",
        "\t\t</Property>",
        '\t\t<Property name="InstanceTransforms" />',
        '\t\t<Property name="Children" />',
        "\t</Property>",
    ])


def scene_mxml(name: str, children: str) -> str:
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        '<Data template="cTkSceneNodeData">',
        f'\t<Property name="Name" value="{name}" />',
        '\t<Property name="NameHash" value="0" />',
        '\t<Property name="Type" value="LOCATOR" />',
        "\t<Property name=\"Transform\" value=\"TkTransformData\">",
        '\t\t<Property name="TransX" value="0.000000" />',
        '\t\t<Property name="TransY" value="0.000000" />',
        '\t\t<Property name="TransZ" value="0.000000" />',
        '\t\t<Property name="RotX" value="0.000000" />',
        '\t\t<Property name="RotY" value="0.000000" />',
        '\t\t<Property name="RotZ" value="0.000000" />',
        '\t\t<Property name="ScaleX" value="1.000000" />',
        '\t\t<Property name="ScaleY" value="1.000000" />',
        '\t\t<Property name="ScaleZ" value="1.000000" />',
        "\t</Property>",
        '\t<Property name="PlatformExclusion" value="0" />',
        '\t<Property name="Attributes" />',
        '\t<Property name="InstanceTransforms" />',
        "\t<Property name=\"Children\">",
        children,
        "\t</Property>",
        "</Data>",
        "",
    ])


def write_scenes(out_dir: Path) -> None:
    """Write the four hail scenes under the mod folder."""
    folder = out_dir / "MODELS" / "PLANETS" / "CREATURES" / "NULLHORIZON"
    folder.mkdir(parents=True, exist_ok=True)
    singles = {
        "IRIS.SCENE.MXML": ("Iris", _reference(0, "Iris", _BUTTERFLY, "0.000000", "2.000000")),
        "KEEL.SCENE.MXML": ("Keel", _reference(0, "Keel", _BIRD, "0.000000", "1.000000")),
        "VESS.SCENE.MXML": ("Vess", _reference(0, "Vess", _CRAB, "0.000000", "0.450000")),
    }
    for filename, (name, child) in singles.items():
        (folder / filename).write_text(scene_mxml(name, child), encoding="utf-8")
    crew = "\n".join([
        _reference(0, "Iris", _BUTTERFLY, "-1.600000", "2.000000"),
        _reference(1, "Keel", _BIRD, "0.000000", "1.000000"),
        _reference(2, "Vess", _CRAB, "1.600000", "0.450000"),
    ])
    (folder / "CREW.SCENE.MXML").write_text(scene_mxml("Crew", crew), encoding="utf-8")
    town = "\n".join([
        _reference(0, "BirdA", _BIRD, "-2.200000", "1.000000", "1.400000"),
        _reference(1, "BirdB", _BIRD, "2.400000", "0.850000", "-1.200000"),
        _reference(2, "WingA", _BUTTERFLY, "-3.400000", "1.600000", "-0.600000"),
        _reference(3, "WingB", _BUTTERFLY, "0.800000", "1.400000", "2.200000"),
        _reference(4, "CrabA", _CRAB, "3.200000", "0.400000", "0.800000"),
        _reference(5, "CrabB", _CRAB, "-0.600000", "0.350000", "-2.400000"),
    ])
    (folder / "TOWN.SCENE.MXML").write_text(scene_mxml("Town", town), encoding="utf-8")


def _encounter(
    encounter_id: str,
    scene_path: str,
    spawn_distance: str = "1200.000000",
    warp_in: str = "true",
) -> str:
    return f'''		<Property name="PulseEncounters" value="GcPulseEncounterInfo" _id="{encounter_id}">
			<Property name="Id" value="{encounter_id}" />
			<Property name="MarkerLabel" value="" />
			<Property name="ChatMessageName" value="" />
			<Property name="MarkerIcon" value="TkTextureResource">
				<Property name="Filename" value="" />
			</Property>
			<Property name="MarkerAlwaysShows" value="false" />
			<Property name="MarkerRequiresMissionComplete" value="" />
			<Property name="MarkerRequiresMissionActive" value="" />
			<Property name="MarkerRequiresMissionSelected" value="" />
			<Property name="MarkerRequiresMissionNotComplete" value="" />
			<Property name="MarkerRequiresMissionNotActive" value="" />
			<Property name="MarkerRequiresMissionNotSelected" value="" />
			<Property name="CustomNotify" value="" />
			<Property name="CustomNotifyTitle" value="" />
			<Property name="CustomNotifyOSD" value="" />
			<Property name="HasColourOverride" value="false" />
			<Property name="CustomNotifyColour">
				<Property name="R" value="1.000000" />
				<Property name="G" value="1.000000" />
				<Property name="B" value="1.000000" />
				<Property name="A" value="1.000000" />
			</Property>
			<Property name="UseMarkerIconInOSD" value="false" />
			<Property name="SpawnConditions" value="GcPulseEncounterSpawnConditions">
				<Property name="AllowedInCreative" value="true" />
				<Property name="AllowedInEmptySystem" value="true" />
				<Property name="AllowedDuringTutorial" value="true" />
				<Property name="AllowedBeyondPortals" value="true" />
				<Property name="AllowedWhileOnMPMission" value="true" />
				<Property name="RequiresProduct" value="" />
				<Property name="RequiresMissionComplete" value="" />
				<Property name="RequiresMissionActive" value="" />
				<Property name="RequiresMissionNotComplete" value="" />
				<Property name="RequiresMissionNotActive" value="" />
				<Property name="RequiresAlienShip" value="false" />
				<Property name="RequiresCorvette" value="false" />
				<Property name="RequiresNearbyCorruptWorld" value="false" />
				<Property name="StandardEncounter" value="false" />
				<Property name="MissionEncounter" value="true" />
				<Property name="BlockDuringSeasons" />
			</Property>
			<Property name="SpawnChance" value="0.000000" />
			<Property name="SpawnDistance" value="{spawn_distance}" />
			<Property name="AudioEvent" value="GcAudioWwiseEvents">
				<Property name="AkEvent" value="INVALID_EVENT" />
			</Property>
			<Property name="Silent" value="true" />
			<Property name="Encounter" value="GcPulseEncounterSpawnObject">
				<Property name="GcPulseEncounterSpawnObject">
					<Property name="Object" value="TkModelResource">
						<Property name="Filename" value="{scene_path}" />
						<Property name="Seed" value="0" />
					</Property>
					<Property name="SpawnScale" value="1.000000" />
					<Property name="Pitch" value="0.000000" />
					<Property name="Yaw" value="0.000000" />
					<Property name="Roll" value="0.000000" />
					<Property name="UpOffset" value="0.000000" />
					<Property name="TriggerActionOnSpawn" value="" />
					<Property name="BlockAIShipAutopilot" value="false" />
					<Property name="LeaveIfAttacked" value="false" />
					<Property name="LeaveIfPlayerThisClose" value="-1.000000" />
					<Property name="WarpIn" value="{warp_in}" />
					<Property name="WarpInDistance" value="800.000000" />
					<Property name="SpawnTime" value="0.200000" />
					<Property name="SpawnEffect" value="" />
					<Property name="DespawnEffect" value="" />
				</Property>
			</Property>
		</Property>'''


def _encounter_blocks() -> list[tuple[str, str]]:
    return [
        (ENCOUNTER_IRIS, _encounter(ENCOUNTER_IRIS, IRIS_SCENE)),
        (ENCOUNTER_KEEL, _encounter(ENCOUNTER_KEEL, KEEL_SCENE)),
        (ENCOUNTER_VESS, _encounter(ENCOUNTER_VESS, VESS_SCENE)),
        (ENCOUNTER_CREW, _encounter(ENCOUNTER_CREW, CREW_SCENE)),
        (ENCOUNTER_TOWN, _encounter(ENCOUNTER_TOWN, TOWN_SCENE, "40.000000", "false")),
    ]


def experience_insert() -> str:
    return "\n".join(block for _, block in _encounter_blocks())


def patch_experience_mxml(text: str) -> str:
    """Insert any missing crew or settlement encounters at the end of the pulse list."""
    marker = '\t<Property name="BackgroundSpaceEncounters">'
    if marker not in text:
        raise SystemExit("experience table has no pulse-encounter section")
    close = "\t</Property>\n" + marker
    if close not in text:
        raise SystemExit("could not find the end of the pulse-encounter list")
    missing = [block for encounter_id, block in _encounter_blocks() if encounter_id not in text]
    if not missing:
        return text
    return text.replace(close, "\n".join(missing) + "\n" + close, 1)
