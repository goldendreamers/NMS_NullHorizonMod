# NMS Null Horizon Mod — Context / Handoff

_Last updated: 2026-12-03 (Cursor: story sits in the game)_

## 2026-12-03 the story is out of the game

`GAMEDATA/MODS/NullHorizon` was removed. The loader, `dragons are cool`, and the sci-fi weapons source were left in place. The weapons mod was not in the game folder. `dragons are cool` now has the only text file and mission file, and those are the dragon and kobold lines only (`NH_HUNT`, `NH_WYRM`, no `NH_ACT1_AWAKEN`). Its pulse table and ship attack table were rebuilt from the current game with the wyrm rows and without the hail animals or the lattice profiles. Creature globals stayed at huge-predator health 3500 with the flying-lizard carcass, and that file moved into `dragons are cool`. The text-hook DLL stayed, because the kobold system draw is in it. The game was closed. Not playtested. A full quit and relaunch is required. `mods/dragons_are_cool/build.py` still writes the shared tables, which include the story, and that file was left alone because another claim owns it.

## 2026-12-03 sci-fi weapons

Six classes, ten weapons each, four tiers (C, B, A, S) on every weapon, twenty element fuels, twelve upgrades per weapon, and a charge bar that uses the mining-beam fields. Ultimate copies are patched only when horn, blood, and scale are priced products in the same item table; a second patch adds them if the dealer was written first. The dealer is a lived-in station placement at chance 0.4, never abandoned. The wheel cannot grow a new button. Saber and disc have no reach stat. CC0 clips are in `mods/sci_fi_weapons/animations/` (Quaternius saber, Kay Lousberg for the other five). The game still plays the vanilla swing. Build with `python3 mods/sci_fi_weapons/build.py`. Patch an unpacked tree with `python3 src/null_horizon/weapons.py`. One `LOCTABLE.MXML` per install; `--merge-loc` appends. MBINCompiler was not run. Not installed. Not playtested. Do not publish until Nimrod has.

## What this is
An AI-NPC + interactive branching quest mod for **No Man's Sky** running on Nimrod's **Linux Mint** gaming PC under Steam Proton. Three core components:

1. **Data mod** (missions + text): `GAMEDATA/MODS/NullHorizon/` → `LOCTABLE.MXML` + compiled `METADATA/SIMULATION/MISSIONS/TABLES/MODMISSIONTABLE.MBIN`.
2. **Proxy DLL** `Binaries/xinput9_1_0.dll` (loaded via `WINEDLLOVERRIDES="xinput9_1_0=n,b"` in Steam Launch Options). It searches `NMS.exe` for `cTkLanguageManager::GetText` and `GetTextCStr`. On build **27085133** those RVAs are `0x2c4d3d0` and `0x2c4d5a0`. A missing or repeated pattern is logged and skipped. Features built-in FNV-1a ID matching for dialogue IDs, automatic branch detection + disk persistence (`null_horizon_branch.txt`), in-memory LRU rewrite caching, and built-in fallback loc strings (`g_nh_loc[]`).
3. **AI daemon** `src/null_horizon/ai_server.py` on `127.0.0.1:17420`, backed by local GPU **Ollama** (`qwen2.5:1.5b`, CUDA on RTX 2070 SUPER, `num_ctx=1024`, `keep_alive=-1`). Rewrites NPC speech in ~200–300 ms based on species identity and the player's chosen survival protocol (Escape vs Stand & Fight).

---

## Machines & Infrastructure

| Environment | Details |
|---|---|
| **Mac (Development)** | This repository. |
| **Linux Mint Host** | Home gaming PC (RTX 2070 SUPER 8 GB). Address and login are not written here. |
| **NMS Directory** | Steam `common/No Man's Sky` on that PC. |
| **Active Save Directory** | Proton prefix save folder for this Steam account. The account id is not written here. |
| **Remote Project Sync** | `~/nms_mod_work/project` |
| **Tooling on Remote** | `.NET 8`, `MBINCompiler v7.15.0-pre1`, `HGPAKtool 1.1.3`, `Zig 0.14.1`, `Ollama v0.40.19`, python venv (`lz4`, `pillow`, `python-xlib`, `capstone`, `pefile`) |
| **Service Ports** | Ollama: `127.0.0.1:11434`, AI Server: `127.0.0.1:17420` |
| **Live Hook Log** | `Binaries/null_horizon_hook.log` |
| **Persisted Branch File** | `Binaries/null_horizon_branch.txt` (`escape` / `fight` / `undecided`) |

---

## 2026-12-03 dragons are cool

Dragons, the void wyrm, and kobolds are their own mod, `GAMEDATA/MODS/dragons are cool`. Null Horizon keeps the story scenes. The two folders sit side by side on the gaming PC. Dragon and kobold models, items, air tables, and the NPC table are only in the dragon folder. The game keeps one text file and one mission file, so `LOCTABLE.MXML` and `MODMISSIONTABLE.MBIN` are the same in both folders and each copy has the story lines and the dragon lines. Creature globals, the pulse encounter table, and the ship attack table stay in Null Horizon, because the story edits those files too. The game was open during the move. Not playtested.

