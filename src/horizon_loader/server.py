"""Local options page. It listens on 127.0.0.1 only."""

from __future__ import annotations

import json
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from horizon_loader.files import MAX_ZIP_BYTES
from horizon_loader.loader import Loader
from horizon_loader.model import LoaderError
from horizon_loader.selfupdate import arm_restart

UI_PATH = Path(__file__).resolve().parent / "ui" / "index.html"
MAX_BODY = 1_000_000


class LoaderServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], loader: Loader) -> None:
        self.loader = loader
        super().__init__(address, LoaderHandler)


class LoaderHandler(BaseHTTPRequestHandler):
    server: LoaderServer

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            self._send(200, {"ok": True, "state": self.server.loader.view()})
            return
        if path in ("/", "/index.html"):
            body = UI_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        self._send(404, {"ok": False, "error": "Not found."})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/upload":
            self._upload()
            return
        if path != "/api/action":
            self._send(404, {"ok": False, "error": "Not found."})
            return
        if self.headers.get("X-Horizon-Loader") != "1":
            self._send(403, {"ok": False, "error": "Open this page from the loader."})
            return
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > MAX_BODY:
            self._send(400, {"ok": False, "error": "That request is too large."})
            return
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except json.JSONDecodeError:
            self._send(400, {"ok": False, "error": "The request was not valid."})
            return
        if not isinstance(body, dict):
            self._send(400, {"ok": False, "error": "The request was not valid."})
            return
        try:
            result = perform(self.server.loader, body)
        except LoaderError as exc:
            self._send(400, {"ok": False, "error": str(exc), "state": self.server.loader.view()})
            return
        except (TypeError, ValueError):
            self._send(400, {"ok": False, "error": "The request was missing a field.", "state": self.server.loader.view()})
            return
        self._finish(result)

    def log_message(self, fmt: str, *args) -> None:
        return

    def _upload(self) -> None:
        """Install a zip the player already has. The file is not kept or served."""
        if self.headers.get("X-Horizon-Loader") != "1":
            self._send(403, {"ok": False, "error": "Open this page from the loader."})
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = 0
        name = Path(self.headers.get("X-Horizon-Filename") or "mod.zip").name
        if length <= 0 or length > MAX_ZIP_BYTES or not name.lower().endswith(".zip") or name.startswith("."):
            self._drain(max(length, 0))
            self._send(400, {"ok": False, "error": "Choose a zip you already downloaded."})
            return
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(prefix="horizon-upload-", suffix=".zip", delete=False) as handle:
                temporary = Path(handle.name)
                remaining = length
                while remaining:
                    chunk = self.rfile.read(min(256 * 1024, remaining))
                    if not chunk:
                        break
                    handle.write(chunk)
                    remaining -= len(chunk)
            if remaining:
                raise LoaderError("The upload did not finish.")
            if self.headers.get("X-Horizon-Role") == "loader-update":
                result = self.server.loader.update_self(temporary)
            else:
                result = self.server.loader.install(temporary)
        except LoaderError as exc:
            self._send(400, {"ok": False, "error": str(exc), "state": self.server.loader.view()})
            return
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()
        self._finish(result)

    def _finish(self, result: object) -> None:
        payload = {"ok": True, "state": self.server.loader.view()}
        if isinstance(result, dict):
            payload["result"] = result
        self._send(200, payload)
        if isinstance(result, dict) and result.get("restart"):
            arm_restart(self.server)

    def _drain(self, length: int) -> None:
        remaining = length
        while remaining > 0:
            chunk = self.rfile.read(min(256 * 1024, remaining))
            if not chunk:
                break
            remaining -= len(chunk)

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def _slot(body: dict) -> int:
    value = body.get("slot")
    if isinstance(value, bool) or not isinstance(value, int):
        raise LoaderError("Save slots are 1 to 15.")
    return value


def _enabled(body: dict) -> bool:
    value = body.get("enabled")
    if not isinstance(value, bool):
        raise LoaderError("The request was missing a field.")
    return value


def _mods(body: dict) -> list[str] | None:
    mods = body.get("mods")
    if mods is None:
        return None
    if not isinstance(mods, list) or not all(isinstance(item, str) for item in mods):
        raise LoaderError("The request was missing a field.")
    return mods


def _direction(body: dict) -> int:
    value = body.get("direction")
    if isinstance(value, bool) or value not in (-1, 1):
        raise LoaderError("Move a mod earlier or later.")
    return value


