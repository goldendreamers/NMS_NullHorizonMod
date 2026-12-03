"""Tie Steam's Play button to this loader. The game starts only after Continue."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

APP_ID = "275850"


def write_scripts(home: Path) -> tuple[Path, Path]:
    home.mkdir(parents=True, exist_ok=True)
    (home / "data").mkdir(parents=True, exist_ok=True)
    play = home / "steam-play.sh"
    game = home / "play-game.sh"
    play.write_text(
        "#!/bin/sh\n"
        f'FLAG="{home}/data/launch-now"\n'
        'if [ -f "$FLAG" ]; then\n'
        '  rm -f "$FLAG"\n'
        '  exec "$@"\n'
        "fi\n"
        f'sh "{home}/start.sh"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    game.write_text(
        "#!/bin/sh\n"
        f'mkdir -p "{home}/data"\n'
        f'touch "{home}/data/launch-now"\n'
        "exec steam -applaunch 275850\n",
        encoding="utf-8",
    )
    play.chmod(0o755)
    game.chmod(0o755)
    return play, game


def update_launch_options(text: str, script: str, app_id: str = APP_ID) -> str:
    """Put the loader script in front of %command% for Steam app 275850 only."""
    lines = text.splitlines(keepends=True)
    depth = 0
    stack: list[str] = []
    pending: str | None = None
    in_target = False
    target_depth: int | None = None
    changed = False
    found_options = False
    insert_at = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped == "{":
            depth += 1
            if pending is not None:
                stack.append(pending)
                parent = stack[-2] if len(stack) >= 2 else ""
                if pending == app_id and parent == "apps" and not in_target:
                    in_target = True
                    target_depth = depth
                pending = None
            continue
        if stripped == "}":
            if in_target and depth == target_depth:
                if not found_options and insert_at is None:
                    insert_at = index
                in_target = False
                target_depth = None
            if stack:
                stack.pop()
            depth -= 1
            pending = None
            continue
        if stripped.startswith('"') and stripped.endswith('"') and stripped.count('"') == 2:
            nxt = lines[index + 1].strip() if index + 1 < len(lines) else ""
            if nxt == "{":
                pending = stripped[1:-1]
                continue
        if not in_target or not stripped.startswith('"LaunchOptions"'):
            continue
        found_options = True
        prefix, value = _split_option(line)
        if value is None:
            continue
        new_value = _with_script(value, script)
        if new_value != value:
            newline = "\n" if line.endswith("\n") else ""
            lines[index] = f"{prefix}{new_value}\"{newline}"
            changed = True
    if found_options:
        return "".join(lines) if changed else text
    if insert_at is None:
        return text
    indent = "\t\t\t\t\t\t"
    lines.insert(insert_at, f'{indent}"LaunchOptions"\t\t"{_with_script("", script)}"\n')
    return "".join(lines)


def steam_roots() -> list[Path]:
    home = Path.home()
    found = []
    for path in (
        home / ".local/share/Steam",
        home / ".steam/steam",
        home / ".steam/debian-installation",
        home / ".steam/root",
    ):
        if path.is_dir():
            found.append(path)
    return found


def bind_installed(home: Path, roots: list[Path] | None = None) -> dict:
    play, game = write_scripts(home)
    tied: list[str] = []
    seen = set()
    for root in roots if roots is not None else steam_roots():
        userdata = root / "userdata"
        if not userdata.is_dir():
            continue
        for config in userdata.glob("*/config/localconfig.vdf"):
            try:
                key = str(config.resolve())
            except OSError:
                key = str(config)
            if key in seen:
                continue
            seen.add(key)
            original = config.read_text(encoding="utf-8", errors="replace")
            updated = update_launch_options(original, str(play))
            if str(play) in updated:
                tied.append(str(config))
            if updated != original:
                backup = config.with_name("localconfig.vdf.horizon-before-loader")
                if not backup.exists():
                    backup.write_text(original, encoding="utf-8")
                config.write_text(updated, encoding="utf-8")
    waiting = _arm_rebind(home) if _steam_client_running() else False
    if tied:
        message = "Steam Play opens this loader. Quit Steam completely once, then press Play."
    else:
        message = "The loader scripts are installed. Steam's Play button was not found on this computer."
    if waiting:
        message += " The button is set again after Steam quits."
    return {"command": str(game), "scripts": [str(play), str(game)], "files": tied, "message": message}


def _with_script(value: str, script: str) -> str:
    if script in value:
        return value
    if "%command%" in value:
        return value.replace("%command%", f"{script} %command%", 1)
    if value.strip():
        return value.rstrip() + f" {script} %command%"
    return f"{script} %command%"


def _split_option(line: str) -> tuple[str, str | None]:
    marker = '"LaunchOptions"'
    pos = line.find(marker)
    if pos < 0:
        return line, None
    rest = line[pos + len(marker):]
    quote = rest.find('"')
    if quote < 0:
        return line, None
    start = pos + len(marker) + quote + 1
    end = line.rfind('"')
    if end <= start:
        return line, None
    return line[:start], line[start:end]


def _steam_client_running() -> bool:
    proc = Path("/proc")
    if not proc.is_dir():
        return False
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / "cmdline").read_bytes()
        except OSError:
            continue
        parts = [part for part in raw.split(b"\x00") if part]
        if not parts:
            continue
        name = parts[0].decode("utf-8", "replace").rsplit("/", 1)[-1]
        if name not in {"steam", "steam.sh"}:
            continue
        joined = b" ".join(parts).decode("utf-8", "replace")
        if "steamwebhelper" in joined or "steam-runtime" in joined:
            continue
        return True
    return False


def _arm_rebind(home: Path) -> bool:
    pid_path = home / "data" / "steam-bind.pid"
    if pid_path.is_file():
        try:
            old = int(pid_path.read_text(encoding="utf-8").strip())
            os.kill(old, 0)
            return True
        except (OSError, ValueError):
            pass
    code = (
        "import time\n"
        "from pathlib import Path\n"
        "from horizon_loader.steamlaunch import bind_installed, _steam_client_running\n"
        f"home = Path({str(home)!r})\n"
        "while _steam_client_running():\n"
        "    time.sleep(5)\n"
        "time.sleep(2)\n"
        "bind_installed(home)\n"
    )
    log = open(home / "data" / "steam-bind.log", "a", encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(home / "src")
    child = subprocess.Popen(
        [sys.executable, "-c", code],
        cwd=str(home / "src") if (home / "src").is_dir() else None,
        env=env,
        start_new_session=True,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    pid_path.write_text(str(child.pid) + "\n", encoding="utf-8")
    return True
