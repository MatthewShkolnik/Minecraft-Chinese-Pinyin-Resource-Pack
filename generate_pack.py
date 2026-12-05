import os
import json
import re
import zipfile
import io
import shutil
import logging
import argparse
import uuid
import functools
import hashlib

try:
    import requests
    import pypinyin
    import jieba
    import ToJyutping
except ImportError:
    print("Please install dependencies: pip install -r requirements.txt")
    exit(1)

# Suppress jieba logging
jieba.setLogLevel(logging.WARNING)

__version__ = "1.3.0"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")
# Pack icon: repo-root pack.png if present, otherwise the release asset copy
PACK_ICON_CANDIDATES = (os.path.join(SCRIPT_DIR, "pack.png"), os.path.join(SCRIPT_DIR, "release", "pack.png"))
DEFAULT_OVERRIDES_PATH = os.path.join(DATA_DIR, "pinyin_overrides.json")
DEFAULT_JYUTPING_OVERRIDES_PATH = os.path.join(DATA_DIR, "jyutping_overrides.json")

# Comprehensive CJK ranges covering BMP, Extension A, compatibility ideographs, and Extension B+
CJK_RANGES = '㐀-䶿一-鿿豈-﫿\U00020000-\U0002ebe0'
CJK_REGEX = re.compile(f'([{CJK_RANGES}]+)')
# Tokenizer: Minecraft formatting codes (group 1) or CJK runs (group 2); everything else is plain text
TOKEN_REGEX = re.compile(f'(§[0-9a-fk-or])|([{CJK_RANGES}]+)', re.IGNORECASE)
PLACEHOLDER_START_REGEX = re.compile(r'%(?:\d+\$)?[sdif]')
LATIN_START_REGEX = re.compile(r'[A-Za-z0-9]')
APOSTROPHE_VOWELS = set("aoeāáǎàōóǒòēéěè")

# Resource pack formats (major) per Java Edition release. Used when version.json lacks pack_version.
KNOWN_PACK_FORMATS = {
    "1.20.5": 32, "1.20.6": 32,
    "1.21": 34, "1.21.1": 34,
    "1.21.2": 42, "1.21.3": 42,
    "1.21.4": 46,
    "1.21.5": 55,
    "1.21.6": 63,
    "1.21.7": 64, "1.21.8": 64,
    "1.21.9": 69, "1.21.10": 69,
    "1.21.11": 75,
    "26.1": 84, "26.1.1": 84, "26.1.2": 84,
    "26.2": 88,
    "26.3": 97,
}
# Oldest resource pack format the pack declares support for (1.20.5)
MIN_SUPPORTED_PACK_FORMAT = 32

# Build variants shared by Java and Bedrock: (name suffix, phonetic style, recall, label)
VARIANTS = [
    ("", "marks", False, None),
    ("Numbers", "numbers", False, "Tone Numbers"),
    ("Recall", "marks", True, "Recall Mode"),
]

# Custom Java languages: (code, menu name, menu region, source lang file, phonetic style or None for the variant style)
CUSTOM_LANGS = [
    ("zh_py", "中文 (拼音)", "Chinese with Pinyin", "zh_cn.json", None),
    ("zh_pyt", "中文 (繁體拼音)", "Traditional Chinese with Pinyin", "zh_tw.json", None),
    ("zh_zy", "中文 (注音)", "Chinese with Zhuyin", "zh_tw.json", "bopomofo"),
    ("zh_yue", "廣東話 (粵拼)", "Cantonese with Jyutping", "zh_hk.json", "jyutping"),
]

# Annotation scope 'names': only these key namespaces are annotated
JAVA_NAME_PREFIXES = (
    "item.", "block.", "entity.", "enchantment.", "effect.", "biome.",
    "trim_material.", "trim_pattern.", "jukebox_song.", "painting.",
)
BEDROCK_NAME_PREFIXES = ("item.", "tile.", "entity.", "enchantment.", "potion.", "effect.", "biome.")
SENTENCE_PUNCT_REGEX = re.compile(r'[。，！？：；,.!?:;]')
MAX_NAME_CJK_CHARS = 12

PINYIN_STYLES = ("marks", "numbers", "plain", "bopomofo", "jyutping")
STYLE_ALIASES = {"zhuyin": "bopomofo", "normal": "plain", "tones": "marks", "tone_marks": "marks"}
PINYIN_CASES = ("title", "lower", "upper")
ANNOTATE_SCOPES = ("all", "names")

# Tone colors: tones 1-4 and neutral (5)
DEFAULT_TONE_PALETTE = ("§c", "§6", "§a", "§9", "§7")