def perform(loader: Loader, body: dict):
    op = body.get("op")
    if op == "install":
        return loader.install(Path(str(body.get("path") or "")))
    if op == "remove":
        return loader.remove(str(body.get("modId") or ""))
    if op == "updateLoader":
        return loader.update_self(Path(str(body.get("path") or "")))
    if op == "useVersion":
        return loader.use_version(str(body.get("modId") or ""), str(body.get("version") or ""))
    if op == "dropVersion":
        return loader.drop_version(str(body.get("modId") or ""), str(body.get("version") or ""))
    if op == "importUnmanaged":
        return loader.import_unmanaged(str(body.get("folder") or ""))
    if op == "createProfile":
        return loader.create_profile(str(body.get("name") or ""), _mods(body))
    if op == "renameProfile":
        return loader.rename_profile(str(body.get("profileId") or ""), str(body.get("name") or ""))
    if op == "deleteProfile":
        loader.delete_profile(str(body.get("profileId") or ""))
        return {"deleted": body.get("profileId")}
    if op == "duplicateProfile":
        return loader.duplicate_profile(str(body.get("profileId") or ""))
    if op == "setProfileMod":
        return loader.set_profile_mod(str(body.get("profileId") or ""), str(body.get("modId") or ""), _enabled(body))
    if op == "moveProfileMod":
        return loader.move_profile_mod(str(body.get("profileId") or ""), str(body.get("modId") or ""), _direction(body))
    if op == "assignSave":
        return loader.assign_save(
            _slot(body),
            str(body.get("kind") or ""),
            body.get("name") if isinstance(body.get("name"), str) else None,
            body.get("profileId") if isinstance(body.get("profileId"), str) else None,
            body.get("newProfileName") if isinstance(body.get("newProfileName"), str) else None,
            _mods(body),
            body.get("keep") is True,
        )
    if op == "setSaveMod":
        return loader.set_save_mod(_slot(body), str(body.get("modId") or ""), _enabled(body))
    if op == "moveSaveMod":
        return loader.move_save_mod(_slot(body), str(body.get("modId") or ""), _direction(body))
    if op == "enableAll":
        return loader.enable_all(_slot(body))
    if op == "disableAll":
        return loader.disable_all(_slot(body))
    if op == "applyProfile":
        return loader.apply_profile(_slot(body), str(body.get("profileId") or ""))
    if op == "selectSave":
        loader.select_save(_slot(body))
        return {"slot": _slot(body)}
    if op == "deploy":
        slot = body.get("slot")
        return loader.deploy(slot if isinstance(slot, int) and not isinstance(slot, bool) else None)
    if op == "launch":
        slot = body.get("slot")
        return loader.launch(slot if isinstance(slot, int) and not isinstance(slot, bool) else None)
    if op == "setLaunchCommand":
        loader.set_launch_command(str(body.get("command") or ""))
        return {"command": str(body.get("command") or "")}
    if op == "shareJoin":
        return loader.share_join(_slot(body))
    if op == "readJoin":
        return loader.read_join(_code(body))
    if op == "downloadJoinMod":
        return loader.download_join_mod(_code(body), str(body.get("modId") or ""))
    if op == "registerMod":
        return loader.register_mod(
            str(body.get("name") or ""),
            body.get("download") if isinstance(body.get("download"), str) else "",
            body.get("page") if isinstance(body.get("page"), str) else "",
            body.get("modId") if isinstance(body.get("modId"), str) else "",
        )
    if op == "downloadRegistered":
        return loader.download_registered(str(body.get("modId") or ""))
    if op == "createJoinSave":
        name = body.get("name")
        if name is not None and not isinstance(name, str):
            raise LoaderError("The request was missing a field.")
        return loader.create_join_save(_code(body), _slot(body), name)
    if op == "alignJoinSave":
        return loader.align_join_save(_code(body), _slot(body))
    if op == "setLanguage":
        language = body.get("language")
        if not isinstance(language, str):
            raise LoaderError("Choose English or Hebrew.")
        return loader.set_language(language)
    raise LoaderError("That action is not part of the loader.")


def _code(body: dict) -> str:
    code = body.get("code")
    if not isinstance(code, str) or not code.strip():
        raise LoaderError("Paste the join code from your friend.")
    return code
