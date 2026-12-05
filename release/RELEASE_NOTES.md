# Minecraft Chinese with Pinyin (v1.3.0)

Welcome to the **v1.3.0** release of the Minecraft Chinese Pinyin Resource Pack.

This release fixes pack compatibility with Java 1.21.9 and newer (including 26.x), restores the pack icon, and corrects pronunciation across every language. It also adds **tone colors**, a **names-only annotation mode**, a **Traditional Chinese with Pinyin** language, and **Bedrock Numbers and Recall packs**. It includes the previously unreleased v1.2.2 features (letter casing, bracket styles, offline builds).

---

## What's New in v1.3.0

### 1. Tone Colors (`tone_colors`)
* Colors each Pinyin or Zhuyin syllable by tone: 1st red, 2nd gold, 3rd green, 4th blue, neutral gray.
  * `钻石剑 §7(§9Zuàn§6shí §9Jiàn§7)§r`
* Customize the palette with `tone_palette = c,6,a,9,7` (codes or color names).
* Enable with `.config` (`tone_colors = true`) or `--tone-colors`. Not applied to Cantonese Jyutping.

### 2. Names-Only Annotation (`annotate`)
* `annotate = names` annotates only item, block, mob, effect, enchantment, and biome names. Menus, tooltips, and long descriptions stay plain Chinese so the interface no longer overflows.
* `annotate = all` (default) keeps annotating every string.

### 3. New Language: 中文 (繁體拼音) (`zh_pyt`)
* Traditional Chinese characters with Mandarin Pinyin, listed next to 中文 (拼音), 中文 (注音), and 廣東話 (粵拼) in the Java Language menu.

### 4. Bedrock Variant Parity
* Bedrock now ships three packs, matching Java: Standard, **Tone Numbers**, and **Recall Mode**.
* Each shows its variant in the Global Resources list (e.g. *Minecraft Chinese with Pinyin (Tone Numbers)*). The standard pack keeps its UUID, so existing installs upgrade in place.

### 5. From the unreleased v1.2.2
* **Pinyin letter casing** (`pinyin_case`): `title` (default), `lower` (GB/T 16159-2012 dictionary orthography), `upper`.
* **Bracket styles** (`bracket_style`): `parentheses`, `brackets`, `angle`, `slash`, `none`.
* **Offline builds** (`--offline`) from cached Minecraft assets.
* **Typographic spacing** between Latin words, numbers, and Hanzi (`Enter 键`, `TNT 方块`, `30 米`).

---

## Bug Fixes

### Compatibility and packaging
* **Java 1.21.9+ / 26.x compatibility**: `pack.mcmeta` now includes the required `min_format` / `max_format` fields alongside `pack_format` and `supported_formats`. It declares formats 32–97 (Java 1.20.5 through 26.3).
* **Missing pack icon**: v1.2.1 release archives had no `pack.png` / `pack_icon.png`. Every `.zip` and `.mcpack` now includes the icon.
* **Stale files in archives**: build folders are cleaned before each build, so leftovers from earlier builds can no longer end up in the archives.
* **Deterministic archives**: sorted entries and fixed timestamps, so rebuilding in the same environment produces identical checksums.

### Pronunciation
* **Mandarin corrections**:
  * 闪长岩 `Shǎnchángyán` (Diorite)
  * 切换 `Qiēhuàn` (31 menu strings)
  * 干海带 `Gānhǎidài` (Dried Kelp)
  * 弹出 `Tánchū`
  * 系上 `Jìshàng`
  * 重置 `Chóngzhì`
  * 重试 `Chóngshì`
  * 校频幽匿感测体 `Jiàopín Yōunì Gǎncètǐ`: the game renamed the Calibrated Sculk Sensor, so the v1.2.2 override never applied.
* **Word boundaries**: Minecraft vocabulary such as 末地 / 末地石 / 下界 / 幽匿 / 山羊角 now stays together (`末地烛` -> `Mòdì Zhú`, not `Mò Dìzhú`).
* **Traditional characters**: all domain overrides now also apply to Traditional text (zh_tw, zh_hk, zh_pyt), e.g. `校準` -> `Jiàozhǔn`, `重生錨` -> `Chóngshēngmáo`, `鑽石` -> `Zuànshí`.
* **Zhuyin (中文 (注音))**: readings now use word context and the overrides instead of single-character defaults:
  * `重生錨` -> `ㄔㄨㄥˊ ㄕㄥ ㄇㄠˊ`
  * `切石機` -> `ㄑㄧㄝ ㄕˊ ㄐㄧ`
  * `鑽石` -> `ㄗㄨㄢˋ ㄕˊ`