def load_overrides(overrides_path=None):
    """Loads custom pinyin phrase/character overrides and jieba vocabulary for Minecraft domain terms."""
    overrides_path = overrides_path or DEFAULT_OVERRIDES_PATH
    if not os.path.exists(overrides_path):
        return
    try:
        with open(overrides_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        phrases = data.get("phrases", {})
        if phrases:
            pypinyin.load_phrases_dict(phrases)
            for phrase in phrases:
                jieba.add_word(phrase)

        words = data.get("words", [])
        for word in words:
            jieba.add_word(word)

        raw_chars = data.get("chars", {})
        if raw_chars:
            converted_chars = {}
            for ch, pinyin_val in raw_chars.items():
                code = ord(ch) if isinstance(ch, str) else ch
                if isinstance(pinyin_val, list):
                    val_str = ','.join([x[0] if isinstance(x, list) else x for x in pinyin_val])
                else:
                    val_str = str(pinyin_val)
                converted_chars[code] = val_str
            pypinyin.load_single_dict(converted_chars)

        _mandarin_readings.cache_clear()
        print(f"Loaded {len(phrases)} phrase overrides, {len(words)} vocabulary words, "
              f"and {len(raw_chars)} character overrides from {overrides_path}")
    except Exception as e:
        print(f"Warning: Failed to load overrides from {overrides_path}: {e}")


_jyutping_converter = None


def load_jyutping_overrides(overrides_path=None):
    """Builds the Jyutping converter (ToJyutping) with Minecraft-specific Cantonese phrase overrides."""
    global _jyutping_converter
    overrides_path = overrides_path or DEFAULT_JYUTPING_OVERRIDES_PATH
    entries = {}
    if os.path.exists(overrides_path):
        try:
            with open(overrides_path, "r", encoding="utf-8") as f:
                entries = json.load(f).get("phrases", {})
        except Exception as e:
            print(f"Warning: Failed to load Jyutping overrides from {overrides_path}: {e}")
    _jyutping_converter = ToJyutping.customize(entries) if entries else ToJyutping
    _jyutping_readings.cache_clear()
    return entries


def _get_jyutping_converter():
    if _jyutping_converter is None:
        load_jyutping_overrides()
    return _jyutping_converter


def _fetch(url, cache_path, session, offline, refresh, as_json):
    """Fetches a URL with disk caching.

    - offline: only the cache is used.
    - refresh: online builds always re-download (falling back to the cache if the network fails);
      used for files whose content changes under a fixed URL (version manifest, Bedrock texts).
    """
    have_cache = bool(cache_path) and os.path.exists(cache_path)

    def read_cache():
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f) if as_json else f.read()

    if have_cache and (offline or not refresh):
        try:
            return read_cache()
        except Exception as e:
            if offline:
                raise RuntimeError(f"Offline mode: Failed to read cached file at {cache_path}: {e}")

    if offline:
        raise RuntimeError(f"Offline mode: Required cache file not found at {cache_path or url}. Run without --offline first.")

    try:
        s = session or requests.Session()
        resp = s.get(url, timeout=60)
        resp.raise_for_status()
        data = resp.json() if as_json else resp.text
    except requests.RequestException as e:
        if refresh and have_cache:
            print(f"Warning: Could not refresh {url} ({e}); using cached copy")
            return read_cache()
        raise

    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            if as_json:
                json.dump(data, f)
            else:
                f.write(data)

    return data


def fetch_json(url, cache_path=None, session=None, offline=False, refresh=False):
    """Fetches JSON from URL with optional disk caching. In offline mode, only uses cache."""
    return _fetch(url, cache_path, session, offline, refresh, as_json=True)


def fetch_text(url, cache_path=None, session=None, offline=False, refresh=False):
    """Fetches text content from URL with optional disk caching. In offline mode, only uses cache."""
    return _fetch(url, cache_path, session, offline, refresh, as_json=False)


def _url_cache_name(prefix, url):
    """Cache file name keyed by URL. Mojang version and asset index URLs embed the content hash,
    so a changed file gets a new cache entry instead of being served stale forever."""
    return f"{prefix}_{hashlib.sha1(url.encode('utf-8')).hexdigest()[:16]}.json"


def get_version_info(target_version=None, cache_dir=None, session=None, offline=False):
    """Finds target version URL from Mojang version manifest."""
    manifest_cache = os.path.join(cache_dir, "version_manifest_v2.json") if cache_dir else None
    url = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
    manifest = fetch_json(url, manifest_cache, session, offline=offline, refresh=True)

    version_id = target_version or manifest["latest"]["release"]
    version_url = None

    for v in manifest["versions"]:
        if v["id"] == version_id:
            version_url = v["url"]
            break

    if not version_url:
        raise ValueError(f"Could not find URL for version {version_id}")

    return version_id, version_url


def get_version_data(version_id, version_url, cache_dir=None, session=None, offline=False):
    """Retrieves full version data from version_url."""
    v_cache = os.path.join(cache_dir, _url_cache_name(f"version_{version_id}", version_url)) if cache_dir else None
    return fetch_json(version_url, v_cache, session, offline=offline)


def get_client_assets(v_data, cache_dir=None, session=None, offline=False):
    """Extracts en_us.json and pack_format from client jar, caching result locally."""
    version_id = v_data["id"]
    cache_path = os.path.join(cache_dir, f"client_assets_{version_id}.json") if cache_dir else None

    if cache_path and os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
                return cached["pack_format"], cached["en_us_data"]
        except Exception as e:
            if offline:
                raise RuntimeError(f"Offline mode: Failed to read cached client assets at {cache_path}: {e}")

    if offline:
        raise RuntimeError(f"Offline mode: Cached client assets not found at {cache_path}. Run without --offline first.")

    print(f"Downloading client jar for {version_id} to extract en_us strings and pack metadata...")
    client_url = v_data["downloads"]["client"]["url"]
    s = session or requests.Session()
    resp = s.get(client_url, timeout=300)
    resp.raise_for_status()

    pack_format = KNOWN_PACK_FORMATS.get(version_id)
    with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
        en_us_data = json.loads(z.read("assets/minecraft/lang/en_us.json").decode("utf-8"))
        try:
            v_json = json.loads(z.read("version.json").decode("utf-8"))
            pv = v_json.get("pack_version", {})
            resolved_pf = pv.get("resource_major") or pv.get("resource")
            if resolved_pf:
                pack_format = int(resolved_pf)
        except Exception:
            pass

    if not pack_format:
        pack_format = max(KNOWN_PACK_FORMATS.values())
        print(f"Warning: Could not determine pack format for {version_id}; assuming {pack_format}")

    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump({"pack_format": pack_format, "en_us_data": en_us_data}, f)

    return pack_format, en_us_data


def get_lang_file(asset_index_url, lang_name, cache_dir=None, session=None, offline=False):
    """Downloads a Minecraft language file from Mojang asset objects."""
    index_cache = os.path.join(cache_dir, _url_cache_name("asset_index", asset_index_url)) if cache_dir else None
    asset_index = fetch_json(asset_index_url, index_cache, session, offline=offline)

    lang_info = asset_index["objects"].get(f"minecraft/lang/{lang_name}")
    if not lang_info:
        raise ValueError(f"Could not find minecraft/lang/{lang_name} in asset index")

    lang_hash = lang_info["hash"]
    lang_url = f"https://resources.download.minecraft.net/{lang_hash[:2]}/{lang_hash}"
    lang_cache = os.path.join(cache_dir, f"lang_{lang_hash}_{lang_name}") if cache_dir else None

    return fetch_json(lang_url, lang_cache, session, offline=offline)


