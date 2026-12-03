# skip intro

A small mod. It takes the Hello Games logo and the middleware logo off the boot, and the text hook skips the "you appear to be running a modded version" screen. The game opens on the main menu.

**This mod was made by AI (Cursor).** It has not been playtested. Do not publish it until Nimrod has played it. The game build is 27085133.

The logo file is `METADATA/UI/BOOTLOGOPC.MBIN`. Every display time is 0. The folder is `GAMEDATA/MODS/skip intro`. The loader does not own that folder, so it stays in place when Continue deploys a save and starts the game. A vanilla save still skips the logos, because the logos play before a save is chosen.

The warning skip is in `Binaries/xinput9_1_0.dll`, the same hook the story already uses. It does not add a second copy of that DLL. On build 27085133 the boot phase that opens the warning is advanced to the next phase. If that pattern is missing or repeated, the warning stays and the log says so. Quit the game completely before a new DLL loads.

Compile the logo table with MBINCompiler 7.15.2. The source is file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/skip_intro/BOOTLOGOPC.MXML.
