"""Command line for the Null Horizon SDK."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from null_horizon.sdk import SDK_VERSION
from null_horizon.sdk.locate import locate_race_draw, locate_text_functions
from null_horizon.sdk.project import (
    build_project,
    create_project,
    doctor_lines,
    import_model,
    install_project,
    set_string,
)


def _colour(text: str) -> tuple[int, int, int, int]:
    parts = [int(piece) for piece in text.split(",")]
    if len(parts) != 3 or any(part < 0 or part > 255 for part in parts):
        raise argparse.ArgumentTypeError("colour is R,G,B with each channel from 0 to 255")
    return (parts[0], parts[1], parts[2], 255)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nms-sdk",
        description="Create a No Man's Sky loose mod, import a mesh, write text, build, and install.",
    )
    parser.add_argument("--version", action="version", version=f"nms-sdk {SDK_VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="Create an empty mod folder")
    new.add_argument("folder", type=Path)
    new.add_argument("--id", required=True)
    new.add_argument("--name", required=True)
    new.add_argument("--author", default="")

    doctor = commands.add_parser("doctor", help="Show Blender, the compiler, and the game folder")
    doctor.set_defaults(command="doctor")

    imported = commands.add_parser("import", help="Pack a mesh into the mod")
    imported.add_argument("source", type=Path)
    imported.add_argument("--project", type=Path, required=True)
    imported.add_argument("--name", required=True, help="Model name, 15 characters or fewer")
    imported.add_argument("--colour", type=_colour)

    text = commands.add_parser("text", help="Add one English line to every language column")
    text.add_argument("project", type=Path)
    text.add_argument("--id", required=True)
    text.add_argument("--text", required=True)

    build = commands.add_parser("build", help="Write the loc table and compile MXML when MBINCompiler is installed")
    build.add_argument("project", type=Path)

    install = commands.add_parser("install", help="Copy the mod into a No Man's Sky folder")
    install.add_argument("project", type=Path)
    install.add_argument("--game", type=Path)

    hook = commands.add_parser("hook", help="Print the text-function and race-draw addresses in an NMS.exe")
    hook.add_argument("exe", type=Path)

    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (OSError, ValueError) as error:
        print(f"nms-sdk: {error}", file=sys.stderr)
        return 1


def _run(args: argparse.Namespace) -> int:
    if args.command == "doctor":
        print("\n".join(doctor_lines()))
        return 0
    if args.command == "new":
        folder = create_project(args.folder, args.id, args.name, args.author)
        print(folder)
        return 0
    if args.command == "import":
        written = import_model(args.project, args.source, args.name, args.colour)
        for path in written:
            print(path)
        return 0
    if args.command == "text":
        set_string(args.project, args.id, args.text)
        print(args.project / "text" / "strings.txt")
        return 0
    if args.command == "build":
        for note in build_project(args.project):
            print(note)
        return 0
    if args.command == "install":
        game = args.game
        if game is None:
            import os
            chosen = os.environ.get("NMS_DIR")
            if not chosen:
                raise ValueError("pass --game or set NMS_DIR")
            game = Path(chosen)
        destination = install_project(args.project, game)
        print(destination)
        print("Quit No Man's Sky completely, then start it again.")
        return 0
    if args.command == "hook":
        found = locate_text_functions(args.exe)
        print(f"GetText matches: {found['gettext_matches']}")
        print(f"GetTextCStr matches: {found['gettext_cstr_matches']}")
        if found["gettext"] is None or found["gettext_cstr"] is None:
            raise ValueError("the text functions were not unique in this executable, so the hook will skip them")
        print(f"GetText RVA: 0x{found['gettext']:x}")
        print(f"GetTextCStr RVA: 0x{found['gettext_cstr']:x}")
        race = locate_race_draw(args.exe)
        print(f"Race draw matches: {race['race_draw_matches']}")
        if race["race_draw"] is None:
            print("Race draw was not unique, so the hook will leave the three-people draw alone.")
        else:
            print(f"Race draw RVA: 0x{race['race_draw']:x}")
        print(f"Lifeform switch matches: {race['lifeform_matches']}")
        if race["lifeform"] is None:
            print("Lifeform switch was not unique, so the hook will leave it alone.")
        else:
            print(f"Lifeform switch RVA: 0x{race['lifeform']:x}")
        return 0
    return 2
