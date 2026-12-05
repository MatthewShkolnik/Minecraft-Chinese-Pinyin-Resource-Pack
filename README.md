# Minecraft Chinese with Pinyin (拼音) Resource Pack

[![Release](https://img.shields.io/badge/Release-v1.3.0-emerald?style=for-the-badge&logo=github)](https://github.com/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/releases)
[![Minecraft Version](https://img.shields.io/badge/Minecraft-Java%20%26%20Bedrock-blue?style=for-the-badge&logo=mojang)](https://minecraft.net)
[![Pack Format](https://img.shields.io/badge/Pack%20Format-32--97%20%7C%20Bedrock-purple?style=for-the-badge)](https://minecraft.wiki/w/Pack_format)
[![CI](https://img.shields.io/github/actions/workflow/status/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/ci.yml?branch=main&style=for-the-badge&label=CI&logo=github-actions)](https://github.com/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Generator-Python%203.9%2B-orange?style=for-the-badge&logo=python)](generate_pack.py)

<p align="center">
  <img src="banner.png" alt="Minecraft Chinese with Pinyin Banner" width="100%">
</p>

A Minecraft resource pack (for both **Java Edition** and **Bedrock Edition**) that displays Chinese characters (Hanzi) alongside tone-marked Pinyin, Zhuyin (Bopomofo), or Cantonese Jyutping for items, blocks, mobs, and UI elements, while keeping all in-game slash commands and parser feedback in standard English.

---

## Features

* **Dual Hanzi and Phonetic Annotations**: Every in-game item, block, mob, and menu string is annotated with pronunciation and tone marks using Chinese word segmentation (`jieba`) and context-aware readings (`pypinyin`, `ToJyutping`).
* **Minecraft Bedrock Edition Export (`.mcpack`)**: Ready-to-install Bedrock resource packs (Standard, Tone Numbers, and Recall Mode) with `manifest.json`, `pack_icon.png`, and official vanilla `.lang` translations from Mojang's bedrock-samples repository.
* **Muted Pinyin Styling (`§7` Gray)**: Pronunciation annotations appear in subtle gray `§7(...)§r` so Chinese characters remain visually dominant. Colors already present in the game text are restored after each annotation.
* **Regional Phonetic Guides**:
  * **Mandarin Pinyin (`zh_py`)**: **中文 (拼音)**, Simplified characters with tone-marked Pinyin.
  * **Traditional Characters with Pinyin (`zh_pyt`)**: **中文 (繁體拼音)**, Taiwan Traditional characters with Pinyin (e.g. `鑽石劍 §7(Zuànshí Jiàn)§r`).
  * **Taiwan Zhuyin / Bopomofo (`zh_zy`)**: **中文 (注音)**, with Bopomofo annotations (e.g. `鑽石劍 §7(ㄗㄨㄢˋ ㄕˊ ㄐㄧㄢˋ)§r`).
  * **Cantonese Jyutping (`zh_yue`)**: **廣東話 (粵拼)**, with LSHK Jyutping annotations (e.g. `鑽石劍 §7(zyun3 sek6 gim3)§r`).
* **Learning Modes & Multi-Variants**:
  * **Standard Tone Marks**: `钻石剑 §7(Zuànshí Jiàn)§r`
  * **Tone Numbers (`--pinyin-style numbers`)**: `钻石剑 §7(Zuan4shi2 Jian4)§r`
  * **Character Recall Mode (`--recall`)**: Inverts display order to test character recognition: `Zuànshí Jiàn §7(钻石剑)§r`
  * **Tone Colors (`--tone-colors`)**: Colors each syllable by tone (1st red, 2nd gold, 3rd green, 4th blue, neutral gray), like popular study apps: `钻石剑 §7(§9Zuàn§6shí §9Jiàn§7)§r`
  * **Names-Only Annotation (`--annotate names`)**: Annotates only item, block, mob, effect, enchantment, and biome names, leaving menus and long tooltips as plain Chinese.
  * **Pinyin Letter Casing (`--pinyin-case lower`)**: TitleCase (`Zuànshí Jiàn`), dictionary lowercase (`zuànshí jiàn`), or uppercase (`ZUÀNSHÍ JIÀN`).
  * **Custom Bracket Enclosures (`--bracket-style brackets`)**: Parentheses `(...)`, square brackets `[...]`, angle brackets `<...>`, slashes `/ ...`, or plain un-bracketed annotations.
* **Standard Pinyin Orthography**: Syllable-separating apostrophes (`图案` -> `Tú'àn`) and `ü` in tone-number style (`绿色` -> `Lü4se4`).
* **Broad CJK Unicode Coverage**: Supports standard BMP Hanzi as well as CJK Extension A, compatibility, and supplementary plane characters (e.g. `䃮` cobblestone, `㭜` acacia, `䦪` creaking, `𥹉`).
* **Domain Polyphone Overrides (`data/pinyin_overrides.json`)**: Fine-tuned pronunciation for Minecraft terminology in both Simplified and Traditional forms (e.g. `多重射击` -> `Duōchóng Shèjī`, `切石机` -> `Qiēshíjī`, `闪长岩` -> `Shǎnchángyán`, `切换` -> `Qiēhuàn`, `校频`/`校準` -> `Jiào-`, `重生錨` -> `Chóngshēngmáo`, `重锤` -> `Zhòngchuí`, `藏宝图` -> `Cángbǎotú`, `附魔` -> `Fùmó`). Cantonese overrides live in `data/jyutping_overrides.json`.
* **100% English Commands Preserved**: All command syntax, arguments, error parsing strings, and command feedback (`/give`, `/teleport`, `/locate`, `/gamerule`, argument helpers, SNBT parsing) remain in standard English to maintain muscle memory and autocomplete functionality across both Java and Bedrock editions.
* **Multi-Version Compatibility**: `pack.mcmeta` declares pack formats 32 through the targeted release (97 for Java 26.3) using both the legacy `supported_formats` field and the `min_format`/`max_format` fields required since Java 1.21.9.
* **Fast Offline Generation**: Includes a Python generator with `--offline` build support from local asset cache without network overhead. Archives are deterministic (sorted entries, fixed timestamps), so rebuilding with the same Python/zlib build produces identical checksums.

---

## Use Cases

* **Language Learning**: Learn vocabulary and character pronunciation through in-game context without relying on standalone flashcards.
* **Multiplayer and International Servers**: Navigate Chinese-language Minecraft servers, inventories, trade menus, and chat references without translation friction.
* **Heritage Speakers**: Bridge existing conversational spoken Mandarin with character recognition using Pinyin phonetic guides.
* **Server Administration**: Maintain and execute command blocks, macros, and server commands without broken syntax or localized command arguments.
* **Bilingual Content Creation**: Produce dual-language content accessible to both English- and Chinese-speaking audiences.

---

## In-Game Examples

| Item / Concept | Standard English | Vanilla Chinese | Pinyin Resource Pack |
| :--- | :--- | :--- | :--- |
| Diamond Sword | Diamond Sword | 钻石剑 | `钻石剑 (Zuànshí Jiàn)` |
| Mace | Mace | 重锤 | `重锤 (Zhòngchuí)` |
| Creeper | Creeper | 苦力怕 | `苦力怕 (Kǔlìpà)` |
| Crafting Table | Crafting Table | 工作台 | `工作台 (Gōngzuòtái)` |
| Golden Apple | Golden Apple | 金苹果 | `金苹果 (Jīnpíngguǒ)` |
| Diorite | Diorite | 闪长岩 | `闪长岩 (Shǎnchángyán)` |
| End Rod | End Rod | 末地烛 | `末地烛 (Mòdì Zhú)` |
| Cobblestone (Classical) | Cobblestone | 䃮 | `䃮 (Tán)` |
| Commands | `/gamerule keepInventory true` | `游戏规则...` | `/gamerule keepInventory true` (English) |

---

## Installation

### Java Edition
1. Download `Minecraft-Chinese-Pinyin-v1.3.0.zip` (or the `-Numbers` / `-Recall` variants) from [Releases](https://github.com/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/releases).
2. In Minecraft: Java Edition, go to **Options** -> **Resource Packs...** -> **Open Pack Folder**.
3. Copy the `.zip` file into the opened `resourcepacks` directory.
4. Move the pack from the **Available** column to the **Selected** column, then click **Done**.
5. Under **Options** -> **Language...**, select:
   * **中文 (拼音)** for Simplified Chinese with Pinyin
   * **中文 (繁體拼音)** for Traditional Chinese with Pinyin
   * **中文 (注音)** for Taiwan Bopomofo
   * **廣東話 (粵拼)** for Hong Kong Cantonese Jyutping

### Bedrock Edition
1. Download `Minecraft-Chinese-Pinyin-v1.3.0.mcpack` (or the `-Numbers` / `-Recall` variants) from [Releases](https://github.com/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/releases).
2. Double-click or open the `.mcpack` file on Windows, Android, iOS, or iPadOS to import directly into Minecraft.
3. In Minecraft: Bedrock Edition, navigate to **Settings** -> **Global Resources**, select the pack, and click **Activate**.
4. Choose **简体中文** or **繁體中文** under **Settings** -> **Language**.

> **Note: the pack also replaces English and the vanilla Chinese languages.** While the pack is active, **English (US)** and the built-in Chinese languages (简体中文, 繁體中文 (台灣), 繁體中文 (香港), 文言) show the annotated Chinese text as well. On Java, the English entry is labeled *US (Chinese Pinyin Fallback)*. To play in plain English, disable the pack.

---

## Building from Source

To generate the resource pack from scratch or build all variants:

### 1. Prerequisites
Python 3.9 or newer is required.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run Generator
```bash
# Build standard Java pack
python generate_pack.py

# Build all variants (Standard, Numbers, Recall) for Java (.zip) and Bedrock (.mcpack)
python generate_pack.py --all-variants

# Build Bedrock Edition (.mcpack) as well as the Java pack
python generate_pack.py --bedrock

# Build Tone Numbers variant
python generate_pack.py --pinyin-style numbers

# Build Character Recall variant
python generate_pack.py --recall

# Color each syllable by tone
python generate_pack.py --tone-colors

# Annotate only item, block, mob, effect, enchantment, and biome names
python generate_pack.py --annotate names

# Build with dictionary lowercase Pinyin casing
python generate_pack.py --pinyin-case lower

# Build with square brackets
python generate_pack.py --bracket-style brackets

# Fast offline build using cached assets
python generate_pack.py --offline
```

Boolean options can be turned off from the command line even when `.config` enables them: `--no-recall`, `--no-offline`, `--no-tone-colors`.

### 4. Configuration (`.config`)

You can customize the annotation color, styling, casing, scope, and bracket delimiters in the [`.config`](.config) file instead of passing command-line flags every time. Command-line flags take precedence over `.config`. Inline comments after `#` or `;` are allowed.

```ini
# .config
pinyin_color  = §7           # Formatting code (§7, §6), color name (gray, gold, yellow), or 'none'
pinyin_style  = marks        # marks, numbers, plain, bopomofo, jyutping
pinyin_case   = title        # title (Zuànshí Jiàn), lower (zuànshí jiàn), upper (ZUÀNSHÍ JIÀN)
bracket_style = parentheses  # parentheses (()), brackets ([]), angle (<>), slash (/), none
annotate      = all          # all, names
tone_colors   = false        # true or false
tone_palette  = c,6,a,9,7    # colors for tones 1, 2, 3, 4, neutral
recall        = false        # true or false
offline       = false        # true or false (build from .cache without network queries)
```

Supported color formats (for `pinyin_color` and `tone_palette`):
* **Minecraft formatting codes**: `§7` (muted gray), `§6` (gold), `§e` (yellow), `§a` (green), `§b` (aqua), `§c` (red), `§d` (pink), `§f` (white), etc.
* **Digit/hex codes**: `7`, `6`, `e`, `a`, `b`, `c`, `d`, `f`
* **Color names**: `gray`, `gold`, `yellow`, `green`, `aqua`, `red`, `blue`, `light_purple`, `white`
* **Plain / unstyled text** (`pinyin_color` only): `none`, `off`, `false`

Unknown values are reported as warnings and fall back to the defaults.

### 5. Run Automated Test Suite
```bash
python -m unittest discover -s tests -v
```

The built-asset checks validate `dist/`, so run the generator first (`python generate_pack.py --all-variants`) to test the current output.

---

## Repository Structure

```text
Minecraft-Chinese-Pinyin-Resource-Pack/
├── .config                             # Generator configuration file
├── .github/
│   └── workflows/
│       ├── ci.yml                      # CI: builds all variants, then runs tests (Python 3.9-3.13)
│       └── release.yml                 # Automated multi-variant release workflow
├── data/
│   ├── pinyin_overrides.json           # Mandarin polyphone overrides, segmentation vocabulary, CJK extension readings
│   └── jyutping_overrides.json         # Cantonese Jyutping phrase overrides (on top of ToJyutping)
├── dist/                               # Generated unpacked packs and archives
│   ├── Pinyin_Resource_Pack/           # Java pack (zh_cn, zh_hk, zh_tw, lzh, zh_py, zh_pyt, zh_zy, zh_yue, en_us)
│   ├── Pinyin_Resource_Pack_Numbers/   # Java Tone Numbers variant
│   ├── Pinyin_Resource_Pack_Recall/    # Java Recall Mode variant
│   ├── Pinyin_Bedrock_Pack*/           # Bedrock packs (Standard, _Numbers, _Recall)
│   └── *.zip / *.mcpack                # Archives
├── release/                            # Distribution release assets
│   ├── RELEASE_NOTES.md
│   ├── INSTALL.md
│   ├── SHA256SUMS.txt
│   ├── pack.png                        # Pack icon (256x256), used by the generator
│   ├── curseforge_logo.png             # CurseForge project avatar
│   └── curseforge_banner.png           # CurseForge banner
├── tests/
│   ├── data/pronunciation_cases.json   # Golden pronunciation regression cases
│   └── test_pack.py                    # Automated test suite (44 tests)
├── banner.png                          # Repository banner
├── generate_pack.py                    # Pack generator script
├── requirements.txt                    # Python dependencies
├── LICENSE                             # MIT License
└── README.md                           # Documentation
```

---

## Contributing

Feedback, bug reports, and pull requests are welcome:
* **Polyphonic corrections (多音字)**: Add Mandarin fixes to [`data/pinyin_overrides.json`](data/pinyin_overrides.json) in both Simplified and Traditional forms, and Cantonese fixes to [`data/jyutping_overrides.json`](data/jyutping_overrides.json). Add a matching case to [`tests/data/pronunciation_cases.json`](tests/data/pronunciation_cases.json).
* **Word boundaries**: Add Minecraft vocabulary that should stay together (e.g. `末地`) to the `words` list in `data/pinyin_overrides.json`.
* **New Minecraft versions**: Test compatibility with new snapshots or drops.
* Submit issues and pull requests via the [GitHub Issues](https://github.com/MatthewShkolnik/Minecraft-Chinese-Pinyin-Resource-Pack/issues) page.

---

## License

Distributed under the [MIT License](LICENSE).

Minecraft is a registered trademark of Mojang AB / Microsoft. This project is an independent community resource pack and is not affiliated with Mojang or Microsoft.