MINECRAFT_COLOR_NAMES = {
    "black": "§0",
    "dark_blue": "§1",
    "dark_green": "§2",
    "dark_aqua": "§3",
    "dark_red": "§4",
    "dark_purple": "§5",
    "gold": "§6",
    "orange": "§6",
    "gray": "§7",
    "grey": "§7",
    "dark_gray": "§8",
    "dark_grey": "§8",
    "blue": "§9",
    "green": "§a",
    "aqua": "§b",
    "cyan": "§b",
    "red": "§c",
    "light_purple": "§d",
    "pink": "§d",
    "yellow": "§e",
    "white": "§f",
}

COLOR_CODE_REGEX = re.compile(r'§[0-9a-f]')


def normalize_color_code(pinyin_color):
    """Normalizes a Minecraft color code or name. Returns None if disabled; raises ValueError if invalid."""
    if pinyin_color is None or pinyin_color is False:
        return None
    val = str(pinyin_color).strip().lower()
    if val in ("none", "off", "false", "no", "plain", ""):
        return None
    if val in MINECRAFT_COLOR_NAMES:
        return MINECRAFT_COLOR_NAMES[val]
    code = val if val.startswith("§") else f"§{val}"
    if not COLOR_CODE_REGEX.fullmatch(code):
        raise ValueError(f"Invalid Minecraft color: {pinyin_color!r}")
    return code


def normalize_tone_palette(palette):
    """Normalizes a tone palette (tones 1, 2, 3, 4, neutral) into a tuple of five color codes."""
    if palette is None or palette == "":
        return DEFAULT_TONE_PALETTE
    parts = list(palette) if isinstance(palette, (list, tuple)) else re.split(r'[,\s]+', str(palette).strip())
    parts = [p for p in parts if p]
    if len(parts) != 5:
        raise ValueError(f"Tone palette needs 5 colors (tones 1-4 and neutral), got {len(parts)}: {palette!r}")
    codes = tuple(normalize_color_code(p) for p in parts)
    if any(c is None for c in codes):
        raise ValueError(f"Tone palette cannot contain 'none': {palette!r}")
    return codes


BRACKET_STYLES = {
    "parentheses": ("(", ")"),
    "round": ("(", ")"),
    "()": ("(", ")"),
    "brackets": ("[", "]"),
    "square": ("[", "]"),
    "[]": ("[", "]"),
    "angle": ("<", ">"),
    "<>": ("<", ">"),
    "slash": ("/ ", ""),
    "/": ("/ ", ""),
    "none": ("", ""),
    "off": ("", ""),
}

CANONICAL_BRACKETS = {
    "round": "parentheses", "()": "parentheses",
    "square": "brackets", "[]": "brackets",
    "<>": "angle", "/": "slash", "off": "none",
}


def normalize_bracket_style(bracket_style):
    """Normalizes bracket style name to supported (open, close) delimiter tuple."""
    if not bracket_style:
        return ("(", ")")
    val = str(bracket_style).strip().lower()
    return BRACKET_STYLES.get(val, ("(", ")"))


def canonical_style(pinyin_style):
    style = str(pinyin_style or "marks").strip().lower()
    return STYLE_ALIASES.get(style, style)


def _tone_number(tone3):
    return int(tone3[-1]) if tone3 and tone3[-1] in "12345" else None


@functools.lru_cache(maxsize=None)
def _mandarin_readings(token):
    """Segments a CJK run with jieba and returns per-word syllables with phrase-aware readings.

    Returns a tuple of words; each word is a tuple of (marks, tone3, bopomofo) syllables, one per character.
    """
    words = []
    for w in jieba.lcut(token):
        marks = pypinyin.pinyin(w, style=pypinyin.Style.TONE)
        tone3 = pypinyin.pinyin(w, style=pypinyin.Style.TONE3, v_to_u=True, neutral_tone_with_five=True)
        bopo = pypinyin.pinyin(w, style=pypinyin.Style.BOPOMOFO)
        if not (len(marks) == len(tone3) == len(bopo) == len(w)):
            # Characters without readings may be grouped; fall back to per-character lookups
            marks, tone3, bopo = [], [], []
            for ch in w:
                marks.append(pypinyin.pinyin(ch, style=pypinyin.Style.TONE)[0])
                tone3.append(pypinyin.pinyin(ch, style=pypinyin.Style.TONE3, v_to_u=True, neutral_tone_with_five=True)[0])
                bopo.append(pypinyin.pinyin(ch, style=pypinyin.Style.BOPOMOFO)[0])
        words.append(tuple((m[0], t[0], b[0]) for m, t, b in zip(marks, tone3, bopo)))
    return tuple(words)


@functools.lru_cache(maxsize=None)
def _jyutping_readings(token):
    """Returns per-character (jyutping, tone) pairs using phrase-aware ToJyutping readings."""
    result = []
    for ch, jp in _get_jyutping_converter().get_jyutping_list(token):
        if jp:
            jp = jp.split()[0]
            tone = int(jp[-1]) if jp[-1].isdigit() else None
            result.append((jp, tone))
        else:
            # No Cantonese reading available: keep the character itself rather than guessing
            result.append((ch, None))
    return tuple(result)


def _syllables_for(token, style, is_classical):
    """Returns a list of display words, each a list of (syllable_text, tone) tuples."""
    if style == "jyutping":
        return [[syl] for syl in _jyutping_readings(token)]

    words = []
    for word in _mandarin_readings(token):
        syllables = []
        for marks, tone3, bopo in word:
            tone = _tone_number(tone3)
            if style == "numbers":
                text = tone3[:-1] if tone3.endswith("5") else tone3
            elif style == "plain":
                text = tone3[:-1] if tone is not None else tone3
            elif style == "bopomofo":
                text = bopo
            else:
                text = marks
            syllables.append((text, tone))
        if is_classical or style == "bopomofo":
            # Character-by-character layout (readings still come from word context)
            words.extend([[syl] for syl in syllables])
        else:
            words.append(syllables)
    return words


def _apply_case(text, case, first_in_word, style):
    if style == "bopomofo":
        return text
    if case == "upper":
        return text.upper()
    if case == "lower" or style == "jyutping":
        return text.lower()
    # Title case: capitalize the first syllable of every word
    return text[:1].upper() + text[1:].lower() if first_in_word else text.lower()


