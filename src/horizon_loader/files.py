"""Copy mods into the library. Reject zip paths that leave the archive."""

from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

from horizon_loader.model import LoaderError

JUNK_FILES = {
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
    "horizon.json",
    ".horizon-loader.json",
}
JUNK_DIRS = {"__pycache__", ".git", ".hg", ".horizon-staging", ".horizon-previous"}

MAX_ZIP_BYTES = 512 * 1024 * 1024
MAX_ZIP_FILES = 20000


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def zip_parts(name: str) -> list[str] | None:
    if not name or name.startswith("/") or name.startswith("\\"):
        return None
    normalized = name.replace("\\", "/")
    if ":" in normalized:
        return None
    parts = []
    for part in normalized.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            return None
        parts.append(part)
    return parts


def assert_zip_members(members) -> None:
    total = 0
    count = 0
    for info in members:
        count += 1
        if count > MAX_ZIP_FILES:
            raise LoaderError("This zip has too many files.")
        filename = getattr(info, "filename", "")
        if zip_parts(filename) is None:
            raise LoaderError("This zip tries to write outside its folder.")
        size = getattr(info, "file_size", 0) or 0
        if size < 0:
            raise LoaderError("This zip has a bad file size.")
        total += size
        if total > MAX_ZIP_BYTES:
            raise LoaderError("This zip is larger than 512 MB.")


def safe_extract(zip_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with zipfile.ZipFile(zip_path) as archive:
        members = archive.infolist()
        assert_zip_members(members)
        for info in members:
            parts = zip_parts(info.filename)
            if parts is None:
                raise LoaderError("This zip tries to write outside its folder.")
            if not parts:
                continue
            target = dest.joinpath(*parts)
            resolved = target.resolve()
            if resolved != root and root not in resolved.parents:
                raise LoaderError("This zip tries to write outside its folder.")
            if info.is_dir() or info.filename.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            remaining = info.file_size
            with archive.open(info, "r") as source, target.open("wb") as output:
                while remaining > 0:
                    chunk = source.read(min(1024 * 1024, remaining))
                    if not chunk:
                        break
                    output.write(chunk)
                    remaining -= len(chunk)


def iter_payload_files(root: Path) -> list[tuple[str, Path]]:
    files = []
    if not root.is_dir():
        return files
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in JUNK_DIRS for part in relative.parts):
            continue
        if path.is_symlink():
            raise LoaderError(f"The mod contains a link, which the loader will not copy: {path.name}")
        if not path.is_file():
            continue
        if path.name in JUNK_FILES:
            continue
        rel = relative.as_posix()
        files.append((rel, path))
    return files


def payload_root(src: Path) -> Path:
    content = src / "content"
    if content.is_dir() and iter_payload_files(content):
        return content
    return src


def copy_payload(src: Path, dest_content: Path) -> int:
    dest_content.mkdir(parents=True, exist_ok=True)
    count = 0
    for rel, path in iter_payload_files(payload_root(src)):
        target = dest_content.joinpath(*Path(rel).parts)
        root = dest_content.resolve()
        resolved = target.resolve()
        if resolved != root and root not in resolved.parents:
            raise LoaderError("A mod file would be written outside its folder.")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        count += 1
    return count


def inside(root: Path, target: Path) -> bool:
    root_resolved = root.resolve()
    resolved = target.resolve()
    return resolved == root_resolved or root_resolved in resolved.parents
