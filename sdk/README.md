# Null Horizon SDK

This is the toolkit for a loose No Man's Sky mod. It creates a mod folder, packs a mesh, writes text into every language column, compiles that folder when MBINCompiler is installed, and copies it into the game.

The game build this hook and these tables were checked against is **27085133**. MBINCompiler **7.15.2** compiled those tables. A newer executable still loads the hook only when the text-function pattern matches once.

## What a new mod looks like

```bash
./nms-sdk doctor
./nms-sdk new MyCrate --id MyCrate --name "My Crate"
./nms-sdk import sdk/examples/crate.obj --project MyCrate --name CRATE
./nms-sdk text MyCrate --id MY_CRATE --text "A crate."
./nms-sdk build MyCrate
./nms-sdk install MyCrate --game "/path/to/No Man's Sky"
```

Quit the game completely before the new files load. Mission data is read at startup.

`doctor` prints whether Blender, MBINCompiler, and `NMS_DIR` are visible. Set `BLENDER` to the Blender executable when it is not on `PATH`. On this Mac that path is `/Applications/Blender.app/Contents/MacOS/Blender`. Set `MBINCOMPILER` to the 7.15 compiler. Set `DOTNET_ROOT` to the folder that contains the .NET 8 runtime when the compiler asks for it. Set `NMS_DIR` when you want `install` to know the game folder without `--game`.

## Meshes

`import` accepts:

| File | How it is read |
| --- | --- |
| `.glb` | Directly |
| `.gltf` | Directly, with a `.bin` beside it or a base64 buffer inside the JSON |
| `.obj` | Directly. Faces with more than three corners are split into triangles |
| `.blend` | Blender exports a GLB, then that GLB is packed |
| `.fbx`, `.dae`, `.stl`, `.ply` | Blender imports the file, exports a GLB, then that GLB is packed |

The model name is at most 15 characters. The written files are `NAME.GEOMETRY.MXML`, `NAME.GEOMETRY.DATA.MXML`, `NAME.SCENE.MXML`, and `NAME.MATERIAL.MXML` under `GAMEDATA/MODS/<id>/MODELS/PLANETS/CREATURES/NULLHORIZON/<NAME>/`. The mesh is rigid. Skinning is left in the bind pose. A mesh over 12000 vertices is thinned. `--colour R,G,B` paints every vertex.

After `build`, the geometry streams the game loads are `NAME.GEOMETRY.MBIN.PC` and `NAME.GEOMETRY.DATA.MBIN.PC`. Scenes and materials compile to `.MBIN`.

## Text

`text` stores `ID=English` in `text/strings.txt`. `build` writes `LOCTABLE.MXML` and copies that English line into every language column the game can select, including US English and Tencent Chinese. Replace a column in the MXML when you have a real translation. The id is at most 31 characters. The line cannot contain a double quote, `&`, or `<`.

Keep `LOCTABLE.MXML` in the installed mod. A mission table, if you add one by hand, should be installed as `.MBIN` only.

## The text hook

`src/proxy_dll/xinput9_1_0.c` is an `xinput9_1_0` proxy. Steam needs this launch option:

```text
WINEDLLOVERRIDES="xinput9_1_0=n,b" %command%
```

On startup the DLL searches the mapped `.text` section of `NMS.exe`. On build 27085133 that search finds `GetText` at `0x2c4d3d0` and `GetTextCStr` at `0x2c4d5a0`. If a pattern matches zero times or more than once, the DLL logs that and does not patch the executable. Check an exe from your own machine with:

```bash
./nms-sdk hook "/path/to/NMS.exe"
```

Build the DLL with Zig:

```bash
zig cc -target x86_64-windows-gnu -O2 -shared -s \
    src/proxy_dll/xinput9_1_0.c src/proxy_dll/xinput9_1_0.def \
    -o xinput9_1_0.dll -lws2_32
```

Copy `xinput9_1_0.dll` into the game `Binaries` folder. Leave the real system XInput where it is. The DLL forwards the controller calls there.

## Where the worked example lives

The dragon, the kobolds, the recipes, and the wyrm are built by `src/null_horizon/dragons.py`, `src/null_horizon/kobolds.py`, and `src/mod_data/build_null_horizon_mxml.py`. Those files are the long example. The SDK does not turn a recipe description into those tables for you. Patch decompiled tables with:

```bash
python3 src/null_horizon/dragons.py /path/to/unpacked
```

Do not commit the vanilla tables.

## What this toolkit does not do

It does not edit terrain, place objects in a world by clicking, or compile a script that runs inside the game. The executable has nine race values. A tenth race does not fit. Product and model ids that the game stores in a 16-byte field stay at 15 characters. Geometry from this packer does not flap, and it does not play a skeleton. Ride speed edited in the creature globals is shared by every mount.

The dragon and kobold content in this repository has not been playtested.