def _render_reading(token, style, is_classical, case, tone_palette=None):
    """Renders the phonetic reading of a CJK run, optionally colored per tone."""
    rendered_words = []
    current_color = None
    for word in _syllables_for(token, style, is_classical):
        parts = []
        for i, (text, tone) in enumerate(word):
            syl = _apply_case(text, case, i == 0, style)
            if i > 0 and style in ("marks", "plain") and syl[:1].lower() in APOSTROPHE_VOWELS:
                syl = "'" + syl
            if tone_palette:
                color = tone_palette[(tone or 5) - 1]
                if color != current_color:
                    syl = color + syl
                    current_color = color
            parts.append(syl)
        rendered_words.append(''.join(parts))
    return ' '.join(rendered_words)


def convert_to_pinyin(
    text,
    is_classical=False,
    pinyin_color="§7",
    pinyin_style="marks",
    pinyin_case="title",
    bracket_style="parentheses",
    recall=False,
    tone_colors=False,
    tone_palette=None
):
    """Annotates Chinese characters within text with Pinyin, Bopomofo, or Jyutping.

    Minecraft formatting codes in the source text are preserved: the codes active before an
    annotation are re-applied after its reset code, and they never count as words for spacing.
    """
    if not CJK_REGEX.search(text):
        return text

    style = canonical_style(pinyin_style)
    color_code = normalize_color_code(pinyin_color)
    open_b, close_b = normalize_bracket_style(bracket_style)
    case = str(pinyin_case).lower() if pinyin_case else "title"
    palette = normalize_tone_palette(tone_palette) if tone_colors and style != "jyutping" else None

    out = []
    active_color = None
    active_formats = []
    last_visible = ""
    after_annotation = False

    def emit_text(segment):
        nonlocal last_visible, after_annotation
        if after_annotation and (LATIN_START_REGEX.match(segment) or PLACEHOLDER_START_REGEX.match(segment)):
            out.append(" ")
        out.append(segment)
        last_visible = segment[-1]
        after_annotation = False

    def emit_code(code):
        nonlocal active_color, active_formats
        c = code[1].lower()
        if c in "0123456789abcdef":
            active_color, active_formats = code, []
        elif c == "r":
            active_color, active_formats = None, []
        elif code not in active_formats:
            active_formats.append(code)
        out.append(code)

    def emit_annotation(token):
        nonlocal last_visible, after_annotation
        reset = "§r" + (active_color or "") + "".join(active_formats)
        reading = _render_reading(token, style, is_classical, case, palette)

        if recall:
            primary = reading + reset if palette else reading
            if color_code:
                secondary = f"{color_code}{open_b}{token}{close_b}{reset}"
            else:
                secondary = f"{open_b}{token}{close_b}"
        else:
            primary = token
            if palette:
                if not (open_b or close_b):
                    secondary = f"{reading}{reset}"
                elif color_code:
                    secondary = f"{color_code}{open_b}{reading}{color_code}{close_b}{reset}"
                else:
                    secondary = f"{open_b}{reading}{reset}{close_b}"
            elif color_code:
                secondary = f"{color_code}{open_b}{reading}{close_b}{reset}"
            else:
                secondary = f"{open_b}{reading}{close_b}"

        if after_annotation or LATIN_START_REGEX.match(last_visible):
            out.append(" ")
        out.append(f"{primary} {secondary}")
        last_visible = (close_b or reading)[-1:]
        after_annotation = True

    pos = 0
    for m in TOKEN_REGEX.finditer(text):
        if m.start() > pos:
            emit_text(text[pos:m.start()])
        if m.group(1):
            emit_code(m.group(1))
        else:
            emit_annotation(m.group(2))
        pos = m.end()
    if pos < len(text):
        emit_text(text[pos:])

    return ''.join(out)


def convert_to_jyutping(text, pinyin_color="§7", pinyin_case="title", bracket_style="parentheses", recall=False):
    """Converts Chinese text to Cantonese Jyutping annotations."""
    return convert_to_pinyin(
        text,
        pinyin_color=pinyin_color,
        pinyin_style="jyutping",
        pinyin_case=pinyin_case,
        bracket_style=bracket_style,
        recall=recall
    )


def convert_to_bopomofo(text, pinyin_color="§7", bracket_style="parentheses", recall=False):
    """Converts Chinese text to Bopomofo (Zhuyin) annotations."""
    return convert_to_pinyin(
        text,
        pinyin_color=pinyin_color,
        pinyin_style="bopomofo",
        bracket_style=bracket_style,
        recall=recall
    )


def is_command_key(key):
    """Matches keys related to command syntax, arguments, parsers, and command feedback."""
    return key.startswith((
        'command.', 'commands.',
        'argument.', 'arguments.',
        'parsing.', 'snbt.parser.',
        'clear.failed.', 'slot.',
        'predicate.unknown', 'item_modifier.unknown'
    ))


def should_annotate(key, value, scope="all", edition="java"):
    """Decides whether a translation value is annotated under the given annotation scope."""
    if scope != "names":
        return True
    prefixes = BEDROCK_NAME_PREFIXES if edition == "bedrock" else JAVA_NAME_PREFIXES
    if not key.startswith(prefixes):
        return False
    if SENTENCE_PUNCT_REGEX.search(value):
        return False
    return len(''.join(CJK_REGEX.findall(value))) <= MAX_NAME_CJK_CHARS


def convert_lang_data(
    lang_data,
    en_us_data,
    pinyin_style="marks",
    is_classical=False,
    annotate="all",
    **annotation
):
    """Annotates a Java language dict, keeping English for command keys."""
    converted = {}
    for key, value in lang_data.items():
        if is_command_key(key):
            # Keys without an English source belong to other game versions; omit them rather than leak Chinese
            if key in en_us_data:
                converted[key] = en_us_data[key]
        elif should_annotate(key, value, annotate, "java"):
            converted[key] = convert_to_pinyin(
                value, is_classical=is_classical, pinyin_style=pinyin_style, **annotation
            )
        else:
            converted[key] = value
    return converted


