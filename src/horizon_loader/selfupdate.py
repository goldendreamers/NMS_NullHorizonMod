"""Replace this loader's program files. The library and the saves stay put."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from horizon_loader.files import safe_extract
from horizon_loader.model import LoaderError

_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,31}$")


def package_dir() -> Path:
    return Path(__file__).resolve().parent


def install_home() -> Path:
    """The folder that contains src/horizon_loader when this copy was installed."""
    return package_dir().parents[1]


def read_version(root: Path | None = None) -> str:
    path = (root or package_dir()) / "VERSION"
    if not path.is_file():
        return "0"
    text = path.read_text(encoding="utf-8").strip()
    if not _VERSION_RE.fullmatch(text):
        return "0"
    return text


def can_restart() -> bool:
    return (install_home() / "start.sh").is_file()


def apply_package(source: Path, dest: Path | None = None) -> str:
    """Copy a loader package onto dest. Returns the version that landed."""
    if not source.exists():
        raise LoaderError("That loader path does not exist.")
    target = (dest or package_dir()).resolve()
    with tempfile.TemporaryDirectory(prefix="horizon-self-") as temporary:
        stage = Path(temporary)
        if source.is_file() and source.suffix.lower() == ".zip":
            safe_extract(source, stage)
            root = _package_root(stage)
        elif source.is_dir():
            root = _package_root(source)
        else:
            raise LoaderError("Choose a loader folder or a zip.")
        if root.resolve() == target:
            raise LoaderError("Choose a separate copy of the loader.")
        version = read_version(root)
        if version == "0":
            raise LoaderError("That copy has no loader version.")
        copied = 0
        for path in _files(root):
            relative = path.relative_to(root)
            landing = target.joinpath(*relative.parts)
            if landing != target and target not in landing.parents:
                raise LoaderError("A loader file would be written outside the program folder.")
            landing.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, landing)
            copied += 1
        if copied == 0:
            raise LoaderError("That copy has no loader files.")
        cache = target / "__pycache__"
        if cache.is_dir():
            shutil.rmtree(cache)
        landed = read_version(target)
        if landed != version:
            raise LoaderError("The loader update did not land.")
        return landed


def arm_restart(server: object) -> None:
    """Start the installed launcher after this page has answered, then stop the old process."""
    script = install_home() / "start.sh"
    if not script.is_file():
        return
    subprocess.Popen(
        ["/bin/sh", "-c", 'sleep 0.8; exec "$1"', "horizon-restart", str(script)],
        start_new_session=True,
    )
    shutdown = getattr(server, "shutdown", None)
    if callable(shutdown):
        threading.Thread(target=shutdown, daemon=True).start()


def _package_root(path: Path) -> Path:
    candidates = []
    if _is_package(path):
        candidates.append(path)
    if path.is_dir():
        for child in path.rglob("loader.py"):
            root = child.parent
            if _is_package(root):
                candidates.append(root)
    if not candidates:
        raise LoaderError("That zip is not a copy of this loader.")
    candidates.sort(key=lambda item: len(item.parts))
    return candidates[0]


def _is_package(path: Path) -> bool:
    return (
        (path / "loader.py").is_file()
        and (path / "VERSION").is_file()
        and (path / "ui" / "index.html").is_file()
    )


def _files(root: Path) -> list[Path]:
    found = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part == "__pycache__" or part.endswith(".pyc") for part in relative.parts):
            continue
        if path.is_symlink():
            raise LoaderError(f"The loader copy contains a link, which will not be copied: {path.name}")
        if path.is_file():
            found.append(path)
    return found