The test slot, summary "At the Kobold station today", is still inside the Sehara-Iesh station. That system used to generate as Gek. The inhabited-system draw now stores a fourth result the same way as the three, and that people is named Kobold, so Sehara-Iesh may change people on the next launch. A save does not store which people own a system. The slot's current mission is now the void wyrm, so leaving the station and pulsing calls the wyrm into this system. Slots 1 through 4 were not edited. The game was closed for that write. Not playtested.

## 2026-12-03 installed for playtest

The dragon and kobold cut is in the game's mod folder, compiled with MBINCompiler 7.15.2 against the current executable (build 27085133). That includes the story missions, the lifeless-world and settlement edits, the lattice ships, the dragon, the four kobold bodies, the knowledge stones, and the new recipes. Geometry streams are the `.MBIN.PC` files. The text hook now finds GetText at `0x2c4d3d0` and GetTextCStr at `0x2c4d5a0` on that executable. Not playtested. Quit the game completely and start it again before a replaced DLL loads.

`./nms-sdk` is the mod toolkit: new project, import a Blender file or a GLB/glTF/OBJ, one text line in every language column, build, and install. The handbook is `sdk/README.md`.

## 2026-12-03 kobolds, the wyrm's tongue, and more recipes

The executable has nine race indexes. Kobolds occupy the unused one, so the NPC model list, the race scales, and the word-knowledge flags stay the right length. The player meets Kobolds: a talking kobold, and three more bodies in the world, a dragonblood, a half-dragon, and a dragonkin. Those meshes are CC0 Pixor models in `src/null_horizon/assets/kobolds/`. They are rigid. Shared station posts wear the body of whichever people owns the system, and the kobold is that body on their own systems. The crowd and the shops on those stations also roll a kobold half the time, including on Gek, Korvax, and Vy'keen stations. Gek-only posts are left as they are. The inhabited-system draw now stores four results the same way. The fourth is named Kobold and wears the kobold scene. Diplomats is not that people. An uncharted system still stays empty. About one quarter of inhabited systems change people. A stone crafted from forty ferrite dust teaches one word of Koboxora, the language published by Yeva Agetuya at http://koboxora.free.fr/. The list is the published examples, including the site welcome Guteviniyesu. The lexicon is not copied into the mod, and it is not public domain.

The void wyrm's first hail is Koboxora and has no offer. After every kobold word group is known, it speaks again and can consider the traveller. Accepting still gives the ship module and two corvette parts of every kind. The carcass also teaches a ship plate, corvette plating, wing, gun, and engine modules, a dashboard dragon head, a gun coat, a scale cloak, and a horn crown, plus a kit that unpacks one physical corvette part of every kind. The player still builds the hull. There is no breath, no ten-minute timer, and no finished fuel-free corvette. MBINCompiler was not run on this Mac. Not playtested. Do not publish until it has been. A full quit and relaunch is required.

## 2026-12-03 world dragons

A world's sky can include one huge winged hunter. The body is a mesh packed by `src/null_horizon/geometry.py` into the 7.15 geometry format. The role is still the flying predator, and ForceID `NH_DRAGON` points it at that mesh. The mesh is rigid. Fight it on foot or from a ship in the air. Its health is the huge-predator pool, now 2000000, which other huge predators also use. Killing a flying lizard drops a carcass because loot is filed by creature kind, so a smaller one can drop it too. Opening the carcass pays twelve scales, four blood, four horns, two hearts, and an egg, teaches the recipes, and adds one to Dragon hunter. Five stars is one hundred. The egg's base price is one billion units. Using it hatches SSS Dragon, CreatureID `NH_DRAGON`, rideable in the air and only in a planet's atmosphere. Ride speed is unchanged. The draught fills the bars. There is no ten-minute timer and no breath. The Merchant Guild can post Hunt a dragon. That job starts a talk with the void wyrm: the same mesh at scale 64, purple plasma, a huge hull, a ship module and corvette parts if it joins. It is not half a planet and not a finished hull. A GLB at `src/null_horizon/assets/dragon.glb` replaces the built-in body. Vanilla tables are patched with `python3 src/null_horizon/dragons.py <unpacked>` and are not committed. MBINCompiler was not run on this Mac. Not playtested. Do not publish until it has been. A full quit and relaunch is required.

## 2026-12-03 game language

`LOCTABLE` now fills every language column No Man's Sky reads: English, French, Italian, German, Spanish, Russian, Polish, Dutch, Portuguese, Latin American Spanish, Brazilian Portuguese, simplified Chinese, traditional Chinese, Tencent Chinese, Korean, Japanese, and US English. The game shows the column that matches the language selected in the options. English and US English stay the source lines. Tencent Chinese uses the simplified text. If the hook rewrites a vanilla line, it keeps that line's language. The mod is not installed in the game right now. Not playtested.