def variant_description(pinyin_style, recall):
    style = canonical_style(pinyin_style)
    if recall:
        return "Minecraft Chinese with Pinyin - Recall Mode (Un-translated Commands)"
    if style == "numbers":
        return "Minecraft Chinese with Pinyin - Tone Numbers (Un-translated Commands)"
    if style == "bopomofo":
        return "Minecraft Chinese with Zhuyin - Bopomofo (Un-translated Commands)"
    if style == "jyutping":
        return "Minecraft Chinese with Jyutping - Cantonese (Un-translated Commands)"
    if style == "plain":
        return "Minecraft Chinese with Pinyin - Plain (Un-translated Commands)"
    return "Minecraft Chinese with Pinyin (Un-translated Commands)"


def variant_label(pinyin_style, recall):
    """Short label distinguishing a non-standard variant (e.g. in the Bedrock pack name)."""
    if recall:
        return "Recall Mode"
    return {
        "numbers": "Tone Numbers",
        "plain": "Plain",
        "bopomofo": "Zhuyin",
        "jyutping": "Jyutping",
    }.get(canonical_style(pinyin_style))


def build_pack_mcmeta(pack_format, description, languages):
    """Builds pack.mcmeta valid both before and after the 1.21.9 (format 65) pack metadata change."""
    fmt = int(pack_format[0] if isinstance(pack_format, (list, tuple)) else pack_format)
    min_fmt = min(MIN_SUPPORTED_PACK_FORMAT, fmt)
    return {
        "pack": {
            "pack_format": fmt,
            "supported_formats": {"min_inclusive": min_fmt, "max_inclusive": fmt},
            "min_format": min_fmt,
            "max_format": fmt,
            "description": description
        },
        "language": {
            code: {"name": name, "region": region, "bidirectional": False}
            for code, name, region in languages
        }
    }


def _reset_dir(path):
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path, exist_ok=True)


def _write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def find_pack_icon():
    return next((p for p in PACK_ICON_CANDIDATES if os.path.exists(p)), None)


def _copy_pack_icon(dest_path):
    icon = find_pack_icon()
    if icon:
        shutil.copy(icon, dest_path)
        return True
    print(f"⚠️  WARNING: Pack icon not found ({', '.join(PACK_ICON_CANDIDATES)}); the pack will have no icon.")
    return False


def _zip_dir(src_dir, archive_path):
    """Creates a deterministic archive (sorted entries, fixed timestamps) of src_dir."""
    entries = []
    for root, dirs, files in os.walk(src_dir):
        dirs.sort()
        for file in sorted(files):
            file_path = os.path.join(root, file)
            entries.append((os.path.relpath(file_path, src_dir).replace(os.sep, "/"), file_path))
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, file_path in entries:
            info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(file_path, "rb") as f:
                zf.writestr(info, f.read())


def build_pack_variant(
    dist_dir,
    pack_name,
    pack_format,
    target_langs,
    raw_langs,
    en_us_data,
    pinyin_style="marks",
    recall=False,
    annotate="all",
    zip_filename="Pinyin_Resource_Pack.zip",
    no_zip=False,
    **annotation
):
    """Builds a specific Java resource pack variant."""
    pack_dir = os.path.join(dist_dir, pack_name)
    _reset_dir(pack_dir)
    assets_dir = os.path.join(pack_dir, "assets", "minecraft", "lang")
    os.makedirs(assets_dir, exist_ok=True)
    annotation = dict(annotation, recall=recall)

    converted = {}
    for lang in target_langs:
        print(f"Applying Pinyin transformation to {lang}...")
        converted[lang] = convert_lang_data(
            raw_langs[lang], en_us_data,
            pinyin_style=pinyin_style,
            is_classical=(lang == "lzh.json"),
            annotate=annotate,
            **annotation
        )
        _write_json(os.path.join(assets_dir, lang), converted[lang])
        print(f"✅ {lang} generated with Pinyin")

    languages = []
    for code, name, region, source, lang_style in CUSTOM_LANGS:
        if source not in raw_langs:
            continue
        if lang_style is None and source in converted:
            data = dict(converted[source])
        else:
            data = convert_lang_data(
                raw_langs[source], en_us_data,
                pinyin_style=lang_style or pinyin_style,
                annotate=annotate,
                **annotation
            )
        data["language.code"] = code
        data["language.name"] = name
        data["language.region"] = region
        _write_json(os.path.join(assets_dir, f"{code}.json"), data)
        languages.append((code, name, region))
        print(f"✅ {code}.json custom language generated for {pack_name}")

    if "zh_cn.json" in converted:
        # English (US) override: English clients see Chinese with Pinyin (labeled clearly in the menu)
        en_us_out = dict(converted["zh_cn.json"])
        en_us_out["language.code"] = "en_us"
        en_us_out["language.name"] = "English"
        en_us_out["language.region"] = "US (Chinese Pinyin Fallback)"
        _write_json(os.path.join(assets_dir, "en_us.json"), en_us_out)
        print(f"✅ en_us.json fallback generated for {pack_name}")

    mcmeta = build_pack_mcmeta(pack_format, variant_description(pinyin_style, recall), languages)
    _write_json(os.path.join(pack_dir, "pack.mcmeta"), mcmeta)
    print(f"✅ pack.mcmeta generated for {pack_name}")

    _copy_pack_icon(os.path.join(pack_dir, "pack.png"))

    if not no_zip:
        if not zip_filename.endswith(".zip"):
            zip_filename += ".zip"
        zip_path = os.path.join(dist_dir, zip_filename)
        print(f"Creating ZIP archive ({zip_filename})...")
        _zip_dir(pack_dir, zip_path)
        print(f"✅ Resource pack archive created: {zip_path}")

    print(f"🎉 Build completed successfully in {pack_dir}")


BEDROCK_TEXTS_BASE_URL = "https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/texts"


