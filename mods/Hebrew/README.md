# Hebrew

A separate No Man's Sky language mod. It is not Null Horizon. It does not add missions, and it does not use Null Horizon's text hook or `LOCTABLE.MXML`, so both mods can be installed together. Null Horizon's own mission lines stay in English.

The game has no Hebrew language. This mod replaces the English and US English language banks, and it replaces the UI font so Hebrew letters exist. The game still draws left to right, so the Hebrew is stored in visual order: words and letters are arranged so that drawing them left to right reads right to left. Coloured `<TAG>...< >` spans, `<IMG>` icons, and `%TOKENS%` are left intact.

**This translation was made by AI (Cursor) from Hello Games' English text. It was not hand-proofread.**

## What is translated

The source is the complete English language banks from No Man's Sky **Cosmos 7.06** (9 files, every string in those files). That is the newest full public extract. Text added in a later game update is not in these files. On a newer game those new lines can show the internal id, or stay English, until the banks are rebuilt from that version.

Names that should stay stable are fixed before translation: גק, קורווקס, וי'קין, סנטינל, אטלס, נאדה, פולו, ארטמיס, אפולו, נאניטים, קוויקסילבר, חליפת חוץ, ספינת חלל, נושאת, רב-כלי.

Key names in the binding list use the key itself. Shift, Enter, Tab, Esc, and the arrow keys stay the names printed on the keyboard. The space bar is רווח. A letter key, when the game has one as its own entry, uses the Hebrew letter on that physical key (E is ק, A is ש). It is not the matching letter of the alphabet (A is not א). Prompts that draw the bound key themselves, such as the on-screen E or F icon, are still the game's own Latin letter. Chat shortcuts stay the Latin character you type (`l`, `g`, `i`, `k`, `j`, `w`).

## Install

1. Quit No Man's Sky completely.
2. Copy this folder:

   `mods/Hebrew/GAMEDATA/MODS/Hebrew`

   into the game's `GAMEDATA/MODS/` folder, so the game sees `GAMEDATA/MODS/Hebrew/LANGUAGE/` and `GAMEDATA/MODS/Hebrew/FONTS/GAME/GAMEFONT.TTF`.
3. In the game, set the language to English. The same Hebrew is also written into the US English files.
4. Start the game again. Language data loads at startup.

Removing `GAMEDATA/MODS/Hebrew` restores the original English text and font.

## Rebuild

From `mods/Hebrew`:

```bash
python3 -m unittest test_hebrew_loc.py -v
python3 build_hebrew.py
```

`build_hebrew.py` expects the English `.MXML` banks in `.work/src`, MBINCompiler's Mac binary, and a local .NET 8 runtime under `.work`. Those build inputs are not part of the install. A translation cache is kept at `.work/cache-v1.jsonl` so a stopped build can continue.
