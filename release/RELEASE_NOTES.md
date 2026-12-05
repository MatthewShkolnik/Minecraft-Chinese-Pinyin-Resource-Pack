# Minecraft Chinese with Pinyin (v1.2.2)

Welcome to the **v1.2.2** "Polish & Precision" release of the Minecraft Chinese Pinyin Resource Pack.

This release introduces **customizable Pinyin casing** (including standard lowercase orthography), **customizable bracket enclosure styles**, **fast offline pack generation**, refined **typographic boundary spacing**, and domain **polyphonic pronunciation fixes** for key Minecraft terminology.

---

## What's New in v1.2.2

### 1. Pinyin Letter Casing (`pinyin_case`)
* **Standard Lowercase Orthography**: Support for official Hanyu Pinyin orthography rules (GB/T 16159-2012), formatting common nouns and items in clean dictionary lowercase:
  * `title` (default): `钻石剑 §7(Zuànshí Jiàn)§r`
  * `lower`: `钻石剑 §7(zuànshí jiàn)§r`
  * `upper`: `钻石剑 §7(ZUÀNSHÍ JIÀN)§r`
* Fully configurable via `.config` (`pinyin_case = lower`) and CLI flag (`--pinyin-case lower`).

### 2. Bracket & Delimiter Customization (`bracket_style`)
* Choose your preferred enclosure format around phonetic annotations:
  * `parentheses` (default): `钻石剑 §7(Zuànshí Jiàn)§r`
  * `brackets`: `钻石剑 §7[Zuànshí Jiàn]§r`
  * `angle`: `钻石剑 §7<Zuànshí Jiàn>§r`
  * `slash`: `钻石剑 §7/ Zuànshí Jiàn§r`
  * `none`: `钻石剑 §7Zuànshí Jiàn§r`
* Fully configurable via `.config` (`bracket_style = brackets`) and CLI flag (`--bracket-style brackets`).

### 3. Minecraft Domain Polyphone Fixes
* **Multishot Enchantment (`多重射击`)**: Corrected from `Duōzhòng` to `Duōchóng Shèjī` (`chóng` = multiple / layered).
* **Stonecutter (`切石机`)**: Corrected from fourth-tone `Qiè` to first-tone `Qiēshíjī` (from `切割`).
* **Calibrated Sculk Sensor (`校准幽匿感测体`)**: Standardized on `Jiàozhǔn` calibration pronunciation.
* **Stripped Wood (`剥皮`)**: Standardized on formal `Bōpí` over colloquial `Bāopí`.
* **1.21 Trial Chambers & Drops**: Explicit overrides for Heavy Core (`重型核心` -> `Zhòngxíng Héxīn`), Bad Omen (`不祥之兆` -> `Bùxiáng Zhīzhào`), Ominous Bottle (`不祥之瓶`), Ominous Trial (`不祥试炼`), and Wind Charge (`风弹` -> `Fēngdàn`).

### 4. Fast Offline Build Mode (`--offline`)
* The generator can now run completely offline using cached Minecraft assets in `.cache/`:
  ```bash
  python generate_pack.py --offline
  ```
* Bypasses Mojang network queries and builds instantly with zero network dependencies.

### 5. Typographic Boundary Spacing
* Clean boundary spacing between standalone Latin words, numbers, and adjacent Hanzi characters (`Enter 键`, `TNT 方块`, `30 米`), avoiding character collisions in in-game narration and menus while preserving string format placeholders (`%s`, `%d`).

---

## Features from v1.2.1 & v1.2.0

* **Configuration File (`.config`)**: Persistent settings for annotation color, phonetic style, letter casing, brackets, and study modes.
* **Named Minecraft Colors**: Intuitive color names (`gold`, `gray`, `yellow`, `aqua`, `green`, `red`, `light_purple`, `white`, `none`).
* **Bedrock Edition Export (`.mcpack`)**: Complete cross-platform Bedrock resource pack with official vanilla string translations and 100% English slash command retention.
* **Regional Phonetics & Custom In-Game Languages**:
  * **中文 (注音)** (`zh_zy`) with character-spaced Bopomofo annotations.
  * **廣東話 (粵拼)** (`zh_yue`) with offline LSHK Jyutping dictionary.
* **Learning Modes**: Tone Numbers mode (`--pinyin-style numbers`), Character Recall mode (`--recall`), and multi-pack generation (`--all-variants`).

---

## Release Assets

| File | Type | Description |
| :--- | :--- | :--- |
| `Minecraft-Chinese-Pinyin-v1.2.2.zip` | Java Edition Pack | Standard tone-marked pack with `zh_py`, `zh_zy`, and `zh_yue` |
| `Minecraft-Chinese-Pinyin-v1.2.2-Numbers.zip` | Java Edition Pack | Pinyin tone numbers variant (e.g. `Zuan4shi2 Jian4`) |
| `Minecraft-Chinese-Pinyin-v1.2.2-Recall.zip` | Java Edition Pack | Character recall mode variant (Pinyin first) |
| `Minecraft-Chinese-Pinyin-v1.2.2.mcpack` | Bedrock Edition Pack | Bedrock resource pack for Windows, Android, iOS, and consoles |
| `SHA256SUMS.txt` | Checksums | Cryptographic integrity verification |

---

## Installation

### Java Edition
1. Download `Minecraft-Chinese-Pinyin-v1.2.2.zip` (or Numbers / Recall).
2. Open Minecraft: Java Edition, go to **Options** -> **Resource Packs...** -> **Open Pack Folder**.
3. Drag and drop the `.zip` file into the folder.
4. Move the pack to **Selected** and click **Done**.
5. Under **Options** -> **Language...**, choose **中文 (拼音)**, **中文 (注音)**, **廣東話 (粵拼)**, or your preferred language.

### Bedrock Edition
1. Download `Minecraft-Chinese-Pinyin-v1.2.2.mcpack`.
2. Double-click or open the `.mcpack` file on your device to import into Minecraft.
3. In Minecraft: Bedrock Edition, go to **Settings** -> **Global Resources**, find the pack, and click **Activate**.