* **Cantonese Jyutping (廣東話 (粵拼))**: now powered by `ToJyutping`, which reads whole phrases and covers all characters:
  * `重錘` -> `cung5 ceoi4`
  * `重生錨` -> `cung4 sang1 naau4`
  * `風彈` -> `fung1 daan6`
  * `校準` -> `gaau3 zeon2`

  Characters missing from the old dictionary no longer fall back to Mandarin Pinyin.
* **Pinyin orthography**: syllable-separating apostrophes (`图案` -> `Tú'àn`), and `ü` instead of `v` in Tone Numbers (`绿色` -> `Lü4se4`).

### Formatting
* **Game colors kept**: in strings with their own color codes (mostly Bedrock tips and menus), the color is restored after each annotation instead of being reset to white. Color codes no longer get stray spaces (`§e 重生点`).
* **Recall Mode**: no longer splits Latin words. `PvP`, `macOS` and `FreeSync` stay intact instead of becoming `Pv P`, `mac OS` and `Free Sync`.
* **Placeholder spacing**: annotations are now separated from a following `%s` (`下落的 (Xiàluò De) %s`).

### Configuration and tooling
* **`.config` inline comments**: comments after `#` / `;` are now ignored. Before, copying the README example set the color to the comment text and turned on Recall and Offline mode.
* **`bracket_style = off`** now means no brackets, instead of being read as a boolean and falling back to parentheses.
* Unknown config values are reported and fall back to defaults. `--no-recall`, `--no-offline` and `--no-tone-colors` can override `.config`.
* The test suite (44 tests) no longer needs a local asset cache, CI builds every variant before testing, and the release workflow honors the tag entered for manual runs.

---

## Release Assets

| File | Type | Description |
| :--- | :--- | :--- |
| `Minecraft-Chinese-Pinyin-v1.3.0.zip` | Java Edition Pack | Standard tone-marked pack with `zh_py`, `zh_pyt`, `zh_zy`, and `zh_yue` |
| `Minecraft-Chinese-Pinyin-v1.3.0-Numbers.zip` | Java Edition Pack | Pinyin tone numbers variant (e.g. `Zuan4shi2 Jian4`) |
| `Minecraft-Chinese-Pinyin-v1.3.0-Recall.zip` | Java Edition Pack | Character recall mode variant (Pinyin first) |
| `Minecraft-Chinese-Pinyin-v1.3.0.mcpack` | Bedrock Edition Pack | Standard Bedrock resource pack |
| `Minecraft-Chinese-Pinyin-v1.3.0-Numbers.mcpack` | Bedrock Edition Pack | Bedrock tone numbers variant |
| `Minecraft-Chinese-Pinyin-v1.3.0-Recall.mcpack` | Bedrock Edition Pack | Bedrock recall mode variant |
| `SHA256SUMS.txt` | Checksums | Cryptographic integrity verification |

---

## Installation

### Java Edition
1. Download `Minecraft-Chinese-Pinyin-v1.3.0.zip` (or Numbers / Recall).
2. Open Minecraft: Java Edition, go to **Options** -> **Resource Packs...** -> **Open Pack Folder**.
3. Drag and drop the `.zip` file into the folder.
4. Move the pack to **Selected** and click **Done**.
5. Under **Options** -> **Language...**, choose **中文 (拼音)**, **中文 (繁體拼音)**, **中文 (注音)**, **廣東話 (粵拼)**, or your preferred language.

### Bedrock Edition
1. Download `Minecraft-Chinese-Pinyin-v1.3.0.mcpack` (or Numbers / Recall).
2. Double-click or open the `.mcpack` file on your device to import into Minecraft.
3. In Minecraft: Bedrock Edition, go to **Settings** -> **Global Resources**, find the pack, and click **Activate**.

**Note:** while the pack is active, English and the vanilla Chinese languages also show the annotated text. Disable the pack to play in plain English.