def process_bedrock_lang(
    raw_text,
    en_us_dict,
    pinyin_color="§7",
    pinyin_style="marks",
    pinyin_case="title",
    bracket_style="parentheses",
    recall=False,
    annotate="all",
    tone_colors=False,
    tone_palette=None
):
    """Processes lines of a Bedrock .lang file, transforming text and preserving English commands."""
    output_lines = []
    for line in raw_text.splitlines():
        trimmed = line.strip()
        if not trimmed or trimmed.startswith(("#", "//")):
            output_lines.append(line)
            continue
        if "=" in line:
            key, _, val = line.partition("=")
            key = key.strip()
            comment_suffix = ""
            if "\t#" in val:
                val, comment_suffix = val.split("\t#", 1)
                comment_suffix = "\t#" + comment_suffix

            if is_command_key(key):
                if key not in en_us_dict:
                    # No English source for this command string: omit it rather than leak Chinese
                    continue
                clean_val = en_us_dict[key]
            elif should_annotate(key, val, annotate, "bedrock"):
                clean_val = convert_to_pinyin(
                    val,
                    pinyin_color=pinyin_color,
                    pinyin_style=pinyin_style,
                    pinyin_case=pinyin_case,
                    bracket_style=bracket_style,
                    recall=recall,
                    tone_colors=tone_colors,
                    tone_palette=tone_palette
                )
            else:
                clean_val = val
            output_lines.append(f"{key}={clean_val}{comment_suffix}")
        else:
            output_lines.append(line)
    return "\n".join(output_lines) + "\n"


def fetch_bedrock_texts(cache_dir=None, session=None, offline=False):
    """Fetches vanilla Bedrock en_US, zh_CN, and zh_TW .lang files (cached)."""
    bedrock_cache_dir = os.path.join(cache_dir, "bedrock") if cache_dir else None
    s = session or requests.Session()
    print("Fetching Bedrock language files...")
    texts = {}
    for name in ("en_US", "zh_CN", "zh_TW"):
        texts[name] = fetch_text(
            f"{BEDROCK_TEXTS_BASE_URL}/{name}.lang",
            os.path.join(bedrock_cache_dir, f"{name}.lang") if bedrock_cache_dir else None,
            s,
            offline=offline,
            refresh=True
        )
    return texts


def parse_bedrock_lang(raw_text):
    """Parses a Bedrock .lang file into a key -> value dict (comments stripped)."""
    result = {}
    for line in raw_text.splitlines():
        if "=" in line and not line.strip().startswith(("#", "//")):
            k, _, v = line.partition("=")
            if "\t#" in v:
                v = v.split("\t#", 1)[0]
            result[k.strip()] = v
    return result


