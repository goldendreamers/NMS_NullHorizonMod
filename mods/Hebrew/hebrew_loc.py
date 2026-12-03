"""Turn No Man's Sky English UI strings into Hebrew the game can draw.

The game paints text left to right and has no Hebrew language slot. Hebrew
is stored in visual order so that left-to-right drawing reads correctly.
The banks are kept under Hebrew filenames. The loader's Hebrew setting is
what publishes them as the English files the game reads.
"""

import html
import re

# Niqqud and cantillation. Maqaf, geresh, and gershayim stay.
_NIKUD = re.compile(
    "[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]"
)
_HEBREW = re.compile(r"[\u0590-\u05ff]")
_ID = re.compile(r"^[A-Z0-9_]{1,128}$")
_TOKEN = re.compile(
    r"<IMG>[^<>]*<>|%[A-Za-z0-9_]+%|<[A-Za-z][A-Za-z0-9_]*>|<>"
)
_LATIN_WORD = re.compile(r"[A-Za-z]")
_SPAN = re.compile(r"<[A-Za-z][A-Za-z0-9_]*>.*?<>", re.S)
_STANDALONE_TAG = re.compile(r"<[A-Za-z][A-Za-z0-9_]*>")
_PERCENT_TOKEN = re.compile(r"%[A-Za-z0-9_]+%")
_IMG_TOKEN = re.compile(r"<IMG>[^<>]*<>")
_LEAKED_PLACEHOLDER = re.compile(r"XH\d+HX|XHXH")
_MARKUP_TAGS = (
    "NEWLINE", "GAP", "STORY_HIGH", "VAL_ON", "HIGHLIGHT", "TITLE", "STAT",
    "STELLAR", "TECHNOLOGY", "SPECIAL", "FUEL", "COMMODITY", "TRADEABLE",
    "AUDIO", "DELAY", "IMG", "EXPED", "EARTH", "CATALYST", "MOOD", "TEXT",
    "TITLE_BRIGHT", "FLORA", "RED", "PROP", "METAL",
)
_PERCENT = re.compile(r"%[A-Za-z0-9_]+%")
_NUMBER = re.compile(r"\d+(?:[:.,/]\d+)*")
_HEB_RUN = re.compile(r"[\u0590-\u05ff]+")
_LATIN_RUN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_SPACE = re.compile(r"\s+")

# Longer names first. Values are already Hebrew and are left in the
# sentence so the translator treats them as names.
_TERMS = (
    ("No Man's Sky", "נו מן סקיי"),
    ("Space Anomaly", "אנומליית החלל"),
    ("The Anomaly", "האנומליה"),
    ("black holes", "חורים שחורים"),
    ("Black Holes", "חורים שחורים"),
    ("black hole", "חור שחור"),
    ("Black Hole", "חור שחור"),
    ("Multi-Tools", "רב-כלים"),
    ("Multi-Tool", "רב-כלי"),
    ("multi-tool", "רב-כלי"),
    ("Life Support", "מערכת חיים"),
    ("Hazard Protection", "הגנת סכנות"),
    ("Analysis Visor", "משקף ניתוח"),
    ("Vy'keen", "וי'קין"),
    ("Korvax", "קורווקס"),
    ("Autophage", "אוטופאג'"),
    ("Quicksilver", "קוויקסילבר"),
    ("Sentinels", "סנטינלים"),
    ("Sentinel", "סנטינל"),
    ("Travellers", "נוסעים"),
    ("Travelers", "נוסעים"),
    ("Traveller", "נוסע"),
    ("Traveler", "נוסע"),
    ("Interloper", "אינטרלופר"),
    ("Nanites", "נאניטים"),
    ("Nanite", "נאניט"),
    ("nanites", "נאניטים"),
    ("nanite", "נאניט"),
    ("Exosuit", "חליפת חוץ"),
    ("exosuit", "חליפת חוץ"),
    ("Hyperdrive", "מנוע היפר"),
    ("Starships", "ספינות חלל"),
    ("Starship", "ספינת חלל"),
    ("starship", "ספינת חלל"),
    ("Freighters", "נושאות"),
    ("Freighter", "נושאת"),
    ("freighter", "נושאת"),
    ("GekNip", "גקניפ"),
    ("-null-", "-null-"),
    ("Gek", "גק"),
    ("Atlas", "אטלס"),
    ("Nada", "נאדה"),
    ("Polo", "פולו"),
    ("Artemis", "ארטמיס"),
    ("Apollo", "אפולו"),
)

