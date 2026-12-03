"""Command line for the Horizon loader.

From the project folder:

    PYTHONPATH=src python3 -m horizon_loader --data <dir> --game <No Man's Sky> --saves <save dir> serve
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from horizon_loader.loader import Loader, format_status
from horizon_loader.model import LoaderError
from horizon_loader.server import LoaderServer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="horizon_loader",
        description=(
            "Per-save mod loader for No Man's Sky. "
            "The game reads GAMEDATA/MODS at startup, so deploy the save you are about to play, "
            "then quit the game completely and start it again."
        ),
    )
    parser.add_argument("--data", required=True, type=Path, help="Folder where the loader keeps its library and saves list")
    parser.add_argument("--game", type=Path, help="No Man's Sky folder, the one that contains GAMEDATA")
    parser.add_argument("--saves", type=Path, help="HelloGames NMS save folder for this Steam account")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=17421)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("serve", help="Open the options page on this computer")

    setup = sub.add_parser("setup", help="Remember the game folders and list registered mods")
    setup.add_argument("--get", action="append", default=[], help="Download a registered mod id, or all")

    install = sub.add_parser("install", help="Install a mod folder or zip into the library")
    install.add_argument("path", type=Path)

    remove = sub.add_parser("remove", help="Remove an installed mod")
    remove.add_argument("mod_id")

    new_save = sub.add_parser("new-save", help="Mark a slot vanilla or modded")
    new_save.add_argument("--slot", type=int, required=True)
    new_save.add_argument("--kind", choices=("vanilla", "modded"), required=True)
    new_save.add_argument("--name", default=None)
    new_save.add_argument("--profile", default=None)
    new_save.add_argument("--new-profile", default=None)
    new_save.add_argument("--mod", action="append", default=[])

    profile = sub.add_parser("profile", help="Create a profile")
    profile.add_argument("--name", required=True)
    profile.add_argument("--mod", action="append", default=[])

    deploy = sub.add_parser("deploy", help="Write this save's mods into GAMEDATA/MODS")
    deploy.add_argument("--slot", type=int, required=True)

    launch = sub.add_parser("launch", help="Deploy this save, then start the game")
    launch.add_argument("--slot", type=int, required=True)

    sub.add_parser("status", help="Show the active save and what is in the game folder")
    return parser


def read_config(data: Path) -> dict:
    path = data / "config.json"
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def write_config(data: Path, game: Path | None, saves: Path | None) -> None:
    data.mkdir(parents=True, exist_ok=True)
    current = read_config(data)
    if game is not None:
        current["game"] = str(game)
    if saves is not None:
        current["saves"] = str(saves)
    (data / "config.json").write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def run_setup(loader: Loader, wanted: list[str]) -> int:
    library = loader.data_dir / "library"
    print(f"Loader library: {library}")
    print("A downloaded mod is saved there. It reaches the game only after you turn it on for a save and deploy.")
    catalog = loader.catalog()
    for item in catalog:
        if item.get("kind") != "mod":
            place = item.get("where") or "It does not belong in the mod library."
            print(f"{item['name']}: {item.get('kind')}. {place}")
        elif item["installed"]:
            print(f"{item['name']}: already in the library.")
        elif item["download"]:
            print(f"{item['name']}: zip link registered.")
        elif item["page"]:
            print(f"{item['name']}: {item['page']}")
        else:
            print(f"{item['name']}: no download link yet.")
        if item.get("run"):
            print(f"  How: {item['run']}")
        if item.get("notes"):
            print(f"  Note: {item['notes']}")
    if not wanted:
        return 0
    chosen = [
        item["id"]
        for item in catalog
        if item.get("kind") == "mod" and item["download"] and not item["installed"]
    ] if "all" in wanted else wanted
    failed = False
    for mod_id in chosen:
        try:
            installed = loader.download_registered(mod_id)
        except LoaderError as exc:
            print(str(exc), file=sys.stderr)
            failed = True
            continue
        print(f"Saved {installed['name']} in the library.")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "setup":
        write_config(args.data, args.game, args.saves)
    config = read_config(args.data)
    game = args.game
    saves = args.saves
    if game is None and isinstance(config.get("game"), str) and config["game"]:
        game = Path(config["game"])
    if saves is None and isinstance(config.get("saves"), str) and config["saves"]:
        saves = Path(config["saves"])
    loader = Loader(args.data, game, saves)
    try:
        if args.cmd == "setup":
            return run_setup(loader, list(args.get or []))
        if args.cmd == "serve":
            port = args.port
            if args.host != "127.0.0.1":
                print("The loader only listens on 127.0.0.1.", file=sys.stderr)
                return 2
            from horizon_loader.selfupdate import can_restart, install_home
            from horizon_loader.steamlaunch import bind_installed

            if can_restart():
                try:
                    bound = bind_installed(install_home())
                    if bound.get("command"):
                        loader.set_launch_command(bound["command"])
                    print(bound.get("message") or "Steam Play opens this loader.")
                except (OSError, LoaderError) as exc:
                    print(f"Steam launch was not changed: {exc}", file=sys.stderr)
            server = LoaderServer((args.host, port), loader)
            print(f"Horizon loader: http://{args.host}:{server.server_address[1]}/")
            print("Quit the game completely after deploy, then start it again.")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print()
            finally:
                server.server_close()
            return 0
        if args.cmd == "install":
            installed = loader.install(args.path)
            print(f"Installed {installed['name']} ({installed['id']}).")
            return 0
        if args.cmd == "remove":
            loader.remove(args.mod_id)
            print(f"Removed {args.mod_id}.")
            return 0
        if args.cmd == "profile":
            created = loader.create_profile(args.name, args.mod)
            print(f"Profile {created['name']} ({created['id']}).")
            return 0
        if args.cmd == "new-save":
            if args.kind == "modded" and bool(args.profile) == bool(args.new_profile):
                print("Choose one profile with --profile or --new-profile.", file=sys.stderr)
                return 2
            if args.mod and not args.new_profile:
                print("Use --new-profile when you pass --mod.", file=sys.stderr)
                return 2
            loader.assign_save(
                args.slot,
                args.kind,
                name=args.name,
                profile_id=args.profile,
                new_profile_name=args.new_profile,
                mods=args.mod or None,
            )
            label = "Vanilla" if args.kind == "vanilla" else "Modded"
            print(f"Save {args.slot} is {label}.")
            return 0
        if args.cmd == "deploy":
            result = loader.deploy(args.slot)
            mods = ", ".join(result["mods"]) or "no mods"
            print(f"Deployed {mods} for save {result['slot']}.")
            print("Quit the game completely, then start it again.")
            return 0
        if args.cmd == "launch":
            result = loader.launch(args.slot)
            print(f"Deployed for save {result['slot']} and started the game.")
            return 0
        if args.cmd == "status":
            print(format_status(loader.view()))
            return 0
    except LoaderError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("Unknown command.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
