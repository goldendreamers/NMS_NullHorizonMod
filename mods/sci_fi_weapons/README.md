# sci-fi weapons

A separate No Man's Sky mod. It is not Null Horizon. The game loads it from `GAMEDATA/MODS/sci-fi weapons`.

**This mod was made by AI (Cursor).** The class clips are CC0, from Quaternius and Kay Lousberg. It has not been playtested. MBINCompiler was not run on this Mac. Do not publish it until Nimrod has played it. The game build these tables were written for is 27085133. Compile with MBINCompiler 7.15.2.

## What it adds

Six classes, ten weapons in each class. Every weapon comes in four tiers: C, B, A, and S. A higher tier hits harder, reaches farther, costs more, and has a larger charge bar. Every weapon also has a level, a unit price, damage, a range figure, a fire rate, heat, spread, knockback, a windup, a magazine, a status time, a crit modifier, a crafting recipe, and a charge bar.

The element is the material that refills that bar. An antimatter weapon takes antimatter. The twenty materials are Carbon, Phosphorus, Dioxite, Ammonia, Uranium, Antimatter, Unstable Plasma, Storm Crystal, Tritium, Pugneum, Activated Indium, Activated Emeril, Activated Cadmium, Activated Copper, Gold, Silver, Cobalt, Sodium, Mordite, and Sulphurine. Tritium is the item `ROCKETSUB`. The four stellar metals are the activated items.

The charge uses the same technology fields as the mining beam: the module is chargeable, it has a charge amount, and the recharge list is that one material. Firing is what spends a mining beam. These modules use those same fields. That spend has not been seen in game.

Each weapon has twelve upgrade modules. An upgrade fits only that weapon, and it takes one technology slot on the multi-tool. It does not add a new kind of slot. The dealer sells every upgrade. Buried salvage and cargo can also hold a sealed crate when the reward ids `SALVAGE_C`, `SALVAGE_B`, `SALVAGE_A`, `SALVAGE_S`, or `CARGO_LOOT` are in the reward table. The crate is added at 10 percent. If the game ignores that chance on a list that gives everything, the crate is always in that drop. Open the crate and you receive one of every upgrade that was visible when the table was patched. Install that upgrade yourself. The dealer still sells them directly.

The weapon wheel is a fixed list. A new button cannot be added. A saber adds to melee, a boomerang to the grenade, a disc to burst, a lance or a bow to the rail, and a caster to the bolt. Installing one does not replace the boltcaster.

Saber and disc have no reach stat the game will apply. Their twelve upgrades are damage magnitudes plus stun and a burn. A boomerang's reach upgrade is grenade radius. A lance or a bow's reach upgrade is extra speed on the charged shot. A caster has a real projectile range, plus fire rate, magazine, reload, recoil, bounce, homing, spread, bullets per shot, burst cap, and burst wait. Homing seeks a target. It does not promise the weapon comes back.

The dealer lists each weapon, then asks for the tier. The dealer stands on some lived-in stations and on no abandoned station. The placement chance and the share of active nodes are both 0.4. If the game multiplies those two fields, the dealer is rarer, about one station in six, and still not on every station. The shelf price is a round number of units. The dealer pays 40 percent of that price.

## Dragon ultimates

If horn, blood, and scale are already products in the same item table, each with a name and a price above zero, every tier of every weapon also has an ultimate. The recipe is those three parts, and the mix is different for each weapon. The check is those three records. A folder named dragons are cool is not enough. If the weapons were patched before the parts existed, patch again. The ultimates, their upgrades, and the extra shop pages are added then. The crate's upgrade list is rewritten so it includes them.

## Animations

One CC0 clip is stored for each class. The game still plays the vanilla swing for that wheel mode. These files are the class reference, not a new animation on the player.

- Saber, `Sword_Attack`, Quaternius: https://quaternius.itch.io/universal-animation-library
- Throw `Throw`, disc `2H_Melee_Attack_Spin`, lance `2H_Melee_Attack_Stab`, caster `Spellcast_Shoot`, bow `2H_Ranged_Shoot`, Kay Lousberg: https://kaylousberg.itch.io/kaykit-adventurers

The credit file is file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/sci_fi_weapons/animations/NOTICE.txt

## One text file

The game keeps one `LOCTABLE.MXML`. This folder's default text file has only the weapon lines. If Null Horizon or dragons are cool is also installed, do not leave two text files in `GAMEDATA/MODS`. Build once with `--merge-loc` pointed at the text file those mods already share, and install that one result in every folder that ships a text file.

Icons on these items are the icon of the record that was copied. They are not new pictures.

## Build

From the repository root, on a decompiled game tree:

```bash
python3 src/null_horizon/weapons.py /path/to/unpacked
python3 mods/sci_fi_weapons/build.py
```

Compile the patched MXML with MBINCompiler 7.15.2 and put the `.MBIN` files in `GAMEDATA/MODS/sci-fi weapons`. Keep `LOCTABLE.MXML`. The class clips are copied to `ANIMATIONS` in that folder.

To add the weapon lines onto a text file that already has the story and the dragons:

```bash
python3 mods/sci_fi_weapons/build.py --merge-loc /path/to/LOCTABLE.MXML
```

That writes a new table in the weapons folder. It does not edit the file you named. A second merge does not duplicate a line that is already there.

The source of the catalogue is file:///Users/goldendreamers/quest/NMS_NullHorizonMod/src/null_horizon/weapon_catalog.py. The patch is file:///Users/goldendreamers/quest/NMS_NullHorizonMod/src/null_horizon/weapons.py.

None of this has been playtested.