_OVERRIDES = {
    "GUIDE": "מדריך",
    "Guide": "מדריך",
    "Discoveries": "תגליות",
    "Settings": "הגדרות",
    "Photo Mode": "מצב צילום",
    "Options": "אפשרויות",
    "Inventory": "מלאי",
    "Catalogue": "קטלוג",
    "CATALOGUE": "קטלוג",
    "Survival Basics": "יסודות הישרדות",
    "SURVIVAL BASICS": "יסודות הישרדות",
    "Navigation & Discovery": "ניווט וגילוי",
    "NAVIGATION & DISCOVERY": "ניווט וגילוי",
    "Exploration": "חקירה",
    "EXPLORATION": "חקירה",
    "Trade & Standing": "מסחר ומעמד",
    "TRADE & STANDING": "מסחר ומעמד",
    "Combat": "קרב",
    "COMBAT": "קרב",
    "Getting Around": "התניידות",
    "GETTING AROUND": "התניידות",
    "Making Discoveries": "גילויים",
    "MAKING DISCOVERIES": "גילויים",
    "Making Money": "הרווחת כסף",
    "MAKING MONEY": "הרווחת כסף",
    "Alien Lifeforms": "צורות חיים זרות",
    "ALIEN LIFEFORMS": "צורות חיים זרות",
    "Upgrades & Crafting": "שדרוגים וייצור",
    "UPGRADES & CRAFTING": "שדרוגים וייצור",
    "Construction": "בנייה",
    "CONSTRUCTION": "בנייה",
    "Crafted Products": "מוצרים מיוצרים",
    "Constructed Technology": "טכנולוגיה בנויה",
    "Trade Goods": "סחורות",
    "Raw Materials": "חומרי גלם",
    "Technology": "טכנולוגיה",
    "Construction Parts": "חלקי בנייה",
    "Curiosities": "מוזרויות",
    "Getting Started": "תחילת הדרך",
    "Finding Basic Resources": "מציאת משאבים בסיסיים",
    "The Multi-Tool": "הרב-כלי",
    "Navigation Basics": "יסודות הניווט",
    "Base Construction": "בניית בסיס",
    "Pinning Recipes": "נעיצת מתכונים",
    "Extreme Weather": "מזג אוויר קיצוני",
    "Guilds": "גילדות",
    "Buying New Multi-Tools": "קניית רב-כלים",
    "Buying New Ships": "קניית ספינות",
    "Ammunition": "תחמושת",
    "Exploring on Foot": "חקירה ברגל",
    "Finding Resources": "מציאת משאבים",
    "The Analysis Visor": "משקף הניתוח",
    "Flying the Starship": "הטסת ספינת החלל",
    "Vehicles": "רכבים",
    "Exocraft Races": "מרוצי רכב-חוץ",
    "Farming": "חקלאות",
    "Trading Basics": "יסודות המסחר",
    "Advanced Trading": "מסחר מתקדם",
    "The Mission Board": "לוח המשימות",
    "Crafting": "ייצור",
    "Factions & Standing": "פלגים ומעמד",
    "Weapon Management": "ניהול נשק",
    "Defensive Systems": "מערכות הגנה",
    "Ground Combat": "קרב קרקעי",
    "Space Combat": "קרב חלל",
    "Start Mission": "התחלת משימה",
    "Learn More": "עוד פרטים",
    "In Progress": "בתהליך",
    "Previous Page": "העמוד הקודם",
    "Warp unavailable": "עיוות לא זמין",
    "Full": "מלא",
    "Minimal": "מצומצם",
    "Hidden": "מוסתר",
}