def build_bedrock_pack(
    dist_dir,
    texts,
    pack_name="Pinyin_Bedrock_Pack",
    pinyin_style="marks",
    recall=False,
    label=None,
    mcpack_filename="Pinyin_Resource_Pack.mcpack",
    no_zip=False,
    **annotation
):
    """Builds a Minecraft Bedrock Edition resource pack (.mcpack) variant."""
    pack_dir = os.path.join(dist_dir, pack_name)
    _reset_dir(pack_dir)
    texts_dir = os.path.join(pack_dir, "texts")
    os.makedirs(texts_dir, exist_ok=True)

    en_us_dict = parse_bedrock_lang(texts["en_US"])
    converted = {}
    for name in ("zh_CN", "zh_TW"):
        print(f"Applying Pinyin transformation to Bedrock {name}.lang...")
        converted[name] = process_bedrock_lang(
            texts[name], en_us_dict, pinyin_style=pinyin_style, recall=recall, **annotation
        )
        with open(os.path.join(texts_dir, f"{name}.lang"), "w", encoding="utf-8") as f:
            f.write(converted[name])
        print(f"✅ Bedrock texts/{name}.lang generated")

    # en_US.lang override (converted zh_CN so English clients see Pinyin)
    with open(os.path.join(texts_dir, "en_US.lang"), "w", encoding="utf-8") as f:
        f.write(converted["zh_CN"])
    print("✅ Bedrock texts/en_US.lang fallback generated")

    with open(os.path.join(texts_dir, "languages.json"), "w", encoding="utf-8") as f:
        json.dump(["zh_CN", "zh_TW", "en_US"], f, indent=2)
    print("✅ Bedrock texts/languages.json generated")

    style = canonical_style(pinyin_style)
    # UUIDs are stable per variant so installed packs upgrade in place across releases
    header_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"minecraft-chinese-pinyin-bedrock-header-{style}-{recall}"))
    module_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"minecraft-chinese-pinyin-bedrock-module-{style}-{recall}"))
    desc = variant_description(style, recall)

    ver_nums = [int(p) for p in __version__.split(".") if p.isdigit()]
    ver_nums = (ver_nums + [0, 0, 0])[:3]

    manifest = {
        "format_version": 2,
        "header": {
            "name": f"Minecraft Chinese with Pinyin ({label})" if label else "Minecraft Chinese with Pinyin",
            "description": desc,
            "uuid": header_uuid,
            "version": ver_nums,
            "min_engine_version": [1, 20, 0]
        },
        "modules": [
            {
                "description": desc,
                "type": "resources",
                "uuid": module_uuid,
                "version": ver_nums
            }
        ]
    }
    with open(os.path.join(pack_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"✅ Bedrock manifest.json generated for {pack_name}")

    if _copy_pack_icon(os.path.join(pack_dir, "pack_icon.png")):
        print("✅ Bedrock pack_icon.png copied")

    if not no_zip:
        if not mcpack_filename.endswith(".mcpack"):
            mcpack_filename += ".mcpack"
        mcpack_path = os.path.join(dist_dir, mcpack_filename)
        print(f"Creating Bedrock MCPack archive ({mcpack_filename})...")
        _zip_dir(pack_dir, mcpack_path)
        print(f"✅ Bedrock pack archive created: {mcpack_path}")

    print(f"🎉 Bedrock build completed successfully in {pack_dir}")


def build_resource_pack(args):
    """Builds the resource pack (or all variants)."""
    cache_dir = None if args.no_cache else args.cache_dir
    dist_dir = args.output_dir

    # Load custom phonetic overrides and the Jyutping converter
    load_overrides(args.overrides)
    load_jyutping_overrides()

    session = requests.Session()
    session.headers.update({"User-Agent": f"Minecraft-Chinese-Pinyin-Pack-Generator/{__version__}"})

    version_id, version_url = get_version_info(args.version, cache_dir, session, offline=args.offline)
    v_data = get_version_data(version_id, version_url, cache_dir, session, offline=args.offline)
    asset_index_url = v_data["assetIndex"]["url"]

    pack_format, en_us_data = get_client_assets(v_data, cache_dir, session, offline=args.offline)
    print(f"✅ Version resolved: {version_id} (Pack Format: {pack_format}, English keys: {len(en_us_data)})")

    target_langs = [l if l.endswith(".json") else f"{l}.json" for l in args.langs]

    raw_langs = {}
    for lang in target_langs:
        try:
            raw_langs[lang] = get_lang_file(asset_index_url, lang, cache_dir, session, offline=args.offline)
        except Exception as e:
            print(f"❌ Failed to fetch {lang}: {e}")

    if not raw_langs:
        raise RuntimeError("Failed to process any target language files.")

    valid_langs = list(raw_langs.keys())
    annotation = dict(
        pinyin_color=args.pinyin_color,
        pinyin_case=args.pinyin_case,
        bracket_style=args.bracket_style,
        tone_colors=args.tone_colors,
        tone_palette=args.tone_palette,
    )
    stem = re.sub(r'\.(zip|mcpack)$', '', args.zip_name or "Pinyin_Resource_Pack.zip")

    if args.all_variants:
        variants = VARIANTS
    else:
        variants = [("", args.pinyin_style, args.recall, variant_label(args.pinyin_style, args.recall))]

    for suffix, v_style, v_recall, label in variants:
        pack_name = "Pinyin_Resource_Pack" + (f"_{suffix}" if suffix else "")
        zip_name = stem + (f"-{suffix}" if suffix else "") + ".zip"
        print(f"\n--- Building Java variant: {pack_name} ({zip_name}) ---")
        build_pack_variant(
            dist_dir=dist_dir,
            pack_name=pack_name,
            pack_format=pack_format,
            target_langs=valid_langs,
            raw_langs=raw_langs,
            en_us_data=en_us_data,
            pinyin_style=v_style,
            recall=v_recall,
            annotate=args.annotate,
            zip_filename=zip_name,
            no_zip=args.no_zip,
            **annotation
        )

    if args.bedrock or args.all_variants:
        session.headers.update({"User-Agent": f"Minecraft-Chinese-Pinyin-Pack-Generator/{__version__}"})
        texts = fetch_bedrock_texts(cache_dir, session, offline=args.offline)
        for suffix, v_style, v_recall, label in variants:
            pack_name = "Pinyin_Bedrock_Pack" + (f"_{suffix}" if suffix else "")
            mcpack_name = stem + (f"-{suffix}" if suffix else "") + ".mcpack"
            print(f"\n--- Building Bedrock variant: {pack_name} ({mcpack_name}) ---")
            build_bedrock_pack(
                dist_dir=dist_dir,
                texts=texts,
                pack_name=pack_name,
                pinyin_style=v_style,
                recall=v_recall,
                label=label,
                mcpack_filename=mcpack_name,
                no_zip=args.no_zip,
                annotate=args.annotate,
                **annotation
            )

    print("\n" + "=" * 54)
    print(f"✨ Minecraft Chinese with Pinyin Generator v{__version__}")
    print(f"   Target Version:   {version_id} (Pack Format: {pack_format})")
    print(f"   Language Files:   {', '.join(valid_langs)}")
    print(f"   Pinyin Style:     {args.pinyin_style} | Case: {args.pinyin_case} | Brackets: {args.bracket_style}")
    print(f"   Annotation Color: {args.pinyin_color or 'None (plain)'} | Recall: {args.recall}")
    print(f"   Annotate:         {args.annotate} | Tone Colors: {args.tone_colors}")
    print(f"   Offline Mode:     {args.offline}")
    print(f"   Output Directory: {dist_dir}")
    print("=" * 54 + "\n")


BOOL_CONFIG_KEYS = {"recall", "offline", "no_color", "tone_colors"}
CONFIG_KEY_ALIASES = {"color": "pinyin_color", "case": "pinyin_case", "brackets": "bracket_style", "style": "pinyin_style"}
TRUE_VALUES = ("true", "yes", "on", "1")
FALSE_VALUES = ("false", "no", "off", "0", "")


def _parse_bool(key, value):
    if isinstance(value, bool):
        return value
    val = str(value).strip().lower()
    if val in TRUE_VALUES:
        return True
    if val not in FALSE_VALUES:
        print(f"Warning: Invalid boolean for '{key}' in config: {value!r}; using false")
    return False


def load_config(config_path=".config"):
    """Loads settings from a configuration file.
    Supports .config, .ini, .json, and flat key=value format (with inline # or ; comments).
    """
    if not config_path or not os.path.exists(config_path):
        return {}
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
        if not content:
            return {}
        raw = None
        # Support JSON format
        if content.startswith("{"):
            try:
                data = json.loads(content)
                if isinstance(data, dict):
                    raw = data
            except Exception:
                pass
        # Support key=value / INI format
        if raw is None:
            raw = {}
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith(("#", ";", "[")):
                    continue
                if "=" in line:
                    k, _, v = line.partition("=")
                elif ":" in line:
                    k, _, v = line.partition(":")
                else:
                    continue
                v = re.split(r'\s+[#;]', v, maxsplit=1)[0]
                raw[k] = v.strip().strip("'\"")

        config = {}
        for k, v in raw.items():
            key = str(k).strip().lower().replace("-", "_")
            key = CONFIG_KEY_ALIASES.get(key, key)
            config[key] = _parse_bool(key, v) if key in BOOL_CONFIG_KEYS else v
        return config
    except Exception as e:
        print(f"Warning: Failed to load config from {config_path}: {e}")
        return {}


def _resolve_choice(name, cli_value, cfg, default, choices, aliases=None):
    """Resolves an enum setting: CLI value, then config, then default (warning on invalid config values)."""
    if cli_value is not None:
        value = str(cli_value).strip().lower()
    elif name in cfg:
        value = str(cfg[name]).strip().lower()
    else:
        return default
    value = (aliases or {}).get(value, value)
    if value not in choices:
        print(f"Warning: Unknown {name} {value!r}; using {default!r} (options: {', '.join(choices)})")
        return default
    return value


def parse_args(args_list=None):
    parser = argparse.ArgumentParser(
        description="Minecraft Chinese with Pinyin Resource Pack Generator"
    )
    parser.add_argument(
        "--config",
        default=".config",
        help="Path to configuration file (default: '.config')"
    )
    parser.add_argument(
        "--version", "-v",
        default=None,
        help="Target Minecraft version (e.g. '1.21.1'). Defaults to latest release."
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="dist",
        help="Output directory (default: 'dist')"
    )
    parser.add_argument(
        "--zip-name",
        default="Pinyin_Resource_Pack.zip",
        help="Base name for output archives; variants append -Numbers / -Recall and Bedrock uses .mcpack (default: 'Pinyin_Resource_Pack.zip')"
    )
    parser.add_argument(
        "--no-zip",
        action="store_true",
        help="Skip creating .zip / .mcpack archives"
    )
    parser.add_argument(
        "--pinyin-color",
        default=None,
        help="Minecraft color code for Pinyin annotations (e.g. '7', '§7', 'gold', or 'none'). Defaults to .config (or '§7')."
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored Pinyin annotations (use plain unstyled text)"
    )
    parser.add_argument(
        "--pinyin-style",
        choices=["marks", "numbers", "plain", "bopomofo", "zhuyin", "jyutping"],
        default=None,
        help="Phonetic style: 'marks' (tone marks), 'numbers' (tone numbers), 'plain' (no tones), 'bopomofo'/'zhuyin' (注音符號), or 'jyutping' (粵拼). Defaults to .config (or 'marks')."
    )
    parser.add_argument(
        "--pinyin-case",
        choices=list(PINYIN_CASES),
        default=None,
        help="Pinyin letter casing: 'title' (default, e.g. 'Zuànshí Jiàn'), 'lower' (e.g. 'zuànshí jiàn'), or 'upper' (e.g. 'ZUÀNSHÍ JIÀN'). Defaults to .config (or 'title')."
    )
    parser.add_argument(
        "--bracket-style",
        choices=["parentheses", "brackets", "angle", "slash", "none"],
        default=None,
        help="Bracket enclosure style for annotations: 'parentheses' (default, '(...)'), 'brackets' ('[...]'), 'angle' ('<...>'), 'slash' ('/ ...'), or 'none'. Defaults to .config (or 'parentheses')."
    )
    parser.add_argument(
        "--annotate",
        choices=list(ANNOTATE_SCOPES),
        default=None,
        help="Annotation scope: 'all' (every string, default) or 'names' (only item, block, mob, effect, enchantment, and biome names). Defaults to .config (or 'all')."
    )
    parser.add_argument(
        "--tone-colors",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Color each Pinyin/Zhuyin syllable by tone (see --tone-palette). Defaults to .config (or off)."
    )
    parser.add_argument(
        "--tone-palette",
        default=None,
        help="Five comma-separated colors for tones 1, 2, 3, 4 and neutral (default: 'c,6,a,9,7' = red, gold, green, blue, gray)."
    )
    parser.add_argument(
        "--bedrock",
        action="store_true",
        help="Build Minecraft Bedrock Edition resource pack (.mcpack)"
    )
    parser.add_argument(
        "--recall",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Recall mode: places Pinyin first with Chinese characters in secondary parentheses (e.g. 'Zuànshí Jiàn §7(钻石剑)§r')."
    )
    parser.add_argument(
        "--all-variants",
        action="store_true",
        help="Build all variants (Standard, Numbers, Recall) for Java (.zip) and Bedrock (.mcpack) in a single run."
    )
    parser.add_argument(
        "--offline",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Use locally cached assets in .cache without querying Mojang APIs."
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable local asset caching"
    )
    parser.add_argument(
        "--cache-dir",
        default=".cache",
        help="Directory to cache manifests and asset files (default: '.cache')"
    )
    parser.add_argument(
        "--overrides",
        default=DEFAULT_OVERRIDES_PATH,
        help="Path to custom phonetic overrides JSON (default: 'data/pinyin_overrides.json')"
    )
    parser.add_argument(
        "--langs",
        nargs="+",
        default=["zh_cn.json", "zh_hk.json", "zh_tw.json", "lzh.json"],
        help="Language files to process"
    )
    parsed = parser.parse_args(args_list)

    # Load settings from .config file if present
    cfg = load_config(parsed.config) if parsed.config else {}

    # Resolve pinyin_color with precedence:
    # 1. CLI --no-color flag  2. CLI --pinyin-color  3. .config no_color  4. .config pinyin_color  5. Default "§7"
    if parsed.no_color:
        parsed.pinyin_color = None
    else:
        if parsed.pinyin_color is not None:
            raw_color = parsed.pinyin_color
        elif cfg.get("no_color"):
            raw_color = None
        else:
            raw_color = cfg.get("pinyin_color", "§7")
        try:
            parsed.pinyin_color = normalize_color_code(raw_color)
        except ValueError as e:
            print(f"Warning: {e}; using §7")
            parsed.pinyin_color = "§7"

    parsed.pinyin_style = _resolve_choice("pinyin_style", parsed.pinyin_style, cfg, "marks", PINYIN_STYLES, STYLE_ALIASES)
    parsed.pinyin_case = _resolve_choice("pinyin_case", parsed.pinyin_case, cfg, "title", PINYIN_CASES)
    parsed.bracket_style = _resolve_choice(
        "bracket_style", parsed.bracket_style, cfg, "parentheses",
        ("parentheses", "brackets", "angle", "slash", "none"), CANONICAL_BRACKETS
    )
    parsed.annotate = _resolve_choice("annotate", parsed.annotate, cfg, "all", ANNOTATE_SCOPES)

    # Boolean options: CLI (--x / --no-x) overrides config, fallback False
    for name in ("recall", "offline", "tone_colors"):
        if getattr(parsed, name) is None:
            setattr(parsed, name, bool(cfg.get(name, False)))

    raw_palette = parsed.tone_palette if parsed.tone_palette is not None else cfg.get("tone_palette")
    try:
        parsed.tone_palette = normalize_tone_palette(raw_palette)
    except ValueError as e:
        print(f"Warning: {e}; using default tone palette")
        parsed.tone_palette = DEFAULT_TONE_PALETTE

    return parsed


if __name__ == "__main__":
    args = parse_args()
    build_resource_pack(args)
