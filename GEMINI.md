# NMS_NullHorizonMod

## Overview
Linux Mint / Windows Steam **No Man's Sky** mod porting **AeroStrataVR**'s narrative (`Null Horizon // Subjugator Singularity` 5-Act campaign), **OCEAN AI NPC** persona engine (`Ollama` async + offline fallback), and **Alien Lexicon** into *No Man's Sky* running under Steam Proton (or native Windows):
1. **Data / Missions (Native Linux `MBINCompiler` + `HGPAKtool` + loose `GAMEDATA/MODS`):** Adds custom mission definitions, quest milestones, and general mission prompt text IDs in `.MBIN`/`.MXML`.
2. **In-Process Proton Proxy DLL (`x86_64-w64-mingw32` / Rust `xinput9_1_0.dll` or `winmm.dll`):** Loaded cleanly inside the `NMS.exe` Proton prefix (`WINEDLLOVERRIDES=... %command%`) because external Python memory injectors (`pyMHF` / `NMS.py`) struggle across Proton's process sandbox. Intercepts dialogue text lookups/renders and swaps in live rewritten lines asynchronously.
3. **Native Linux AI Daemon (`src/null_horizon/`):** Runs outside Proton on Linux Mint, receives dialogue/mission context over `127.0.0.1` HTTP, queries local GPU **Ollama**, tracks the branching protocol + OCEAN trust/personality + `AlienLexicon`, and returns rewritten steering dialogue.
4. **Direct contact:** `http://127.0.0.1:17420/talk` on the gaming PC. The traveler can type or speak. The contact keeps their name and recent lines, gives only a general direction, and remembers a procedural set of frontier structures.
5. **Missions:** `NH_ACT1_AWAKEN` (ultimatum), `NH_GO_ESCAPE`, `NH_GO_FIGHT`, `NH_SWITCH` (change path at any time), `NH_SITES`, `NH_ORBIT`, `NH_NPC_IRIS`, `NH_NPC_KEEL`, `NH_NPC_VESS`, `NH_SABLE` (clerk of the margin; she files people the lattice has not named), `NH_PURSUE` (slow hunters; the gap is the null interval, and Sable calls the first gap borrowed quiet), `NH_SWARM` (heavier waves that must be destroyed; the lattice refiles you after each one), `NH_EVAC` (Sable stamps the manifest, the crew meets at a radio-mast muster buoy, then a new star system the crew calls a quiet star), `NH_FINALE` (sanctuary portal).
6. **Disclosure:** this mod was made by AI (Cursor), with human playtesting by Nimrod. Say that on the Nexus page, in the README, and on the git tag.

## Multi-Agent Coordination
- Board: `agents/BOARD.md` (check `## Claims` before editing).
- Master Board: `/Users/goldendreamers/AI_INFO_BOARD.md`.

## Development Rules
- Never block the `NMS.exe` render/VR thread waiting for LLM tokens; Proxy DLL must swap text asynchronously or serve fast cached/fallback strings immediately.
- Clean temporary files and orphan processes after every task.

## Commands
```bash
# Run extracted logic unit tests
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
```
