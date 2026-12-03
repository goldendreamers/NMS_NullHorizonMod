# Null Horizon

An AI-made mission mod for No Man's Sky. It adds the Null Horizon story on top of the normal game: a choice to run or fight, hunters that still find a runner, a crew that leaves together, and a lattice that hits back if you stay.

**This mod was made by AI (Cursor), with human playtesting by Nimrod.** See [AI_MADE.txt](AI_MADE.txt).

## What you play

- **Run or fight.** You can switch later from Change Protocol. Close this, or press back, ends that call. It does not pop back up on its own.
- **The ship.** After every warp the ship calls. It wants you to stand in the system you just entered, and it gets meaner each time you leave. Hang up, or press back, ends that call. The next warp starts the next one.
- **Ghost Run.** You are not safe. Three hunters arrive one at a time. The long gap between them is the null interval. Sable, who keeps a paper margin the lattice cannot index, calls the first gap borrowed quiet. Then she stamps a manifest she refuses to finish, Iris, Keel, and Vess meet you at a radio mast, and you warp to a new star system. The crew calls that system a quiet star. Sable will not write the name. Ask the contact.
- **Stand & Fight.** Clear the first squadron, break a monolith cipher, plant a haven. The lattice then speaks. The only way on is to fight it. It sends its own craft: flankers, a gunship wing, a harvester that brings shield generators, then a swarm. A runner gets slow scouts instead. After each wave it loses, it refiles you. Destroy each wave.
- **Three hails.** Iris keeps the archives, Keel watches the docks, Vess keeps the havens. Open them from the log. They do not pop on their own.
- **You start alone.** Iris, Keel, and Vess are not handed to you. Open You Start Alone. Iris is at a ruin, Keel is at a crashed freighter, and Vess is inside a shelter. Ask each one to join. The animal stays in the hail for the whole conversation. Hatch the egg that person gives you and call them from the companion register. Sable is not crew.
- **The settlement.** Planetary settlements were keeping animals off the square and repeating the corner hint. Animals can appear in the square, more settlers can be present, and a corner reminder stays about a minute and then stops coming back. The mission log still has the task.
- **Empty worlds.** A lifeless planet comes up with broken ground: shorter continents, more shelves, arches, and lumps. Strange buildings are spaced across that ground, so you meet the next one by travelling. The whole planet is not coated. Ground you already walked keeps its old shape until that planet generates again. Lived-in worlds keep their own buildings.
- **The dragon.** A world's sky can include one huge winged hunter. The body is a mesh this mod packs for the game. It still uses the flying hunter's behaviour, so it flies, and it hunts animals until you are close. The mesh is rigid. The creature carries it. The wings do not flap on their own. The material is marked colourisable and the vertices are a bone hide, so a world that tints creatures can paint it: blue on ice, red on fire, green on poison, yellow on radiation. That tint has not been seen in the game yet. Shoot it from the ground, or from your ship while it is in the air. Killing that kind of creature drops a carcass. Open the carcass for twelve scales, four blood, four horns, two hearts, and an egg, and Dragon hunter goes up by one. Eight scales and two horns craft the dragon plate. One blood and one heart craft the draught, which fills your health, your shield, your hazard bars, and your life support. There is no timer that holds those full. The egg's base price is one billion units. Use it and it hatches SSS Dragon. Companions have no class letter. You can ride that flier in the air, and only inside a planet's atmosphere. Ride speed is left alone, so other mounts stay as they are. A long walk can raise another hunter. A smaller flying lizard can drop a carcass too. The creature does not breathe fire, ice, or poison. The plate is a very heavy suit bonus, not a switch that turns damage off. Its health is the huge-predator pool, now 2000000, which other huge predators share.
- **More of the carcass.** Opening it also teaches a ship plate (eight scales and two horns), corvette modules for plating, wing, gun, and engine, a dashboard dragon head, a gun coat, a scale cloak, and a horn crown. A crafted kit of six scales, two horns, and one heart unpacks one physical corvette part of every kind. You still build the hull.
- **Hunt a dragon.** The Merchant Guild can offer that job. You bring the carcass back and you keep it. Opening it still pays the hoard. Dragon hunter is a journey medal. Five stars is one hundred carcasses opened. Finishing the job starts a talk with the void wyrm. The wyrm is the same mesh, scaled 64 times, in a very rare pulse lane. It shoots purple plasma. It is not the size of half a planet. It speaks Koboxora, the kobold language. The first hail has no offer. After every kobold word group is known, it speaks again and can consider you. If it accepts, you get a ship module and two corvette parts of every kind. The module is written to spend no launch fuel and no pulse fuel. It does not hand you a finished hull.
- **Kobolds.** The game executable has nine race indexes. Kobolds occupy the unused one, so the save and the NPC tables stay the right size. Everything you meet is Kobold: their words, their stones, and four bodies. The talking body is a kobold. The world also stands a dragonblood, a half-dragon, and a dragonkin. Those meshes are CC0 models from the Pixor library, credited in [NOTICE.txt](src/null_horizon/assets/kobolds/NOTICE.txt). They are rigid. They appear on the same nodes as the Gek, at about a third of each Gek chance, so the two crowds come out near each other across the galaxy. Knowledge stones and those four figures teach one word. Forty ferrite dust crafts another stone. The words are a short list of published Koboxora examples by Yeva Agetuya, [http://koboxora.free.fr/](http://koboxora.free.fr/). The lexicon itself is not in this mod, and it is not public domain. None of the dragon or kobold work has been playtested. The git repository is public. It is not on the Nexus.
- **Sanctuary gate.** Both endings still lead to a planetary portal.

The local contact at `http://127.0.0.1:17420/talk` is optional and stays outside the game. It remembers your name and gives one direction, not a checklist. The mission log keeps the exact steps. The contact needs the AI daemon and Ollama on the same PC. The missions themselves do not. NPC conversations use the game's own options.

## Install

1. Copy `GAMEDATA/MODS/NullHorizon` into the No Man's Sky folder.
2. Copy `Binaries/xinput9_1_0.dll` into the game's `Binaries` folder. This file is the text hook. Do not let another mod replace it.
3. In Steam, set the launch options to:

```text
WINEDLLOVERRIDES="xinput9_1_0=n,b" %command%
```

4. Quit No Man's Sky completely and start it again. Mission data loads at startup, not when you load a save.
5. If you were already on Ghost Run or Stand & Fight, open Change Protocol and choose that path again. That starts the slow sweep, or clears it when you turn to fight.

## Build

From this folder, on a machine with MBINCompiler 7.15 and a Windows-target C compiler:

```bash
python3 src/mod_data/build_null_horizon_mxml.py --out /tmp/NullHorizon
```

Compile `MODMISSIONTABLE.MXML` to `MODMISSIONTABLE.MBIN`, then remove the mission MXML from the folder you install. Keep `LOCTABLE.MXML`.

The hook source is [src/proxy_dll/xinput9_1_0.c](src/proxy_dll/xinput9_1_0.c). It searches the running executable for the text functions. On build 27085133 those are `0x2c4d3d0` and `0x2c4d5a0`. Zero matches, or more than one match, is logged and skipped.

A new mod starts from the SDK. The handbook is [sdk/README.md](sdk/README.md).

```bash
./nms-sdk doctor
./nms-sdk new MyCrate --id MyCrate --name "My Crate"
./nms-sdk import model.blend --project MyCrate --name CRATE
./nms-sdk text MyCrate --id MY_CRATE --text "A crate."
./nms-sdk build MyCrate
```

`import` reads GLB, glTF, and OBJ itself. A Blender file, FBX, Collada, STL, or PLY file is exported through Blender. Set `BLENDER` when the executable is not on `PATH`.

The build also writes the dragon model under `MODELS/PLANETS/CREATURES/NULLHORIZON/DRAGON`. Put a GLB at `src/null_horizon/assets/dragon.glb` and the build uses that body instead of the built-in one. The packer is [src/null_horizon/geometry.py](src/null_horizon/geometry.py).

The dragon's rows are patched into the decompiled game tables on the machine that has them. Those vanilla files are not part of this folder. From this folder:

```bash
python3 src/null_horizon/dragons.py /path/to/unpacked
```

Compile the patched MXML and the dragon MXML with MBINCompiler 7.15 and copy the resulting MBIN files into `GAMEDATA/MODS/NullHorizon`, keeping the same paths. That compiler was not run on this Mac.

## VR

Community VR mods that make the official VR mode feel less like a flat game dropped into a headset are listed in [MODPACK.md](MODPACK.md). That file is a manifest and an install order. It does not contain those authors' files.

## Tests

```bash
python3 -B -m unittest discover -s src/tests -p "test_*.py" -v
```
