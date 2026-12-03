"""No Man's Sky localisation columns for Null Horizon.

The game reads the column that matches the language selected in the options.
English and USEnglish stay the source lines. Tencent Chinese uses the
simplified text, which is the script that client expects.
"""

from __future__ import annotations

from null_horizon.lang import (
    de,
    dragons,
    es,
    es419,
    fr,
    it,
    ja,
    ko,
    kobolds,
    nl,
    pl,
    pt,
    ptbr,
    ru,
    weapons as weapon_lines,
    zh,
    zht,
)

GAME_LANGUAGES: tuple[str, ...] = (
    "English",
    "French",
    "Italian",
    "German",
    "Spanish",
    "Russian",
    "Polish",
    "Dutch",
    "Portuguese",
    "LatinAmericanSpanish",
    "BrazilianPortuguese",
    "SimplifiedChinese",
    "TraditionalChinese",
    "TencentChinese",
    "Korean",
    "Japanese",
    "USEnglish",
)

_TABLES: dict[str, dict[str, str]] = {
    "French": fr.TEXT,
    "Italian": it.TEXT,
    "German": de.TEXT,
    "Spanish": es.TEXT,
    "Russian": ru.TEXT,
    "Polish": pl.TEXT,
    "Dutch": nl.TEXT,
    "Portuguese": pt.TEXT,
    "LatinAmericanSpanish": es419.TEXT,
    "BrazilianPortuguese": ptbr.TEXT,
    "SimplifiedChinese": zh.TEXT,
    "TraditionalChinese": zht.TEXT,
    "Korean": ko.TEXT,
    "Japanese": ja.TEXT,
}


def localised(loc_id: str, english: str) -> dict[str, str]:
    columns = {"English": english, "USEnglish": english}
    for language, table in _TABLES.items():
        text = (
            table.get(loc_id)
            or dragons.EXTRA.get(language, {}).get(loc_id)
            or kobolds.EXTRA.get(language, {}).get(loc_id)
            or weapon_lines.EXTRA.get(language, {}).get(loc_id)
        )
        if text is None:
            raise KeyError(f"{language} is missing {loc_id}")
        if not str(text).strip():
            raise ValueError(f"{language} has an empty line for {loc_id}")
        columns[language] = text
    columns["TencentChinese"] = columns["SimplifiedChinese"]
    return columns
