# Hebrew

A separate No Man's Sky language mod. It is separate from Null Horizon. It adds no missions, and it leaves Null Horizon's text hook and `LOCTABLE.MXML` alone, so both mods can be installed together.

Hebrew is its own setting in the mod loader. English keeps the game's English words. The game's language menu stays on English, because that menu has no Hebrew line. Choose Hebrew on the loader's Saves page, deploy, quit the game, and start it again.

The banks are stored as `NMS_*_HEBREW.MBIN`. While the setting is Hebrew, the loader publishes them under the English and US English filenames the game reads, and it writes Hebrew into the English and US English columns of each deployed mod's `LOCTABLE.MXML`. Other language columns stay as that mod wrote them. The Hebrew key icons are published with the same setting. The menu font is Roboto with the Hebrew letters added. It stays in `font/GAMEFONT.TTF` and is published to `FONTS/GAME/GAMEFONT.TTF` only while Hebrew is on.

The game still draws left to right, so the Hebrew is stored in visual order: words and letters are arranged so that drawing them left to right reads right to left. Coloured `<TAG>...< >` spans, `<IMG>` icons, and `%TOKENS%` are left intact.

**This translation was made by AI (Cursor) from Hello Games' English text. It was not hand-proofread.**

## What is translated

The source is the complete English language banks from No Man's Sky **Cosmos 7.06** (9 files, every string in those files). That is the newest full public extract. Text added in a later game update is not in these files. On a newer game those new lines can show the internal id, or stay English, until the banks are rebuilt from that version.

The loader also applies Hebrew to the story, dragon, kobold, and weapon lines this project ships. Those lines live in `MODSTRINGS.json`. A mod that only changes numbers has no sentences to translate. A new sentence in a deployed `LOCTABLE.MXML` is translated on the next Hebrew deploy when this computer can reach the translator, and the result is kept in the loader's `hebrew-cache.jsonl`.

Names that should stay stable are fixed before translation: גק, קורווקס, וי'קין, סנטינל, אטלס, נאדה, פולו, ארטמיס, אפולו, נאניטים, קוויקסילבר, חליפת חוץ, ספינת חלל, נושאת, רב-כלי.

Key names follow the physical Israeli keyboard (SI 1452). E is ק. A is ש. Shift, Enter, Tab, Esc, and the arrow keys stay the Latin names printed on those keys. The space bar is רווח. The on-screen key picture uses that same letter: the prompt icon for E is ק, and the wide A/D and W/A/S/D prompts use those keycaps. Chat shortcuts use that letter too (`ך` `ע` `ן` `ל` `ח` `'`). With the game's normal English key bindings, that is the physical key the command already uses. Those icons stay in `keycaps/` until the Hebrew setting is on.

## Install

1. Quit No Man's Sky completely.
2. Install this folder with the mod loader, or copy it by hand:

   [file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/Hebrew/GAMEDATA/MODS/Hebrew](file:///Users/goldendreamers/quest/NMS_NullHorizonMod/mods/Hebrew/GAMEDATA/MODS/Hebrew)

   into the game's `GAMEDATA/MODS/` folder.
3. In the loader, choose Hebrew or English, then deploy.
4. Leave the game's own language menu on English.
5. Start the game again. Language data loads at startup.

A hand-copied folder keeps the Hebrew banks under Hebrew names, so the game's English text stays English until the loader deploys with the Hebrew setting on. Removing `GAMEDATA/MODS/Hebrew` and deploying English restores the original English text, font, and key icons.

## Rebuild

From `mods/Hebrew`:

```bash
python3 -m unittest test_hebrew_loc.py -v
python3 build_hebrew.py
python3 build_mod_strings.py
```

`build_hebrew.py` expects the English `.MXML` banks in `.work/src`, MBINCompiler's Mac binary, and a local .NET 8 runtime under `.work`. Those build inputs are not part of the install. A translation cache is kept at `.work/cache-v1.jsonl` so a stopped build can continue. Mod lines use `.work/mod-cache.jsonl`.
