# NMS Null Horizon Mod — Context / Handoff

_Last updated: 2026-11-30 16:50 (Cursor: slow sweep, crew evacuation, lattice counterattack)_

## What this is
An AI-NPC + interactive branching quest mod for **No Man's Sky** running on Nimrod's **Linux Mint** gaming PC under Steam Proton. Three core components:

1. **Data mod** (missions + text): `GAMEDATA/MODS/NullHorizon/` → `LOCTABLE.MXML` + compiled `METADATA/SIMULATION/MISSIONS/TABLES/MODMISSIONTABLE.MBIN`.
2. **Proxy DLL** `Binaries/xinput9_1_0.dll` (loaded via `WINEDLLOVERRIDES="xinput9_1_0=n,b"` in Steam Launch Options). Hooks `cTkLanguageManager::GetText` (RVA `0x2c493b0`) and `GetTextCStr` (RVA `0x2c49580`) for NMS **buildid 26924890**. Features built-in FNV-1a ID matching for 6,610 dialogue IDs, automatic branch detection + disk persistence (`null_horizon_branch.txt`), in-memory LRU rewrite caching, and built-in fallback loc strings (`g_nh_loc[]`).
3. **AI daemon** `src/null_horizon/ai_server.py` on `127.0.0.1:17420`, backed by local GPU **Ollama** (`qwen2.5:1.5b`, CUDA on RTX 2070 SUPER, `num_ctx=1024`, `keep_alive=-1`). Rewrites NPC speech in ~200–300 ms based on species identity and the player's chosen survival protocol (Escape vs Stand & Fight).

---

## Machines & Infrastructure

| Environment | Details |
|---|---|
| **Mac (Development)** | `/Users/goldendreamers/quest/NMS_NullHorizonMod` |
| **Linux Mint Host** | Home gaming PC (RTX 2070 SUPER 8 GB). Address and login are not written here. |
| **NMS Directory** | Steam `common/No Man's Sky` on that PC. |
| **Active Save Directory** | Proton prefix save folder for this Steam account. The account id is not written here. |
| **Remote Project Sync** | `~/nms_mod_work/project` |
| **Tooling on Remote** | `.NET 8`, `MBINCompiler v7.15.0-pre1`, `HGPAKtool 1.1.3`, `Zig 0.14.1`, `Ollama v0.40.19`, python venv (`lz4`, `pillow`, `python-xlib`, `capstone`, `pefile`) |
| **Service Ports** | Ollama: `127.0.0.1:11434`, AI Server: `127.0.0.1:17420` |
| **Live Hook Log** | `Binaries/null_horizon_hook.log` |
| **Persisted Branch File** | `Binaries/null_horizon_branch.txt` (`escape` / `fight` / `undecided`) |

---

## 2026-11-30 16:27 live check (creative save)

The log shows **Null Horizon: Ghost Run** pinned after Change Protocol, with the shelter and station steps in real text. **Change Protocol** ("The choice stays open") and **Field Structures** ("Marks on the frontier") stay in the secondary list. The hook logged `Branch locked & persisted: ESCAPE (Ghost Run) via NH_SW_RES_ESCAPE`.

Direct contact is `http://127.0.0.1:17420/talk` on the gaming PC. The traveler can type or use the Talk button. Memory is `~/nms_mod_work/state/traveler_memory.json`. The contact keeps a name and recent lines, gives one general direction, and mentions one procedural rumor.

Running still draws hunters. `NH_PURSUE` sends three single ships with a long gap between them (the null interval). Sable calls the first gap borrowed quiet. She is `NH_SABLE`, clerk of the margin, and she keeps a paper file the lattice does not get. After the haven, shelter, and station steps, `NH_EVAC` has Sable stamp a manifest, sends the crew to a radio-mast muster buoy, then puts Iris, Keel, and Vess on one hull for a warp to a new star system, which the crew calls a quiet star. Standing and fighting still ends in `NH_SWARM`: the lattice speaks, refiles you after each wave it loses, and each heavier wave has to be destroyed. `NH_FINALE` remains the sanctuary gate after either ending. Extra ground marks, orbital marks, and the crew hails are `NH_SITES`, `NH_ORBIT`, `NH_NPC_IRIS`, `NH_NPC_KEEL`, and `NH_NPC_VESS`.

## Quest Architecture & Branching (Both Paths Verified Live)

The quest system replaces the old linear mission dump with **a single starting mission** that branches via player choice:

```
                          [NH_ACT1_AWAKEN]
                     "Null Horizon: The Ultimatum"
                      (AutoStart="AllModes")
                                |
             Board Starship & Answer Holo-Communicator
                                |
                ---------------------------------
               |                                 |
         Option 1: [Keep Running]          Option 2: [Stay & Fight]
               |                                 |
        [NH_GO_ESCAPE]                    [NH_GO_FIGHT]
   "Null Horizon: Ghost Run"         "Null Horizon: Stand & Fight"
   - Warp to neighbor system         - Pirate raiders spawn & attack
   - Reach planetary Shelter         - Combat dogfight engagement
   - Dock at Space Station           - Commune with Ancient Monolith
                                     - Place Base module (Haven relay)
```

### In-Game Verification Status
- **Option 1 ("Keep Running" → Ghost Run):** Verified live in-game. Pinned quest updated to "GHOST RUN // Escape Subjugator Dragnet". Hook logged: `[NullHorizon] Branch locked: ESCAPE (Ghost Run) via NH_ULT_RES_ESCAPE`.
- **Option 2 ("Stay & Fight" → Stand & Fight):** Verified live in-game at 15:43. Selected Option 2 in cockpit comms → HUD updated to `Null Horizon: Stand & Fight // STAND & FIGHT // Clear Raiders & Hold Sector`, pirate fighter spawned directly in cockpit view (`Starship Combat Alert: Pirate attack ships remaining: 1`). Hook logged: `[NullHorizon] Branch locked & persisted: FIGHT (Stand & Fight) via NH_ULT_RES_FIGHT`.
- **Mission Log State:** Verified that *only* the single appropriate Null Horizon mission is shown in the Secondary Missions log at any given time (no quest spam).

---

## In-Process Hook & Branch Persistence

### Hook Details (`src/proxy_dll/xinput9_1_0.c`)
- Proxy DLL exports standard `XInputGetState`, `XInputSetState`, `XInputGetCapabilities` forwards.
- Injects 14-byte memory patches into `cTkLanguageManager::GetText` and `GetTextCStr` at verified RVAs `0x2c493b0` / `0x2c49580`.
- Safe RTTI and executable size guard (`is_nms_host_process`) ensures auxiliary Steam/Wine subprocesses do not overwrite logs or attach hooks.
- **Disk-backed Branch Persistence:** When a branch lock is triggered (`NH_ULT_RES_ESCAPE` or `NH_ULT_RES_FIGHT`), the DLL immediately writes the active branch (`escape` or `fight`) to `Binaries/null_horizon_branch.txt`. On startup, `load_branch_state()` restores this state, so dialogue rewrites are immediately branch-aware across game reboots without waiting for HUD lookups.

---

## Alien Dialogue Rewriting & Species Isolation

- **6,610 Tracked IDs:** Generated by unpacking `NMSARC.Precache.pak` / `metadata/reality/tables/nms_dialog_gcalienpuzzletable.mbin`. Covers `Text` (narrative actions), `TextAlien` (`DNT_*_LANG_*`, alien speech), and interactive dialog options.
- **First-Person Alien Speech:** `npc_ai_agent.py` distinguishes `_LANG` lines and forces direct first-person speech matching the alien's species (Gek trade pragmatism, Vy'keen martial defiance, Korvax Convergence logic), stripping narrator framing and quotes.
- **Response Latency:** ~200–300 ms on the local RTX 2070 SUPER GPU.

---

## Save File & Full Gek Language Unlock

- **Active Cloud Saves:** `save3.hg` (auto-save, `storage_idx=4`) and `save4.hg` (manual save, `storage_idx=5`) in the Proton save folder.
- **Vocabulary Injection:** Extracted all 1,164 canonical Gek tokens from `nms_dialog_gcalienspeechtable.mbin` and merged them into `MF2` (KnownWords array, race index 0 set to `True`).
- **Encryption:** Manifests `mf_save3.hg` and `mf_save4.hg` re-encrypted using modified 6-round XXTEA with slot-derived keys, updating decompressed size (`0x38`), compressed size (`0x3C`), and timestamp (`0x164`).
- **Clean Backups:** Untouched original saves are backed up in `~/nms_mod_work/save_backup_20261130/`.

---

## Build & Test Workflow

### Run Mac Test Suite:
```bash
cd /Users/goldendreamers/quest/NMS_NullHorizonMod
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
# Output: 5/5 tests passing in ~0.5s
```

### Sync & Deploy to Linux Mint:
Deploy stays on the local machine. The public tree does not include the host, login, or key.

---

## Remaining Backlog & Cleanup
1. **Act II+ Expansion:** Design follow-up chapters for Ghost Run and Stand & Fight (e.g. converging at the Sanctuary Gate / Anomaly, or offering distinct faction endings).
2. **AeroStrataVR Removal:** Once final confirmation is given by the user, delete the old unversioned prototype folder `/Users/goldendreamers/quest/AeroStrataVR`.
