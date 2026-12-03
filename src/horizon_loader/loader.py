"""Library, profiles, per-save mod lists, and deploy."""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from horizon_loader.deploy import (
    deploy_to,
    is_managed,
    list_unmanaged,
    plan_deployment,
    read_deploy_manifest,
)
from horizon_loader.files import MAX_ZIP_BYTES, copy_payload, hash_file, iter_payload_files, safe_extract
from horizon_loader.join import decode_join_card, encode_join_card, fetch_https, match_saves
from horizon_loader.registry import built_in_mods
from horizon_loader.selfupdate import apply_package, can_restart, read_version
from horizon_loader.model import (
    ID_RE,
    SLOT_MAX,
    SLOT_MIN,
    VISIBLE_SLOTS,
    LoaderError,
    Manifest,
    check_slot,
    clean_label,
    clean_link,
    empty_state,
    file_overrides,
    hard_problems,
    parse_manifest,
    resolve_order,
    signature,
    slot_from_save_filename,
    slugify,
)


class Loader:
    def __init__(
        self,
        data_dir: Path,
        game_dir: Path | None = None,
        save_dir: Path | None = None,
        *,
        fetcher=None,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.game_dir = Path(game_dir) if game_dir else None
        self.save_dir = Path(save_dir) if save_dir else None
        self._fetcher = fetcher
        self._lock = threading.RLock()
        self._state: dict = empty_state()

    def view(self) -> dict:
        with self._lock:
            self._load()
            return self._view()

    def install(self, path: Path) -> dict:
        with self._lock:
            self._load()
            result = self._install(Path(path))
            self._write()
            return result

    def update_self(self, path: Path) -> dict:
        version = apply_package(Path(path))
        return {"version": version, "restart": can_restart()}

    def use_version(self, mod_id: str, version: str) -> dict:
        with self._lock:
            self._load()
            result = self._use_version(mod_id, version)
            self._write()
            return result

    def drop_version(self, mod_id: str, version: str) -> dict:
        with self._lock:
            self._load()
            result = self._drop_version(mod_id, version)
            self._write()
            return result

    def remove(self, mod_id: str) -> dict:
        with self._lock:
            self._load()
            result = self._remove(mod_id)
            self._write()
            return result

    def import_unmanaged(self, folder_name: str) -> dict:
        with self._lock:
            self._load()
            result = self._import_unmanaged(folder_name)
            self._write()
            return result

    def create_profile(self, name: str, mods: list[str] | None = None) -> dict:
        with self._lock:
            self._load()
            result = self._create_profile(name, mods)
            self._write()
            return result

    def rename_profile(self, profile_id: str, name: str) -> dict:
        with self._lock:
            self._load()
            profile = self._profile(profile_id)
            profile["name"] = clean_label(name, "profile")
            self._write()
            return dict(profile)

    def delete_profile(self, profile_id: str) -> None:
        with self._lock:
            self._load()
            if profile_id not in self._state["profiles"]:
                raise LoaderError("That profile does not exist.")
            del self._state["profiles"][profile_id]
            self._write()

    def duplicate_profile(self, profile_id: str) -> dict:
        with self._lock:
            self._load()
            profile = self._profile(profile_id)
            suffix = " copy"
            base_name = profile["name"][: 48 - len(suffix)]
            result = self._create_profile(f"{base_name}{suffix}", list(profile["mods"]))
            self._write()
            return result

    def set_profile_mod(self, profile_id: str, mod_id: str, enabled: bool) -> dict:
        with self._lock:
            self._load()
            result = self._set_profile_mod(profile_id, mod_id, enabled)
            self._write()
            return result

    def move_profile_mod(self, profile_id: str, mod_id: str, direction: int) -> dict:
        with self._lock:
            self._load()
            profile = self._profile(profile_id)
            profile["mods"] = self._move(list(profile["mods"]), mod_id, direction)
            self._write()
            return dict(profile)

    def assign_save(
        self,
        slot: int,
        kind: str,
        name: str | None = None,
        profile_id: str | None = None,
        new_profile_name: str | None = None,
        mods: list[str] | None = None,
        keep: bool = False,
    ) -> dict:
        with self._lock:
            self._load()
            result = self._assign_save(slot, kind, name, profile_id, new_profile_name, mods, keep)
            self._write()
            return result

    def set_save_mod(self, slot: int, mod_id: str, enabled: bool) -> dict:
        with self._lock:
            self._load()
            result = self._set_save_mod(slot, mod_id, enabled)
            self._write()
            return result

    def move_save_mod(self, slot: int, mod_id: str, direction: int) -> dict:
        with self._lock:
            self._load()
            save = self._require_modded(slot)
            save["mods"] = self._move(list(save["mods"]), mod_id, direction)
            self._write()
            return dict(save)

    def enable_all(self, slot: int) -> dict:
        with self._lock:
            self._load()
            self._require_modded(slot)
            ids = sorted(self._manifests(), key=lambda mod_id: self._manifests()[mod_id].name.lower())
            pending = list(ids)
            skipped: list[str] = []
            for _round in range(len(ids) + 1):
                if not pending:
                    break
                progress = False
                failed: list[tuple[str, str]] = []
                for mod_id in pending:
                    try:
                        self._set_save_mod(slot, mod_id, True)
                        progress = True
                    except LoaderError as exc:
                        failed.append((mod_id, str(exc)))
                if not progress:
                    skipped = [message for _mod_id, message in failed]
                    break
                pending = [mod_id for mod_id, _message in failed]
            self._write()
            return {"skipped": skipped}

    def disable_all(self, slot: int) -> dict:
        with self._lock:
            self._load()
            save = self._require_modded(slot)
            save["mods"] = []
            self._write()
            return dict(save)

    def apply_profile(self, slot: int, profile_id: str) -> dict:
        with self._lock:
            self._load()
            save = self._require_modded(slot)
            profile = self._profile(profile_id)
            ordered, _warnings = self._checked(list(profile["mods"]))
            save["mods"] = ordered
            save["profileId"] = profile_id
            self._write()
            return dict(save)

    def select_save(self, slot: int) -> None:
        with self._lock:
            self._load()
            self._state["activeSlot"] = check_slot(slot)
            self._write()

    def set_language(self, language: str) -> dict:
        if language not in ("english", "hebrew"):
            raise LoaderError("Choose English or Hebrew.")
        with self._lock:
            self._load()
            if language == "hebrew" and "hebrew" not in self._manifests():
                raise LoaderError("Install the Hebrew mod before choosing Hebrew.")
            self._state["language"] = language
            self._write()
            return {"language": language}

    def deploy(self, slot: int | None = None) -> dict:
        with self._lock:
            self._load()
            result = self._deploy(slot)
            self._write()
            return result

    def launch(self, slot: int | None = None) -> dict:
        with self._lock:
            self._load()
            command = list(self._state.get("launchCommand") or [])
            if not command or not all(isinstance(part, str) and part for part in command):
                raise LoaderError("The launch command is empty.")
            result = self._deploy(slot)
            self._write()
            self._launched = subprocess.Popen(command)
            result["launched"] = command
            return result

    def set_launch_command(self, text: str) -> None:
        with self._lock:
            self._load()
            parts = shlex.split(text)
            if not parts:
                raise LoaderError("The launch command is empty.")
            self._state["launchCommand"] = parts
            self._write()

    def catalog(self) -> list[dict]:
        with self._lock:
            self._load()
            return self._catalog()

    def register_mod(self, name: str, download: str = "", page: str = "", mod_id: str = "") -> dict:
        with self._lock:
            self._load()
            result = self._register_mod(name, download, page, mod_id)
            self._write()
            return result

    def download_registered(self, mod_id: str) -> dict:
        with self._lock:
            self._load()
            result = self._download_registered(mod_id)
            self._write()
            return result

    def share_join(self, slot: int) -> dict:
        with self._lock:
            self._load()
            return self._share_join(slot)

    def read_join(self, code: str) -> dict:
        with self._lock:
            self._load()
            return self._describe_join(decode_join_card(code))

    def download_join_mod(self, code: str, mod_id: str) -> dict:
        with self._lock:
            self._load()
            result = self._download_join_mod(code, mod_id)
            self._write()
            return result

    def create_join_save(self, code: str, slot: int, name: str | None = None) -> dict:
        with self._lock:
            self._load()
            result = self._create_join_save(code, slot, name)
            self._write()
            return result

    def align_join_save(self, code: str, slot: int) -> dict:
        with self._lock:
            self._load()
            result = self._align_join_save(code, slot)
            self._write()
            return result

    def _load(self) -> None:
        path = self._state_path()
        if not path.is_file():
            self._state = empty_state()
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise LoaderError("The loader state could not be read.") from exc
        if not isinstance(data, dict) or data.get("version") != 1:
            raise LoaderError("This loader state is from a different version.")
        data.setdefault("profiles", {})
        data.setdefault("saves", {})
        data.setdefault("registered", [])
        data.setdefault("activeSlot", None)
        data.setdefault("launchCommand", ["steam", "-applaunch", "275850"])
        data.setdefault("language", "english")
        self._state = data

    def _write(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self._state_path()
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(self._state, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    def _state_path(self) -> Path:
        return self.data_dir / "state.json"

    def _manifests(self) -> dict[str, Manifest]:
        root = self.data_dir / "library"
        found: dict[str, Manifest] = {}
        if not root.is_dir():
            return found
        for child in sorted(root.iterdir()):
            manifest_path = child / "horizon.json"
            if not child.is_dir() or not manifest_path.is_file():
                continue
            try:
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise LoaderError(f"{child.name} has a horizon.json that could not be read.") from exc
            manifest, _explicit = parse_manifest(data, child.name)
            found[manifest.id] = manifest
        return found

    def _install(self, path: Path) -> dict:
        if not path.exists():
            raise LoaderError("That mod path does not exist.")
        if path.is_file() and path.suffix.lower() == ".zip":
            with tempfile.TemporaryDirectory(prefix="horizon-zip-") as temporary:
                safe_extract(path, Path(temporary))
                return self._install(self._single_root(Path(temporary)))
        if not path.is_dir():
            raise LoaderError("Install a mod folder or a zip.")
        manifest_path = path / "horizon.json"
        if manifest_path.is_file():
            try:
                raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise LoaderError("horizon.json could not be read.") from exc
            manifest, explicit = parse_manifest(raw, path.name)
        else:
            manifest, explicit = parse_manifest({}, path.name)
        installed = self._manifests()
        if manifest.id in installed:
            if not explicit:
                raise LoaderError(
                    f"{manifest.name} is already installed. "
                    "A horizon.json id is required to keep the copy you have as an older version."
                )
            return self._replace_installed(manifest, path)
        if not explicit:
            manifest = self._with_free_id(manifest, installed)
        library = self.data_dir / "library"
        dest = library / manifest.id
        if dest.exists():
            raise LoaderError(f"{manifest.name} is already installed.")
        content = dest / "content"
        try:
            copied = copy_payload(path, content)
            if copied == 0:
                raise LoaderError("This folder has no game files.")
            (dest / "horizon.json").write_text(
                json.dumps(manifest.to_json(), indent=2) + "\n",
                encoding="utf-8",
            )
        except Exception:
            if dest.exists():
                shutil.rmtree(dest)
            raise
        return self._mod_record(manifest.id)

    def _replace_installed(self, manifest: Manifest, path: Path) -> dict:
        dest = self.data_dir / "library" / manifest.id
        incoming = dest / ".horizon-incoming"
        if incoming.exists():
            shutil.rmtree(incoming)
        try:
            copied = copy_payload(path, incoming / "content")
            if copied == 0:
                raise LoaderError("This folder has no game files.")
            (incoming / "horizon.json").write_text(
                json.dumps(manifest.to_json(), indent=2) + "\n",
                encoding="utf-8",
            )
            current = self._manifests()[manifest.id]
            if current.version != manifest.version:
                self._archive_current(manifest.id)
                self._forget_past(manifest.id, manifest.version)
            self._commit_incoming(dest, incoming)
        finally:
            if incoming.exists():
                shutil.rmtree(incoming)
        return self._mod_record(manifest.id)

    def _archive_current(self, mod_id: str) -> None:
        dest = self.data_dir / "library" / mod_id
        raw = json.loads((dest / "horizon.json").read_text(encoding="utf-8"))
        manifest, _explicit = parse_manifest(raw, mod_id)
        past = self._without_version(dest, self._past_versions(mod_id), manifest.version)
        folder = self._fresh_folder(dest, manifest.version, past)
        archive = dest / "versions" / folder
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(dest / "content", archive / "content")
        shutil.copy2(dest / "horizon.json", archive / "horizon.json")
        past.append({"version": manifest.version, "folder": folder})
        self._write_past(dest, past)

    def _commit_incoming(self, dest: Path, incoming: Path) -> None:
        previous = dest / ".horizon-previous-content"
        previous_json = dest / ".horizon-previous.json"
        content = dest / "content"
        json_path = dest / "horizon.json"
        if previous.exists():
            shutil.rmtree(previous)
        if previous_json.exists():
            previous_json.unlink()
        try:
            if content.exists():
                content.rename(previous)
            (incoming / "content").rename(content)
            if json_path.exists():
                json_path.rename(previous_json)
            (incoming / "horizon.json").rename(json_path)
        except Exception:
            if not content.exists() and previous.exists():
                previous.rename(content)
            if not json_path.exists() and previous_json.exists():
                previous_json.rename(json_path)
            raise
        finally:
            if content.exists() and json_path.exists():
                if previous.exists():
                    shutil.rmtree(previous)
                if previous_json.exists():
                    previous_json.unlink()

    def _use_version(self, mod_id: str, version: str) -> dict:
        if mod_id not in self._manifests():
            raise LoaderError("That mod is not installed.")
        chosen_version = " ".join(version.split())
        if not chosen_version:
            raise LoaderError("Choose a version.")
        current = self._manifests()[mod_id]
        if chosen_version == current.version:
            return self._mod_record(mod_id)
        dest = self.data_dir / "library" / mod_id
        past = self._past_versions(mod_id)
        chosen = next((item for item in past if item["version"] == chosen_version), None)
        if chosen is None:
            raise LoaderError(f"{current.name} has no kept copy of {chosen_version}.")
        archive = dest / "versions" / chosen["folder"]
        if not (archive / "horizon.json").is_file() or not (archive / "content").is_dir():
            raise LoaderError(f"The kept copy of {chosen_version} is missing.")
        incoming = dest / ".horizon-incoming"
        if incoming.exists():
            shutil.rmtree(incoming)
        incoming.mkdir()
        try:
            shutil.copytree(archive / "content", incoming / "content")
            shutil.copy2(archive / "horizon.json", incoming / "horizon.json")
            self._archive_current(mod_id)
            self._forget_past(mod_id, chosen_version)
            self._commit_incoming(dest, incoming)
        finally:
            if incoming.exists():
                shutil.rmtree(incoming)
        return self._mod_record(mod_id)

    def _drop_version(self, mod_id: str, version: str) -> dict:
        if mod_id not in self._manifests():
            raise LoaderError("That mod is not installed.")
        chosen_version = " ".join(version.split())
        current = self._manifests()[mod_id]
        if chosen_version == current.version:
            raise LoaderError(f"{current.version} is the current version. Choose another version first, or remove the mod.")
        dest = self.data_dir / "library" / mod_id
        past = self._past_versions(mod_id)
        if not any(item["version"] == chosen_version for item in past):
            raise LoaderError(f"{current.name} has no kept copy of {chosen_version}.")
        self._write_past(dest, self._without_version(dest, past, chosen_version))
        return self._mod_record(mod_id)

    def _mod_record(self, mod_id: str) -> dict:
        manifest = self._manifests()[mod_id]
        data = manifest.to_json()
        versions = [{"version": manifest.version, "current": True}]
        for item in self._past_versions(mod_id):
            if item["version"] == manifest.version:
                continue
            versions.append({"version": item["version"], "current": False})
        data["versions"] = versions
        return data

    def _past_versions(self, mod_id: str) -> list[dict]:
        dest = self.data_dir / "library" / mod_id
        path = dest / "versions.json"
        if not path.is_file():
            return []
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        items = raw.get("past") if isinstance(raw, dict) else None
        if not isinstance(items, list):
            return []
        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue
            version = item.get("version")
            folder = item.get("folder")
            if not isinstance(version, str) or not isinstance(folder, str):
                continue
            version = " ".join(version.split())
            if not version or not self._folder_name_ok(folder):
                continue
            slot = dest / "versions" / folder
            if (slot / "horizon.json").is_file():
                rows.append({"version": version, "folder": folder})
        return rows

    def _write_past(self, dest: Path, past: list[dict]) -> None:
        (dest / "versions.json").write_text(
            json.dumps({"past": past}, indent=2) + "\n",
            encoding="utf-8",
        )

    def _without_version(self, dest: Path, past: list[dict], version: str) -> list[dict]:
        kept = []
        for item in past:
            if item["version"] != version:
                kept.append(item)
                continue
            folder = dest / "versions" / item["folder"]
            if folder.exists():
                shutil.rmtree(folder)
        return kept

    def _forget_past(self, mod_id: str, version: str) -> None:
        dest = self.data_dir / "library" / mod_id
        past = self._past_versions(mod_id)
        if any(item["version"] == version for item in past):
            self._write_past(dest, self._without_version(dest, past, version))

    def _fresh_folder(self, dest: Path, version: str, past: list[dict]) -> str:
        used = {item["folder"] for item in past}
        base = self._version_slug(version)
        if base not in used and not (dest / "versions" / base).exists():
            return base
        for number in range(2, 100):
            candidate = f"{base[:36].rstrip('._-')}-{number}"
            if candidate not in used and not (dest / "versions" / candidate).exists():
                return candidate
        raise LoaderError("Could not keep another version of this mod.")

    def _version_slug(self, version: str) -> str:
        cleaned = "".join(ch if ch.isalnum() or ch in "._+-" else "_" for ch in version).strip("._")
        return (cleaned or "version")[:40]

    def _folder_name_ok(self, name: str) -> bool:
        if not name or name in {".", ".."} or "/" in name or "\\" in name or ".." in name:
            return False
        return True

    def _with_free_id(self, manifest: Manifest, installed: dict[str, Manifest]) -> Manifest:
        base = manifest.id
        if base not in installed and not (self.data_dir / "library" / base).exists():
            return manifest
        for number in range(2, 100):
            candidate = f"{base[:60].rstrip('-')}-{number}"
            if candidate not in installed and not (self.data_dir / "library" / candidate).exists():
                return Manifest(
                    id=candidate,
                    name=manifest.name,
                    version=manifest.version,
                    author=manifest.author,
                    description=manifest.description,
                    depends=manifest.depends,
                    conflicts=manifest.conflicts,
                    load_after=manifest.load_after,
                    load_before=manifest.load_before,
                    download=manifest.download,
                    page=manifest.page,
                )
        raise LoaderError("Could not find a free mod id.")

    def _single_root(self, path: Path) -> Path:
        if (path / "horizon.json").is_file() or (path / "content").is_dir():
            return path
        children = [child for child in path.iterdir() if child.name not in {".DS_Store"}]
        dirs = [child for child in children if child.is_dir()]
        files = [child for child in children if child.is_file()]
        if len(dirs) == 1 and not files:
            return dirs[0]
        return path

    def _remove(self, mod_id: str) -> dict:
        if mod_id not in self._manifests():
            raise LoaderError("That mod is not installed.")
        if mod_id == "hebrew":
            self._state["language"] = "english"
        folder = self.data_dir / "library" / mod_id
        if folder.exists():
            shutil.rmtree(folder)
        for profile in self._state["profiles"].values():
            profile["mods"] = [item for item in profile["mods"] if item != mod_id]
        for save in self._state["saves"].values():
            save["mods"] = [item for item in save["mods"] if item != mod_id]
        self._purge_deployed(mod_id)
        active = self._state.get("activeSlot")
        save = self._state["saves"].get(str(active)) if active is not None else None
        if isinstance(save, dict) and save.get("kind") in ("vanilla", "modded") and self.game_dir is not None:
            try:
                self._deploy(int(active))
            except LoaderError:
                pass
        return {"id": mod_id}

    def _purge_deployed(self, mod_id: str) -> None:
        mods_dir = self._mods_dir_if_set()
        if mods_dir is None or not mods_dir.is_dir():
            return
        for child in list(mods_dir.iterdir()):
            if not is_managed(child):
                continue
            try:
                marker = json.loads((child / ".horizon-loader.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if marker.get("modId") == mod_id:
                shutil.rmtree(child)
        manifest = read_deploy_manifest(mods_dir)
        if manifest and mod_id in manifest.get("mods", []):
            manifest["mods"] = [item for item in manifest["mods"] if item != mod_id]
            manifest["folders"] = [
                folder for folder in manifest.get("folders", []) if not folder.endswith("_" + mod_id)
            ]
            manifest["signature"] = ""
            (mods_dir / ".horizon-deploy.json").write_text(
                json.dumps(manifest, indent=2) + "\n",
                encoding="utf-8",
            )

    def _import_unmanaged(self, folder_name: str) -> dict:
        if (
            not isinstance(folder_name, str)
            or not folder_name
            or folder_name in {".", ".."}
            or "/" in folder_name
            or "\\" in folder_name
        ):
            raise LoaderError("That folder is not an unmanaged mod.")
        mods_dir = self._mods_dir()
        source = mods_dir / folder_name
        if not source.is_dir() or is_managed(source) or folder_name.startswith("."):
            raise LoaderError("That folder is not an unmanaged mod.")
        installed = self._install(source)
        quarantine = self.data_dir / "quarantine" / folder_name
        quarantine.parent.mkdir(parents=True, exist_ok=True)
        if quarantine.exists():
            shutil.rmtree(quarantine)
        try:
            shutil.move(str(source), str(quarantine))
        except OSError as exc:
            copied = self.data_dir / "library" / installed["id"]
            if copied.exists():
                shutil.rmtree(copied)
            raise LoaderError("The mod was read, but it could not be moved out of the game folder.") from exc
        return installed

    def _create_profile(self, name: str, mods: list[str] | None) -> dict:
        clean = clean_label(name, "profile")
        ordered, _warnings = self._checked(list(mods or []))
        profile_id = slugify(clean)
        profiles = self._state["profiles"]
        if profile_id in profiles or not ID_RE.fullmatch(profile_id):
            base = profile_id if ID_RE.fullmatch(profile_id) else "profile"
            profile_id = ""
            for number in range(2, 100):
                candidate = f"{base[:60].rstrip('-')}-{number}"
                if candidate not in profiles:
                    profile_id = candidate
                    break
            if not profile_id:
                raise LoaderError("Could not find a free profile id.")
        record = {"id": profile_id, "name": clean, "mods": ordered}
        profiles[profile_id] = record
        return record

    def _profile(self, profile_id: str) -> dict:
        profile = self._state["profiles"].get(profile_id)
        if not isinstance(profile, dict):
            raise LoaderError("That profile does not exist.")
        return profile

    def _checked(self, mods: list[str]) -> tuple[list[str], list[str]]:
        manifests = self._manifests()
        problems = hard_problems(manifests, mods)
        if problems:
            raise LoaderError(problems[0])
        return resolve_order(mods, manifests)

    def _move(self, mods: list[str], mod_id: str, direction: int) -> list[str]:
        if direction not in (-1, 1):
            raise LoaderError("Move a mod earlier or later.")
        if mod_id not in mods:
            raise LoaderError("Turn this mod on before changing its order.")
        index = mods.index(mod_id)
        target = index + direction
        if target < 0 or target >= len(mods):
            return list(mods)
        updated = list(mods)
        updated[index], updated[target] = updated[target], updated[index]
        ordered, warnings = resolve_order(updated, self._manifests())
        if ordered == list(mods):
            message = warnings[0] if warnings else "That order is fixed by the mods' load rules."
            raise LoaderError(message)
        return ordered

    def _assign_save(
        self,
        slot: int,
        kind: str,
        name: str | None,
        profile_id: str | None,
        new_profile_name: str | None,
        mods: list[str] | None,
        keep: bool,
    ) -> dict:
        check_slot(slot)
        if kind not in ("vanilla", "modded"):
            raise LoaderError("Choose vanilla or modded.")
        key = str(slot)
        existing = self._state["saves"].get(key)
        if name is None:
            chosen = existing["name"] if isinstance(existing, dict) and existing.get("name") else f"Save {slot}"
        else:
            chosen = clean_label(name, "save")
        if kind == "vanilla":
            record = {
                "slot": slot,
                "name": chosen,
                "kind": "vanilla",
                "profileId": existing.get("profileId") if isinstance(existing, dict) else None,
                "mods": list(existing.get("mods", [])) if isinstance(existing, dict) else [],
            }
        else:
            chosen_ways = [bool(profile_id), bool(new_profile_name), bool(keep)]
            if sum(1 for way in chosen_ways if way) != 1:
                raise LoaderError("Choose one profile for this modded save.")
            if keep:
                if not isinstance(existing, dict):
                    raise LoaderError("This save has no mods to keep.")
                ordered, _warnings = self._checked(list(existing.get("mods", [])))
                record = {
                    "slot": slot,
                    "name": chosen,
                    "kind": "modded",
                    "profileId": existing.get("profileId"),
                    "mods": ordered,
                }
            elif new_profile_name:
                profile = self._create_profile(new_profile_name, mods or [])
                record = {
                    "slot": slot,
                    "name": chosen,
                    "kind": "modded",
                    "profileId": profile["id"],
                    "mods": list(profile["mods"]),
                }
            else:
                profile = self._profile(profile_id or "")
                ordered, _warnings = self._checked(list(profile["mods"]))
                record = {
                    "slot": slot,
                    "name": chosen,
                    "kind": "modded",
                    "profileId": profile["id"],
                    "mods": ordered,
                }
        self._state["saves"][key] = record
        self._state["activeSlot"] = slot
        return record

    def _share_join(self, slot: int) -> dict:
        save = self._require_save(slot)
        kind = save.get("kind")
        if kind not in ("vanilla", "modded"):
            raise LoaderError("Choose vanilla or modded for this save before sharing it.")
        manifests = self._manifests()
        mods = []
        if kind == "modded":
            for mod_id in list(save.get("mods") or []):
                manifest = manifests.get(mod_id)
                mods.append(
                    {
                        "id": mod_id,
                        "name": manifest.name if manifest else mod_id,
                        "version": manifest.version if manifest else "0",
                        "download": manifest.download if manifest else "",
                        "page": manifest.page if manifest else "",
                    }
                )
        card = decode_join_card(
            encode_join_card({"name": save.get("name") or f"Save {slot}", "mods": mods})
        )
        return {"code": encode_join_card(card), "name": card["name"], "mods": card["mods"]}

    def _describe_join(self, card: dict) -> dict:
        manifests = self._manifests()
        wanted = [mod["id"] for mod in card["mods"]]
        entries = []
        missing = []
        notes = []
        for mod in card["mods"]:
            installed = manifests.get(mod["id"])
            entry = {
                "id": mod["id"],
                "name": installed.name if installed else mod["name"],
                "version": mod["version"],
                "yourVersion": installed.version if installed else "",
                "download": "" if installed else mod["download"],
                "page": "" if installed else mod["page"],
                "status": "installed" if installed else "missing",
            }
            if installed and installed.version != mod["version"]:
                notes.append(
                    f"Your {installed.name} is {installed.version}. "
                    f"Your friend has {mod['version']} turned on."
                )
            entries.append(entry)
            if installed is None:
                missing.append(entry)
        block = ""
        if not missing and wanted:
            problems = hard_problems(manifests, wanted)
            if problems:
                block = problems[0]
        saves = []
        for key, record in self._state["saves"].items():
            if not str(key).isdigit() or not isinstance(record, dict):
                continue
            slot = int(key)
            if slot < SLOT_MIN or slot > SLOT_MAX:
                continue
            saves.append(
                {
                    "slot": slot,
                    "name": record.get("name") or f"Save {slot}",
                    "kind": record.get("kind") or "",
                    "mods": list(record.get("mods") or []),
                }
            )
        busy = self._busy_slots()
        return {
            "name": card["name"],
            "vanilla": not wanted,
            "mods": entries,
            "missing": missing,
            "ready": match_saves(wanted, saves),
            "emptySlots": [slot for slot in range(SLOT_MIN, SLOT_MAX + 1) if slot not in busy],
            "block": block,
            "notes": notes,
        }

    def _create_join_save(self, code: str, slot: int, name: str | None) -> dict:
        card = decode_join_card(code)
        plan = self._describe_join(card)
        if plan["missing"]:
            raise LoaderError("Install the missing mods before creating this save.")
        if plan["block"]:
            raise LoaderError(plan["block"])
        check_slot(slot)
        if slot in self._busy_slots():
            raise LoaderError("That slot already has a save.")
        label = clean_label(name or card["name"] or "Friends", "save")
        wanted = [mod["id"] for mod in card["mods"]]
        if not wanted:
            self._assign_save(slot, "vanilla", label, None, None, None, False)
        else:
            self._assign_save(slot, "modded", label, None, label, wanted, False)
        return self._describe_join(card)

    def _align_join_save(self, code: str, slot: int) -> dict:
        card = decode_join_card(code)
        wanted = [mod["id"] for mod in card["mods"]]
        save = self._require_save(slot)
        saves = [
            {
                "slot": slot,
                "name": save.get("name") or "",
                "kind": save.get("kind") or "",
                "mods": list(save.get("mods") or []),
            }
        ]
        if not match_saves(wanted, saves):
            raise LoaderError("That save does not have the same mods turned on.")
        if wanted and save.get("kind") == "modded":
            ordered, _warnings = self._checked(wanted)
            save["mods"] = ordered
        return self._describe_join(card)

    def _download_join_mod(self, code: str, mod_id: str) -> dict:
        card = decode_join_card(code)
        entry = next((mod for mod in card["mods"] if mod["id"] == mod_id), None)
        if entry is None:
            raise LoaderError("That mod is not on your friend's list.")
        if not entry["download"]:
            if entry["page"]:
                raise LoaderError(f"Open the page for {entry['name']} and download it yourself.")
            raise LoaderError(f"Ask your friend for {entry['name']}. This list has no link.")
        self._install_downloaded_zip(entry["download"], mod_id, entry["name"])
        return self._describe_join(card)

    def _catalog(self) -> list[dict]:
        merged: dict[str, dict] = {}
        for item in built_in_mods():
            merged[item["id"]] = dict(item)
        extra = self._state.get("registered") or []
        if isinstance(extra, list):
            for item in extra:
                if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                    continue
                current = merged.get(
                    item["id"],
                    {"id": item["id"], "name": item["id"], "description": "", "kind": "mod"},
                )
                for key in ("name", "description", "download", "page", "kind", "where", "run", "notes", "version"):
                    if item.get(key):
                        current[key] = item[key]
                current.setdefault("kind", "mod")
                current.setdefault("where", "")
                current.setdefault("run", "")
                current.setdefault("notes", "")
                current.setdefault("version", "")
                current.setdefault("download", "")
                current.setdefault("page", "")
                merged[item["id"]] = current
        installed = self._manifests()
        rows = []
        for mod_id, item in merged.items():
            rows.append(
                {
                    "id": mod_id,
                    "name": item.get("name") or mod_id,
                    "description": item.get("description") or "",
                    "kind": item.get("kind") or "mod",
                    "where": item.get("where") or "",
                    "run": item.get("run") or "",
                    "notes": item.get("notes") or "",
                    "version": item.get("version") or "",
                    "installedVersion": installed[mod_id].version if mod_id in installed else "",
                    "download": item.get("download") or "",
                    "page": item.get("page") or "",
                    "installed": mod_id in installed,
                }
            )
        rows.sort(key=lambda item: item["name"].lower())
        return rows

    def _register_mod(self, name: str, download: str, page: str, mod_id: str) -> dict:
        clean_name = clean_label(name, "mod")
        chosen = mod_id.strip() if isinstance(mod_id, str) else ""
        if not chosen:
            chosen = slugify(clean_name)
        if not ID_RE.fullmatch(chosen):
            raise LoaderError("That mod id cannot be used.")
        zip_link = clean_link(download, "download", https_only=True)
        page_link = clean_link(page, "page", https_only=False)
        if not zip_link and not page_link:
            raise LoaderError("Add a download link or a page link.")
        record = {
            "id": chosen,
            "name": clean_name,
            "description": "",
            "download": zip_link,
            "page": page_link,
        }
        known = built_in_mods()
        for item in known:
            if item["id"] == chosen and not record["description"]:
                record["description"] = item["description"]
        stored = [item for item in self._state.get("registered") or [] if isinstance(item, dict) and item.get("id") != chosen]
        stored.append(record)
        self._state["registered"] = stored
        return next(item for item in self._catalog() if item["id"] == chosen)

    def _download_registered(self, mod_id: str) -> dict:
        entry = next((item for item in self._catalog() if item["id"] == mod_id), None)
        if entry is None:
            raise LoaderError("That mod is not registered.")
        if entry["installed"]:
            raise LoaderError(f"{entry['name']} is already in the library.")
        if entry.get("kind") != "mod":
            place = entry.get("where") or "It does not belong in the mod library."
            raise LoaderError(f"{entry['name']} does not go in the mod library. {place}")
        if not entry["download"]:
            if entry["page"]:
                raise LoaderError(f"Open the page for {entry['name']} and download it yourself.")
            raise LoaderError(f"{entry['name']} has no download link yet.")
        installed = self._install_downloaded_zip(entry["download"], mod_id, entry["name"])
        return installed

    def _install_downloaded_zip(self, url: str, mod_id: str, expected_name: str) -> dict:
        if mod_id in self._manifests():
            raise LoaderError(f"{expected_name} is already installed.")
        data = self._fetch(url)
        if len(data) > MAX_ZIP_BYTES:
            raise LoaderError("That download is too large.")
        if not data.startswith(b"PK"):
            raise LoaderError("That download is not a mod zip.")
        with tempfile.TemporaryDirectory(prefix="horizon-fetch-") as temporary:
            root = Path(temporary)
            archive = root / "mod.zip"
            archive.write_bytes(data)
            extracted = root / "out"
            safe_extract(archive, extracted)
            folder = self._single_root(extracted)
            peeked, explicit = self._peek_manifest(folder)
            if explicit and peeked.id != mod_id:
                raise LoaderError(f"That download is {peeked.name}, not {expected_name}.")
            installed = self._install(folder)
        if installed["id"] != mod_id:
            self._remove(installed["id"])
            raise LoaderError(f"That download is {installed['name']}, not {expected_name}.")
        return installed

    def _peek_manifest(self, path: Path) -> tuple[Manifest, bool]:
        manifest_path = path / "horizon.json"
        if manifest_path.is_file():
            try:
                raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise LoaderError("horizon.json could not be read.") from exc
            return parse_manifest(raw, path.name)
        return parse_manifest({}, path.name)

    def _fetch(self, url: str) -> bytes:
        if self._fetcher is None:
            return fetch_https(url)
        try:
            data = self._fetcher(url)
        except LoaderError:
            raise
        except Exception as exc:
            raise LoaderError("The download did not finish.") from exc
        if not isinstance(data, (bytes, bytearray)):
            raise LoaderError("The download did not finish.")
        return bytes(data)

    def _busy_slots(self) -> set[int]:
        busy: set[int] = set()
        for key in self._state["saves"]:
            if str(key).isdigit():
                slot = int(key)
                if SLOT_MIN <= slot <= SLOT_MAX:
                    busy.add(slot)
        found, _error = self._found_saves()
        busy.update(slot for slot in found if SLOT_MIN <= slot <= SLOT_MAX)
        return busy

    def _require_save(self, slot: int) -> dict:
        check_slot(slot)
        save = self._state["saves"].get(str(slot))
        if not isinstance(save, dict):
            raise LoaderError("This slot has no save yet.")
        return save

    def _require_modded(self, slot: int) -> dict:
        save = self._require_save(slot)
        if save.get("kind") == "vanilla":
            raise LoaderError("This save is vanilla, so its mods stay off.")
        if save.get("kind") != "modded":
            raise LoaderError("Choose vanilla or modded for this save first.")
        return save

    def _set_listed_mod(self, mods: list[str], mod_id: str, enabled: bool) -> list[str]:
        if mod_id not in self._manifests():
            raise LoaderError("That mod is not installed.")
        updated = list(mods)
        if enabled and mod_id not in updated:
            updated.append(mod_id)
        if not enabled:
            updated = [item for item in updated if item != mod_id]
        ordered, _warnings = self._checked(updated)
        return ordered

    def _set_profile_mod(self, profile_id: str, mod_id: str, enabled: bool) -> dict:
        profile = self._profile(profile_id)
        profile["mods"] = self._set_listed_mod(list(profile["mods"]), mod_id, enabled)
        return dict(profile)

    def _set_save_mod(self, slot: int, mod_id: str, enabled: bool) -> dict:
        save = self._require_modded(slot)
        save["mods"] = self._set_listed_mod(list(save["mods"]), mod_id, enabled)
        return dict(save)

    def _mods_dir(self) -> Path:
        if self.game_dir is None:
            raise LoaderError("The game folder is not set.")
        gamedata = self.game_dir / "GAMEDATA"
        if not gamedata.is_dir():
            raise LoaderError("The game folder has no GAMEDATA directory.")
        mods = gamedata / "MODS"
        mods.mkdir(exist_ok=True)
        return mods

    def _mods_dir_if_set(self) -> Path | None:
        if self.game_dir is None:
            return None
        mods = self.game_dir / "GAMEDATA" / "MODS"
        if not mods.is_dir():
            return None
        return mods

    def _deploy(self, slot: int | None) -> dict:
        chosen = self._state.get("activeSlot") if slot is None else slot
        if chosen is None:
            raise LoaderError("Select a save.")
        save = self._require_save(int(chosen))
        if save.get("kind") not in ("vanilla", "modded"):
            raise LoaderError("Choose vanilla or modded for this save before deploying.")
        manifests = self._manifests()
        if save["kind"] == "modded":
            problems = hard_problems(manifests, list(save["mods"]))
            if problems:
                raise LoaderError(problems[0])
        order = self._deploy_order(save, strict=True)
        result = deploy_to(
            self._mods_dir(),
            self.data_dir / "library",
            order,
            int(save["slot"]),
            save["kind"],
            self._language(),
            self.data_dir / "hebrew-cache.jsonl",
        )
        self._state["activeSlot"] = int(save["slot"])
        return result

    def _found_saves(self) -> tuple[dict[int, list[str]], str]:
        if self.save_dir is None:
            return {}, ""
        if not self.save_dir.is_dir():
            return {}, "The save folder does not exist."
        found: dict[int, list[str]] = {}
        try:
            entries = sorted(self.save_dir.iterdir(), key=lambda item: item.name)
        except OSError:
            return {}, "The save folder could not be read."
        for path in entries:
            if not path.is_file():
                continue
            slot = slot_from_save_filename(path.name)
            if slot is None:
                continue
            found.setdefault(slot, []).append(path.name)
        return found, ""

    def _language(self) -> str:
        if self._state.get("language") == "hebrew":
            return "hebrew"
        return "english"

    def _with_hebrew(self, order: list[str], strict: bool) -> list[str]:
        if self._language() != "hebrew":
            return list(order)
        if "hebrew" not in self._manifests():
            if strict:
                raise LoaderError("Install the Hebrew mod before choosing Hebrew.")
            return list(order)
        if "hebrew" in order:
            return list(order)
        return list(order) + ["hebrew"]

    def _deploy_order(self, save: dict, strict: bool) -> list[str]:
        if save.get("kind") == "modded":
            order, _warnings = resolve_order(list(save.get("mods") or []), self._manifests())
        else:
            order = []
        return self._with_hebrew(order, strict)

    def _planned_signature(self, save: dict) -> str:
        kind = "modded" if save.get("kind") == "modded" else "vanilla"
        order = self._deploy_order(save, strict=False)
        planned, _overrides = plan_deployment(self.data_dir / "library", order)
        hashed = [(mod_id, rel, hash_file(path)) for mod_id, rel, path in planned]
        return signature(kind, hashed, self._language())

    def _selection_notes(self, mods: list[str]) -> tuple[list[str], list[str]]:
        manifests = self._manifests()
        errors = hard_problems(manifests, mods)
        present = [mod_id for mod_id in mods if mod_id in manifests]
        order, warnings = resolve_order(present, manifests)
        files = {
            mod_id: {rel for rel, _path in iter_payload_files(self.data_dir / "library" / mod_id / "content")}
            for mod_id in order
        }
        _skips, overrides = file_overrides(order, files) if order else ({}, [])
        names = {mod_id: manifests[mod_id].name for mod_id in order}
        for item in overrides:
            warnings.append(
                f"{names[item['winner']]} and {names[item['loser']]} both ship {item['path']}. "
                f"{names[item['winner']]} is later, so its file loads."
            )
        return errors, warnings

    def _view(self) -> dict:
        manifests = self._manifests()
        found, save_error = self._found_saves()
        mods = [
            self._mod_record(mod_id)
            for mod_id, _manifest in sorted(manifests.items(), key=lambda item: item[1].name.lower())
        ]
        profiles = []
        for profile_id, profile in sorted(self._state["profiles"].items(), key=lambda item: item[1].get("name", "").lower()):
            errors, warnings = self._selection_notes(list(profile.get("mods") or []))
            profiles.append(
                {
                    "id": profile_id,
                    "name": profile.get("name") or profile_id,
                    "mods": list(profile.get("mods") or []),
                    "errors": errors,
                    "warnings": warnings,
                }
            )
        numbers = set(range(1, VISIBLE_SLOTS + 1))
        numbers.update(int(key) for key in self._state["saves"] if str(key).isdigit())
        numbers.update(found)
        saves = []
        for slot in sorted(number for number in numbers if 1 <= number <= 15):
            record = self._state["saves"].get(str(slot))
            files = found.get(slot, [])
            if isinstance(record, dict):
                kind = record.get("kind") or "unclassified"
                name = record.get("name") or f"Save {slot}"
                profile_id = record.get("profileId")
                mod_list = list(record.get("mods") or [])
            elif files:
                kind = "unclassified"
                name = f"Save {slot}"
                profile_id = None
                mod_list = []
            else:
                kind = "empty"
                name = ""
                profile_id = None
                mod_list = []
            profile = self._state["profiles"].get(profile_id) if profile_id else None
            profile_name = profile.get("name") if isinstance(profile, dict) else ""
            drifted = bool(
                kind == "modded"
                and profile_id
                and isinstance(profile, dict)
                and list(profile.get("mods") or []) != mod_list
            )
            if kind == "modded":
                errors, warnings = self._selection_notes(mod_list)
            else:
                errors, warnings = [], []
            saves.append(
                {
                    "slot": slot,
                    "name": name,
                    "kind": kind,
                    "profileId": profile_id,
                    "profileName": profile_name,
                    "profileMissing": bool(profile_id) and not isinstance(profile, dict),
                    "drifted": drifted,
                    "mods": mod_list,
                    "present": bool(files),
                    "files": files,
                    "warnings": warnings,
                    "errors": errors,
                }
            )
        mods_dir = self._mods_dir_if_set()
        deployed = read_deploy_manifest(mods_dir) if mods_dir else None
        unmanaged = list_unmanaged(mods_dir) if mods_dir else []
        active = self._state.get("activeSlot")
        active_save = next((item for item in saves if item["slot"] == active), None)
        needs_deploy = False
        if active_save and active_save["kind"] in ("vanilla", "modded"):
            record = self._state["saves"].get(str(active))
            planned = self._planned_signature(record) if isinstance(record, dict) else ""
            current = deployed.get("signature") if deployed else ""
            needs_deploy = planned != current
        launch = self._state.get("launchCommand") or []
        return {
            "gameDir": str(self.game_dir) if self.game_dir else "",
            "saveDir": str(self.save_dir) if self.save_dir else "",
            "saveError": save_error,
            "activeSlot": active,
            "mods": mods,
            "profiles": profiles,
            "saves": saves,
            "deployed": deployed,
            "unmanaged": unmanaged,
            "needsDeploy": needs_deploy,
            "launchCommand": shlex.join(launch) if all(isinstance(part, str) for part in launch) else "",
            "libraryDir": str(self.data_dir / "library"),
            "registered": self._catalog(),
            "language": self._language(),
            "loaderVersion": read_version(),
        }


def format_status(view: dict) -> str:
    lines = []
    active = view.get("activeSlot")
    saves = {item["slot"]: item for item in view.get("saves") or []}
    save = saves.get(active)
    labels = {"vanilla": "Vanilla", "modded": "Modded", "unclassified": "Unanswered", "empty": "Empty"}
    if save and save["kind"] not in ("empty",):
        lines.append(f"Active save: {save['slot']} {save['name']} ({labels.get(save['kind'], save['kind'])})")
        if save["kind"] == "modded":
            lines.append("Mods on this save: " + (", ".join(save["mods"]) or "none"))
        elif save["kind"] == "vanilla":
            lines.append("Mods on this save: none")
        else:
            lines.append("Choose vanilla or modded for this save.")
    else:
        lines.append("Active save: none")
    lines.append("Language: " + ("Hebrew" if view.get("language") == "hebrew" else "English"))
    deployed = view.get("deployed")
    if deployed:
        mods = ", ".join(deployed.get("mods") or []) or "no mods"
        lines.append(f"In the game folder: {deployed.get('kind', '')} save {deployed.get('slot', '')} ({mods})")
    else:
        lines.append("In the game folder: nothing deployed by the loader")
    if view.get("needsDeploy"):
        lines.append("Deploy this save, then quit the game completely and start it again.")
    unmanaged = view.get("unmanaged") or []
    labels = []
    for item in unmanaged:
        if isinstance(item, dict):
            labels.append(str(item.get("name") or ""))
        else:
            labels.append(str(item))
    labels = [label for label in labels if label]
    if labels:
        lines.append("Still loaded for every save: " + ", ".join(labels))
    return "\n".join(lines)