def xml_escape(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def strip_nikud(text):
    return _NIKUD.sub("", text)


def _split_atoms(text):
    """Split into direction runs. Style and icon spans stay one atom."""
    atoms = []
    i = 0
    n = len(text)
    while i < n:
        span = _SPAN.match(text, i)
        if span:
            atoms.append(("SPAN", span.group(0)))
            i = span.end()
            continue
        percent = _PERCENT.match(text, i)
        if percent:
            atoms.append(("L", percent.group(0)))
            i = percent.end()
            continue
        standalone = _STANDALONE_TAG.match(text, i)
        if standalone:
            atoms.append(("L", standalone.group(0)))
            i = standalone.end()
            continue
        number = _NUMBER.match(text, i)
        if number:
            atoms.append(("L", number.group(0)))
            i = number.end()
            continue
        hebrew = _HEB_RUN.match(text, i)
        if hebrew:
            atoms.append(("H", hebrew.group(0)))
            i = hebrew.end()
            continue
        latin = _LATIN_RUN.match(text, i)
        if latin:
            atoms.append(("L", latin.group(0)))
            i = latin.end()
            continue
        space = _SPACE.match(text, i)
        if space:
            atoms.append(("S", space.group(0)))
            i = space.end()
            continue
        atoms.append(("P", text[i]))
        i += 1
    return atoms


def _visual_span(chunk):
    match = re.fullmatch(r"(<[A-Za-z][A-Za-z0-9_]*>)(.*?)(<>)", chunk, re.S)
    if not match:
        return chunk
    return match.group(1) + to_visual(match.group(2)) + match.group(3)


def to_visual(text):
    """Visual order for a left-to-right game.

    Hebrew words are reversed and the word order is reversed, so a
    left-to-right draw reads right-to-left. Percent tokens, icons, and
    <TAG>...< > spans stay intact and still parse.
    """
    if not text or not _HEBREW.search(text):
        return text
    out = []
    for kind, chunk in reversed(_split_atoms(text)):
        if kind == "H":
            out.append(chunk[::-1])
        elif kind == "SPAN":
            out.append(_visual_span(chunk))
        else:
            out.append(chunk)
    return "".join(out)


def _apply_terms(text):
    for english, hebrew in _TERMS:
        if english not in text:
            continue
        pattern = re.compile(
            r"(?<![A-Za-z0-9'])" + re.escape(english) + r"(?![A-Za-z0-9'])"
        )
        text = pattern.sub(hebrew, text)
    return text


class Prepared(object):
    def __init__(self, source, mt_input, tokens, final):
        self.source = source
        self.mt_input = mt_input
        self.tokens = tokens
        self.final = final


def prepare(source):
    """Decide whether a string needs a translator.

    final is set when the string is already done (an id, an override, or
    nothing but tokens). mt_input is what to send when a translator is needed.
    """
    if source is None:
        return Prepared(source, None, [], "")
    if source == "" or _ID.match(source) or not _LATIN_WORD.search(source):
        return Prepared(source, None, [], source)
    if source in _OVERRIDES:
        return Prepared(source, None, [], to_visual(strip_nikud(_OVERRIDES[source])))

    tokens = []

    def hold(match):
        tokens.append(match.group(0))
        return "XH%dHX" % (len(tokens) - 1)

    masked = _TOKEN.sub(hold, source)
    masked = _apply_terms(masked)
    if not _LATIN_WORD.search(masked):
        return Prepared(source, None, [], to_visual(strip_nikud(_restore(masked, tokens))))
    return Prepared(source, masked, tokens, None)


def _restore(text, tokens):
    def put(match):
        index = int(match.group(1))
        if 0 <= index < len(tokens):
            return tokens[index]
        return match.group(0)

    return re.sub(r"XH(\d+)HX", put, text, flags=re.IGNORECASE)


def repair_stored(source, rendered):
    """Fix tags the left-to-right pass flipped, and drop ruined lines.

    A flipped standalone tag looks like ``>NEWLINE<``. Real icons look like
    ``<IMG>SLASH<>`` and do not contain that flipped form for these names.
    A line that lost an icon, a %token%, or a sound cue stays English.
    """
    if rendered is None:
        return source
    if source and any(icon in source for icon in ("<IMG>NEWLINE<>", "<IMG>STELLAR<>", "<IMG>DELAY<>")):
        protected = True
    else:
        protected = False
    for tag in _MARKUP_TAGS:
        broken = ">" + tag + "<"
        correct = "<" + tag + ">"
        if protected and tag in ("NEWLINE", "STELLAR", "DELAY"):
            continue
        if broken in rendered and correct in source:
            rendered = rendered.replace(broken, correct)
    if _LEAKED_PLACEHOLDER.search(rendered):
        return source
    for token in _PERCENT_TOKEN.findall(source):
        if token not in rendered:
            return source
    for token in _IMG_TOKEN.findall(source):
        if token not in rendered:
            return source
    if "<AUDIO>" in source and "<AUDIO>" not in rendered:
        return source
    if "<DELAY>" in source and "<DELAY>" not in rendered:
        return source
    if "<NEWLINE>" in source and "<NEWLINE>" not in rendered:
        return source
    return rendered


def finish(prepared, translated):
    """Apply a translator result and return the string to store."""
    if prepared.final is not None:
        return prepared.final
    if not translated or not translated.strip():
        return prepared.source
    text = html.unescape(translated)
    text = _restore(text, prepared.tokens)
    text = strip_nikud(text)
    # The translator sometimes writes "ה-סנטינל" around a name.
    text = re.sub(r"ה-(?=[\u0590-\u05ff])", "ה", text)
    if not _HEBREW.search(text):
        return prepared.source
    visual = to_visual(text)
    if len(visual.encode("utf-8")) > 8000:
        return prepared.source
    return repair_stored(prepared.source, visual)


_ENTRY = re.compile(
    r'(<Property name="Table" value="TkLocalisationEntry" _id="[^"]+">)(.*?)(</Property>)',
    re.S,
)


def _set_prop(body, prop, value):
    pattern = re.compile(r'(<Property name="%s" value=")[^"]*(" />)' % prop)

    def repl(match):
        return match.group(1) + value + match.group(2)

    updated, count = pattern.subn(repl, body, count=1)
    return updated, count


# Israeli standard keyboard (SI 1452). The value is the letter printed on
# that physical key. A is ש, not א. E is ק. K is ל. L is ך.
HEBREW_KEYCAP = {
    "Q": "/",
    "W": "'",
    "E": "ק",
    "R": "ר",
    "T": "א",
    "Y": "ט",
    "U": "ו",
    "I": "ן",
    "O": "ם",
    "P": "פ",
    "A": "ש",
    "S": "ד",
    "D": "ג",
    "F": "כ",
    "G": "ע",
    "H": "י",
    "J": "ח",
    "K": "ל",
    "L": "ך",
    "Z": "ז",
    "X": "ס",
    "C": "ב",
    "V": "ה",
    "B": "נ",
    "N": "מ",
    "M": "צ",
}


def _labeled_key(name, side):
    return to_visual(name + " " + side)


# These ids are the binding list, not ordinary words. Shift is the key
# labelled Shift, not משמרת. Space is the space bar, רווח, not מרחב.
# Chat shortcuts show the Hebrew letter printed on that physical key.
KEY_LABELS = {
    "PC_KEYBOARD_SHIFT": "Shift",
    "PC_KEYBOARD_SPACE": to_visual("רווח"),
    "PC_KEYBOARD_ENTER": "Enter",
    "PC_KEYBOARD_TAB": "Tab",
    "PC_KEYBOARD_ESC": "Esc",
    "PC_KEYBOARD_INSERT": "Insert",
    "PC_KEYBOARD_BACKSPACE": "Backspace",
    "PC_KEYBOARD_CAPS_LOCK": "Caps Lock",
    "PC_KEYBOARD_HOME": "Home",
    "PC_KEYBOARD_END": "End",
    "PC_KEYBOARD_DELETE": "Delete",
    "PC_KEYBOARD_PAGE_UP": "Page Up",
    "PC_KEYBOARD_PAGE_DOWN": "Page Down",
    "PC_KEYBOARD_LEFT_SHIFT": _labeled_key("Shift", "שמאל"),
    "PC_KEYBOARD_RIGHT_SHIFT": _labeled_key("Shift", "ימין"),
    "PC_KEYBOARD_LEFT_CTRL": _labeled_key("Ctrl", "שמאל"),
    "PC_KEYBOARD_RIGHT_CTRL": _labeled_key("Ctrl", "ימין"),
    "PC_KEYBOARD_LEFT_ALT": _labeled_key("Alt", "שמאל"),
    "PC_KEYBOARD_RIGHT_ALT": _labeled_key("Alt", "ימין"),
    "UI_CHAT_COMMAND_LOCAL_SHORT": HEBREW_KEYCAP["L"],
    "UI_CHAT_COMMAND_PARTY_SHORT": HEBREW_KEYCAP["G"],
    "UI_CHAT_COMMAND_INVITE_SHORT": HEBREW_KEYCAP["I"],
    "UI_CHAT_COMMAND_KICK_SHORT": HEBREW_KEYCAP["K"],
    "UI_CHAT_COMMAND_JOIN_SHORT": HEBREW_KEYCAP["J"],
    "UI_CHAT_COMMAND_WHISPER_SHORT": HEBREW_KEYCAP["W"],
    "ATLAS_A": "",
    "BUI_A": "",
    "EXP_A": "",
    "TRA_A": "",
    "WAR_A": "",
    "NPC_SETTLEMENT_ARTICLE_A": "",
}


def label_for(entry_id, source):
    """Key names by id. A single letter key id uses the Hebrew keycap."""
    if entry_id in KEY_LABELS:
        return KEY_LABELS[entry_id]
    match = re.fullmatch(r"PC_KEYBOARD_([A-Z])", entry_id or "")
    if match:
        return HEBREW_KEYCAP[match.group(1)]
    return None


def apply_table(mxml_text, table):
    """Write Hebrew into the English and USEnglish columns."""

    def repl(match):
        head, body, tail = match.group(1), match.group(2), match.group(3)
        found = re.search(r'<Property name="English" value="([^"]*)" />', body)
        if not found:
            return match.group(0)
        source = html.unescape(found.group(1))
        id_match = re.search(r'_id="([^"]+)"', head)
        entry_id = id_match.group(1) if id_match else ""
        override = label_for(entry_id, source)
        if override is None:
            rendered = table.get(source, source)
        else:
            rendered = override
        rendered = xml_escape(rendered)
        body, n_en = _set_prop(body, "English", rendered)
        body, _n_us = _set_prop(body, "USEnglish", rendered)
        if n_en != 1:
            return match.group(0)
        return head + body + tail

    return _ENTRY.sub(repl, mxml_text)