## 2026-12-01 lattice craft

The hunts no longer use the stock `PIRATE` profile. A runner is sent `NH_RECON` scouts. The opening fight is `NH_FLANK`. The counterattack is flankers, then `NH_GUN`, then `NH_HARV` (shield generators, and one hit cannot take more than a quarter of it), then `NH_SWARM`. The hull is still the system's pirate hull. The health, gun, shield, and flight are the lattice's. The vanilla attack table is patched at build time and is not committed. Not playtested. A full quit and relaunch is required.

## 2026-12-01 typed replies removed

The bottom-of-screen answer box is gone. NPC conversations use the game's own options again. The optional page at `http://127.0.0.1:17420/talk` is still outside the game. A full quit and relaunch is required before the hook without the box loads.

## 2026-12-01 type your own answer

## 2026-12-01 the ship calls after every warp

`NH_SHIP` waits for a warp, then the ship calls. It wants the player to stand in that solar system, and it says the next system gets worse the longer they wait. Five calls, each meaner, then `NH_SHIP2` repeats the last one after every later warp. Hang up or back ends the call. The typed contact uses the same voice. Not playtested. A full quit and relaunch is required.

## 2026-12-01 fewer jobs, and empty worlds change shape

The log no longer starts the extra stops, the orbit marks, Sable's side list, or the settlement visit. Finding Iris, Keel, and Vess stays. Close this on Change Protocol, or Send me to them, finishes those extra jobs if a save already has them. Sable does not start on her own.

Lifeless planets generate with broken ground (shorter continents, more shelves, arches, and lumps) and a sparse set of exotic landmarks: wire cells, a hex mass, tall shards, and jointed structures, each kept to its own height band. Dead-life worlds also place a few factories, harvesters, hives, depots, large buildings, and glitch structures. On an abandoned system, the ruin, plaque, and harvester slots use those exotic scenes. Lived-in buildings are left as they are, and abandoned systems are not made more common. The ground does not crawl while you stand on it. A planet you already walked uses the new shape the next time it generates. Not playtested. A full quit and relaunch is required.

## 2026-11-30 20:30 the switch call closes

Change Protocol was restarting the moment it finished, so the holo call came straight back. It now waits a second, then arms itself again without opening. Back, or Close this, ends the call. Mission lines were rewritten in plain speech. Not playtested. A full quit and relaunch is required.

## 2026-11-30 19:55 find them, and let the corner go quiet

You start alone. Iris is found at a ruin, Keel at a crashed freighter, Vess inside a shelter. Each agrees to join in a hail that keeps their animal up the whole time, and each gives only their own egg. Sable is not crew. Planetary settlements allow more settlers, and animals are no longer pushed away from the square. `NH_TOWN` marks a settlement and leaves a small gathering there for the visit. Corner mission hints stay about a minute, then the repeat pause is an hour. Not playtested. A full quit and relaunch is required.

## 2026-11-30 19:10 hail animals

Pinning Iris, Keel, or Vess makes that mission current, spawns their animal, and keeps it in the communicator for every line of that hail. The quiet-star hail (`NH_EVAC`) shows all three at once, because all three speak, including during Sable's page. Sable is not given an animal. The models are `MODELS/PLANETS/CREATURES/NULLHORIZON/` and the encounters are `NH_VIS_IRIS`, `NH_VIS_KEEL`, `NH_VIS_VESS`, and `NH_VIS_CREW` inside `EXPERIENCESPAWNTABLE`. This replaces that vanilla table with the same file plus those four encounters. Not playtested.

## 2026-11-30 17:26 crew bodies

Iris, Keel, and Vess are companion eggs on `NH_CREW` (`R_NH_PETS`, GiveAll, ImmediatelyHatchable). Iris is a butterfly named Glasswing, Keel a bird named Dock Skimmer, Vess a crab named Haven Crab. Each has its own creature seed. The player hatches the eggs and summons one from the companion register. The game shows one companion at a time. Sable is not a pet.

Side missions added without moving the old stage indexes: `NH_LEDGER` (plaque, then observatory), `NH_VIGIL` (inside a shelter, then a 25 second wait), `NH_MONO` (monolith), `NH_SCOUT` (one pirate squad, then a 40 second wait; the kill is not required). MBINCompiler v7.15.0-pre1 accepted `MODMISSIONTABLE.MBIN` on the Mac (103784 bytes). The gaming PC was unreachable, so this cut is not installed in the running game yet. Unit tests 7/7. Not playtested.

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
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
# Output: the suite under src/tests
```

### Sync & Deploy to Linux Mint:
Deploy stays on the local machine. The public tree does not include the host, login, or key.

---

## Remaining Backlog & Cleanup
1. **Act II+ Expansion:** Design follow-up chapters for Ghost Run and Stand & Fight (e.g. converging at the Sanctuary Gate / Anomaly, or offering distinct faction endings).
2. **AeroStrataVR Removal:** Once confirmed, remove the old unversioned prototype. It is not in this repository.
