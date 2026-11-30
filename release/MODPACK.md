# Null Horizon VR pack

A manifest, not a reupload. Download each mod from its author. Install Null Horizon with them. This pack was assembled by AI (Cursor).

Official No Man's Sky VR already tracks your head and hands. It still plays like a flat game wearing a headset. The mods below are the ones that push it toward something that belongs in the room.

## Install order

1. **Null Horizon** from this project. Missions, text, and `Binaries/xinput9_1_0.dll`. Launch option: `WINEDLLOVERRIDES="xinput9_1_0=n,b" %command%`
2. **VR Direction Fix** — https://www.nexusmods.com/nomanssky/mods/4713
   Head-locked HUD, facing NPCs and terminals, menus in front of your head, a saner boarding spot, and the play-area warning hidden. Flat mode is left alone. This is the main "it feels native" fix. It is an ASI plugin. It does not replace `xinput9_1_0.dll`.
3. **VR Ship Control Tweaks** — https://www.nexusmods.com/nomanssky/mods/3738
   Loose-file edit of ship hand-controller feel (reach, multiplier, throttle distance). Install under `GAMEDATA/MODS`. It stacks with Null Horizon's mission files.
4. **OpenComposite for NMS VR (VDXR)** — https://www.nexusmods.com/nomanssky/mods/4363 — optional, Quest + Virtual Desktop only.
   Skips SteamVR, uses Touch controls, and keeps the VR keyboard anchored in the world. Skip it on a tethered PCVR headset.
5. **Zero-G VR** — https://www.nexusmods.com/nomanssky/mods/4759 — optional, and easy to install wrong.
   Free-axis spacewalk. The author notes it was made with AI assistance. The download unpacks into `Binaries` and says to overwrite files. **Do not let it replace `Binaries/xinput9_1_0.dll`.** That file is Null Horizon's text hook. If Zero-G ships its own copy, keep the Null Horizon DLL and do not run both copies. Use either OpenComposite or SteamVR here, not both. Turn off "Show Body in VR" while this mod is on.

## Leave these out of the stack

- **CleanHUD VR** (https://www.nexusmods.com/nomanssky/mods/2822) edits several global files and can fight other global mods.
- **VR Ship Panel Functions** (https://www.nexusmods.com/nomanssky/mods/1423) is an older unfinished panel mod.

## After installing

Quit the game fully so the mission table reloads. In VR, confirm the HUD stays with your head, the ship controls answer your hands, and Change Protocol still opens from the mission log. If the mission text comes back as raw `NH_` ids, the Null Horizon DLL was overwritten. Restore `xinput9_1_0.dll` from this project and check the launch option.
