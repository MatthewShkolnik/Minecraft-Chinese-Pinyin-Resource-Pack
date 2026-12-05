import os
import json
import re
import tempfile
import unittest
import zipfile
from generate_pack import (
    CJK_REGEX,
    is_command_key,
    convert_to_pinyin,
    convert_to_jyutping,
    convert_to_bopomofo,
    convert_lang_data,
    process_bedrock_lang,
    should_annotate,
    build_pack_mcmeta,
    build_pack_variant,
    build_bedrock_pack,
    load_overrides,
    load_jyutping_overrides,
    load_config,
    parse_args,
    normalize_color_code,
    normalize_bracket_style,
    normalize_tone_palette,
    BRACKET_STYLES,
    DEFAULT_TONE_PALETTE,
    VARIANTS,
    fetch_json,
    get_version_info,
    __version__
)

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
OVERRIDES_PATH = os.path.join(TESTS_DIR, "..", "data", "pinyin_overrides.json")


def write_temp_config(text):
    f = tempfile.NamedTemporaryFile("w", delete=False, suffix=".config", encoding="utf-8")
    f.write(text)
    f.close()
    return f.name

class TestPinyinGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        overrides_path = os.path.join(os.path.dirname(__file__), "..", "data", "pinyin_overrides.json")
        overrides_path = os.path.abspath(overrides_path)
        load_overrides(overrides_path)

    def test_cjk_regex_coverage(self):
        """Verify CJK regex matches BMP, Extension A, compatibility, and supplementary plane."""
        # BMP
        self.assertTrue(CJK_REGEX.search("钻石剑"))
        # Extension A
        self.assertTrue(CJK_REGEX.search("䃮")) # Cobblestone
        self.assertTrue(CJK_REGEX.search("㭜")) # Acacia
        self.assertTrue(CJK_REGEX.search("䦪")) # Creaking
        # Supplementary plane (Extension B+)
        self.assertTrue(CJK_REGEX.search("𥹉"))

    def test_polyphone_overrides(self):
        """Verify Minecraft domain polyphone overrides are applied accurately."""
        # 重锤 should be Zhòngchuí (heavy hammer), not Chóngchuí
        res_mace = convert_to_pinyin("重锤")
        self.assertIn("Zhòng", res_mace)

        # 藏宝图 should be Cángbǎotú
        res_map = convert_to_pinyin("藏宝图")
        self.assertIn("Cáng", res_map)

        # 附魔 should be Fùmó
        res_enchant = convert_to_pinyin("附魔")
        self.assertIn("Fùmó", res_enchant)

    def test_extension_a_pinyin(self):
        """Verify CJK Extension A characters receive Pinyin annotations."""
        # Unstyled (plain)
        res_cobble = convert_to_pinyin("䃮", is_classical=True, pinyin_color=None)
        self.assertEqual(res_cobble, "䃮 (Tán)")

        res_acacia = convert_to_pinyin("㭜木", is_classical=True, pinyin_color=None)
        self.assertEqual(res_acacia, "㭜木 (Yuè Mù)")

        res_creaking = convert_to_pinyin("䦪鬼", is_classical=True, pinyin_color=None)
        self.assertEqual(res_creaking, "䦪鬼 (Kù Guǐ)")

        # Styled with default §7
        res_cobble_styled = convert_to_pinyin("䃮", is_classical=True)
        self.assertEqual(res_cobble_styled, "䃮 §7(Tán)§r")

    def test_typography_spacing(self):
        """Verify boundary space is added between closing parenthesis and Latin tokens."""
        raw = "按下Enter键"
        converted_plain = convert_to_pinyin(raw, pinyin_color=None)
        self.assertIn(") Enter", converted_plain)

        converted_styled = convert_to_pinyin(raw, pinyin_color="§7")
        self.assertIn(")§r Enter", converted_styled)

    def test_pinyin_color_styling(self):
        """Verify Pinyin color codes and reset codes are formatted correctly."""
        # Default is §7
        res_default = convert_to_pinyin("钻石剑")
        self.assertEqual(res_default, "钻石剑 §7(Zuànshí Jiàn)§r")

        # Custom color code '7' or '§7'
        res_code = convert_to_pinyin("钻石剑", pinyin_color="7")
        self.assertEqual(res_code, "钻石剑 §7(Zuànshí Jiàn)§r")

        # Another color e.g. gold §6
        res_gold = convert_to_pinyin("钻石剑", pinyin_color="6")
        self.assertEqual(res_gold, "钻石剑 §6(Zuànshí Jiàn)§r")

        # Named colors
        res_named_gold = convert_to_pinyin("钻石剑", pinyin_color="gold")
        self.assertEqual(res_named_gold, "钻石剑 §6(Zuànshí Jiàn)§r")

        res_named_yellow = convert_to_pinyin("钻石剑", pinyin_color="yellow")
        self.assertEqual(res_named_yellow, "钻石剑 §e(Zuànshí Jiàn)§r")

        res_named_gray = convert_to_pinyin("钻石剑", pinyin_color="gray")
        self.assertEqual(res_named_gray, "钻石剑 §7(Zuànshí Jiàn)§r")

        # Disabled color / plain
        res_plain = convert_to_pinyin("钻石剑", pinyin_color=None)
        self.assertEqual(res_plain, "钻石剑 (Zuànshí Jiàn)")

        res_none = convert_to_pinyin("钻石剑", pinyin_color="none")
        self.assertEqual(res_none, "钻石剑 (Zuànshí Jiàn)")

    def test_config_file_color_loading(self):
        """Verify color configuration can be read from a .config file in both INI/key-value and JSON formats."""
        import tempfile

        # 1. Test key=value format
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write("# Minecraft config\npinyin_color = §6\n")
            tmp_cfg = f.name
        try:
            parsed = parse_args(["--config", tmp_cfg])
            self.assertEqual(parsed.pinyin_color, "§6")
        finally:
            os.remove(tmp_cfg)

        # 2. Test named color in config
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write("color = gold\n")
            tmp_cfg = f.name
        try:
            parsed = parse_args(["--config", tmp_cfg])
            self.assertEqual(parsed.pinyin_color, "§6")
        finally:
            os.remove(tmp_cfg)

        # 3. Test JSON format config
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write('{"pinyin_color": "aqua"}\n')
            tmp_cfg = f.name
        try:
            parsed = parse_args(["--config", tmp_cfg])
            self.assertEqual(parsed.pinyin_color, "§b")
        finally:
            os.remove(tmp_cfg)

        # 4. Test no_color in config
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write("no_color = true\n")
            tmp_cfg = f.name
        try:
            parsed = parse_args(["--config", tmp_cfg])
            self.assertIsNone(parsed.pinyin_color)
        finally:
            os.remove(tmp_cfg)

        # 5. Test CLI override over config
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write("pinyin_color = §6\n")
            tmp_cfg = f.name
        try:
            # CLI --pinyin-color overrides config
            parsed = parse_args(["--config", tmp_cfg, "--pinyin-color", "§e"])
            self.assertEqual(parsed.pinyin_color, "§e")

            # CLI --no-color overrides config
            parsed_none = parse_args(["--config", tmp_cfg, "--no-color"])
            self.assertIsNone(parsed_none.pinyin_color)
        finally:
            os.remove(tmp_cfg)

    def test_pale_garden_and_121_overrides(self):
        """Verify 1.21.4 Pale Garden and mob/block phonetic overrides."""
        # Creaking (嘎枝)
        res_creaking = convert_to_pinyin("嘎枝")
        self.assertIn("Gāzhī", res_creaking)

        # Creaking Heart (嘎枝之心)
        res_heart = convert_to_pinyin("嘎枝之心")
        self.assertIn("Gāzhī Zhīxīn", res_heart)

        # Spawn Egg (刷怪蛋 -> Shuāguàidàn)
        res_egg = convert_to_pinyin("苦力怕刷怪蛋")
        self.assertIn("Shuāguàidàn", res_egg)

        # Breeze (旋风人 -> Xuánfēngrén)
        res_breeze = convert_to_pinyin("旋风人")
        self.assertIn("Xuánfēngrén", res_breeze)

        # Pale Garden (苍白之园)
        res_garden = convert_to_pinyin("苍白之园")
        self.assertIn("Cāngbái Zhīyuán", res_garden)

        # Eyeblossom (眼眸花)
        res_flower = convert_to_pinyin("眼眸花")
        self.assertIn("Yǎnmóu Huā", res_flower)

        # Sticky Piston (粘性活塞 should be Nián, not Zhān)
        res_sticky = convert_to_pinyin("粘性活塞")
        self.assertIn("Niánxìng", res_sticky)

    def test_tone_numbers_style(self):
        """Verify Pinyin tone numbers style (TONE3 format)."""
        res_num = convert_to_pinyin("钻石剑", pinyin_style="numbers")
        self.assertEqual(res_num, "钻石剑 §7(Zuan4shi2 Jian4)§r")

        res_mace_num = convert_to_pinyin("重锤", pinyin_style="numbers")
        self.assertEqual(res_mace_num, "重锤 §7(Zhong4chui2)§r")

        res_classical_num = convert_to_pinyin("䃮", is_classical=True, pinyin_style="numbers")
        self.assertEqual(res_classical_num, "䃮 §7(Tan2)§r")

    def test_recall_mode(self):
        """Verify recall mode displays Pinyin first with Hanzi in secondary parentheses."""
        # Styled recall
        res_recall = convert_to_pinyin("钻石剑", recall=True)
        self.assertEqual(res_recall, "Zuànshí Jiàn §7(钻石剑)§r")

        # Unstyled recall
        res_plain_recall = convert_to_pinyin("钻石剑", recall=True, pinyin_color=None)
        self.assertEqual(res_plain_recall, "Zuànshí Jiàn (钻石剑)")

        # Recall with tone numbers
        res_num_recall = convert_to_pinyin("钻石剑", recall=True, pinyin_style="numbers")
        self.assertEqual(res_num_recall, "Zuan4shi2 Jian4 §7(钻石剑)§r")

    def test_recall_typography_spacing(self):
        """Verify recall mode correctly adds boundary spacing between Latin and Pinyin tokens."""
        raw = "按下Enter键"
        res = convert_to_pinyin(raw, recall=True)
        self.assertEqual(res, "Ànxià §7(按下)§r Enter Jiàn §7(键)§r")

    def test_command_key_matching(self):
        """Verify all command, argument, parsing, and parser namespaces match."""
        # Commands
        self.assertTrue(is_command_key("command.compute.result.named.exact"))
        self.assertTrue(is_command_key("commands.gamerule.set"))
        self.assertTrue(is_command_key("commands.fillbiome.no_changes"))
        # Arguments
        self.assertTrue(is_command_key("argument.entity.selector.allPlayers"))
        self.assertTrue(is_command_key("arguments.block.tag.unknown"))
        self.assertTrue(is_command_key("arguments.item.component.malformed"))
        # Parsing
        self.assertTrue(is_command_key("parsing.bool.expected"))
        self.assertTrue(is_command_key("parsing.quote.expected.start"))
        # SNBT parser
        self.assertTrue(is_command_key("snbt.parser.empty_key"))
        self.assertTrue(is_command_key("snbt.parser.expected_decimal_numeral"))
        # Command feedback / errors
        self.assertTrue(is_command_key("clear.failed.multiple"))
        self.assertTrue(is_command_key("slot.unknown"))
        self.assertTrue(is_command_key("predicate.unknown"))
        self.assertTrue(is_command_key("item_modifier.unknown"))

        # Non-command keys should NOT match
        self.assertFalse(is_command_key("item.minecraft.diamond_sword"))
        self.assertFalse(is_command_key("block.minecraft.stone"))
        self.assertFalse(is_command_key("entity.minecraft.creeper"))
        self.assertFalse(is_command_key("gui.done"))

    def test_bopomofo_style(self):
        """Verify Bopomofo (Zhuyin) tone annotation."""
        # Default §7 styling
        res = convert_to_pinyin("鑽石劍", pinyin_style="bopomofo")
        self.assertEqual(res, "鑽石劍 §7(ㄗㄨㄢˋ ㄕˊ ㄐㄧㄢˋ)§r")

        # Via convert_to_bopomofo helper
        res_helper = convert_to_bopomofo("鑽石劍")
        self.assertEqual(res_helper, "鑽石劍 §7(ㄗㄨㄢˋ ㄕˊ ㄐㄧㄢˋ)§r")

        # Unstyled
        res_plain = convert_to_pinyin("鑽石劍", pinyin_style="bopomofo", pinyin_color=None)
        self.assertEqual(res_plain, "鑽石劍 (ㄗㄨㄢˋ ㄕˊ ㄐㄧㄢˋ)")

        # Recall mode
        res_recall = convert_to_pinyin("鑽石劍", pinyin_style="bopomofo", recall=True)
        self.assertEqual(res_recall, "ㄗㄨㄢˋ ㄕˊ ㄐㄧㄢˋ §7(鑽石劍)§r")

    def test_jyutping_style(self):
        """Verify Cantonese Jyutping phonetic annotation."""
        # Default §7 styling
        res = convert_to_pinyin("鑽石劍", pinyin_style="jyutping")
        self.assertEqual(res, "鑽石劍 §7(zyun3 sek6 gim3)§r")

        # Via convert_to_jyutping helper
        res_helper = convert_to_jyutping("鑽石劍")
        self.assertEqual(res_helper, "鑽石劍 §7(zyun3 sek6 gim3)§r")

        # Unstyled
        res_plain = convert_to_pinyin("鑽石劍", pinyin_style="jyutping", pinyin_color=None)
        self.assertEqual(res_plain, "鑽石劍 (zyun3 sek6 gim3)")

        # Recall mode
        res_recall = convert_to_pinyin("鑽石劍", pinyin_style="jyutping", recall=True)
        self.assertEqual(res_recall, "zyun3 sek6 gim3 §7(鑽石劍)§r")

    def test_bedrock_lang_processing(self):
        """Verify processing of Bedrock key=value .lang files and English command preservation."""
        sample_bedrock = (
            "## Sample comments\n"
            "item.diamond_sword.name=钻石剑\n"
            "commands.ability.description=设置一名玩家的能力。\n"
            "accessibility.chat.howtoopen=按 %s 打开聊天\n"
        )
        en_us_dict = {
            "commands.ability.description": "Sets a player's ability."
        }
        processed = process_bedrock_lang(sample_bedrock, en_us_dict)
        self.assertIn("## Sample comments", processed)
        self.assertIn("item.diamond_sword.name=钻石剑 §7(Zuànshí Jiàn)§r", processed)
        self.assertIn("commands.ability.description=Sets a player's ability.", processed)
        self.assertIn("accessibility.chat.howtoopen=按 §7(Àn)§r %s 打开聊天 §7(Dǎkāi Liáotiān)§r", processed)

    def test_polyphone_overrides_v122(self):
        """Verify v1.2.2 polyphone overrides for Minecraft domain terms."""
        # Multishot enchantment (多重射击) should be Duōchóng, not Duōzhòng
        res_multishot = convert_to_pinyin("多重射击")
        self.assertIn("Duōchóng", res_multishot)
        self.assertNotIn("Duōzhòng", res_multishot)

        # Stonecutter (切石机) should be Qiēshíjī, not Qiè
        res_cutter = convert_to_pinyin("切石机")
        self.assertIn("Qiē", res_cutter)
        self.assertNotIn("Qiè", res_cutter)

        # Calibrated Sculk Sensor (校准幽匿感测体) should be Jiàozhǔn
        res_calibrated = convert_to_pinyin("校准幽匿感测体")
        self.assertIn("Jiàozhǔn", res_calibrated)
        self.assertNotIn("Xiàozhǔn", res_calibrated)

        # Stripped wood (剥皮) should be Bōpí
        res_stripped = convert_to_pinyin("剥皮橡木")
        self.assertIn("Bōpí", res_stripped)
        self.assertNotIn("Bāopí", res_stripped)

        # Heavy Core (重型核心)
        res_core = convert_to_pinyin("重型核心")
        self.assertIn("Zhòngxíng", res_core)

        # Bad Omen / Ominous Bottle (不祥之兆, 不祥之瓶, 不祥试炼)
        res_omen = convert_to_pinyin("不祥之兆")
        self.assertIn("Bùxiáng", res_omen)
        res_bottle = convert_to_pinyin("不祥之瓶")
        self.assertIn("Bùxiáng", res_bottle)
        res_trial = convert_to_pinyin("不祥试炼")
        self.assertIn("Bùxiáng", res_trial)

        # Wind charge (风弹)
        res_wind = convert_to_pinyin("旋风人的风弹")
        self.assertIn("Fēngdàn", res_wind)

    def test_pinyin_casing(self):
        """Verify pinyin_case options (title, lower, upper)."""
        # Title case (default)
        res_title = convert_to_pinyin("钻石剑", pinyin_case="title")
        self.assertEqual(res_title, "钻石剑 §7(Zuànshí Jiàn)§r")

        # Lower case (standard Hanyu Pinyin orthography)
        res_lower = convert_to_pinyin("钻石剑", pinyin_case="lower")
        self.assertEqual(res_lower, "钻石剑 §7(zuànshí jiàn)§r")

        # Upper case
        res_upper = convert_to_pinyin("钻石剑", pinyin_case="upper")
        self.assertEqual(res_upper, "钻石剑 §7(ZUÀNSHÍ JIÀN)§r")

        # Lower case with tone numbers
        res_num_lower = convert_to_pinyin("钻石剑", pinyin_style="numbers", pinyin_case="lower")
        self.assertEqual(res_num_lower, "钻石剑 §7(zuan4shi2 jian4)§r")

        # Lower case with Classical Chinese
        res_lzh_lower = convert_to_pinyin("䃮", is_classical=True, pinyin_case="lower")
        self.assertEqual(res_lzh_lower, "䃮 §7(tán)§r")

        # Upper case with Jyutping
        res_jy_upper = convert_to_pinyin("鑽石劍", pinyin_style="jyutping", pinyin_case="upper")
        self.assertEqual(res_jy_upper, "鑽石劍 §7(ZYUN3 SEK6 GIM3)§r")

        # Recall mode with lower case
        res_recall_lower = convert_to_pinyin("钻石剑", pinyin_case="lower", recall=True)
        self.assertEqual(res_recall_lower, "zuànshí jiàn §7(钻石剑)§r")

    def test_bracket_styles(self):
        """Verify bracket_style options (parentheses, brackets, angle, slash, none)."""
        # Round parentheses (default)
        res_paren = convert_to_pinyin("钻石剑", bracket_style="parentheses")
        self.assertEqual(res_paren, "钻石剑 §7(Zuànshí Jiàn)§r")

        # Square brackets
        res_bracket = convert_to_pinyin("钻石剑", bracket_style="brackets")
        self.assertEqual(res_bracket, "钻石剑 §7[Zuànshí Jiàn]§r")

        # Angle brackets
        res_angle = convert_to_pinyin("钻石剑", bracket_style="angle")
        self.assertEqual(res_angle, "钻石剑 §7<Zuànshí Jiàn>§r")

        # Slash
        res_slash = convert_to_pinyin("钻石剑", bracket_style="slash")
        self.assertEqual(res_slash, "钻石剑 §7/ Zuànshí Jiàn§r")

        # None (un-bracketed)
        res_none = convert_to_pinyin("钻石剑", bracket_style="none")
        self.assertEqual(res_none, "钻石剑 §7Zuànshí Jiàn§r")

        # Unstyled (no color) with square brackets
        res_plain_bracket = convert_to_pinyin("钻石剑", pinyin_color=None, bracket_style="brackets")
        self.assertEqual(res_plain_bracket, "钻石剑 [Zuànshí Jiàn]")

        # Recall mode with square brackets
        res_recall_bracket = convert_to_pinyin("钻石剑", bracket_style="brackets", recall=True)
        self.assertEqual(res_recall_bracket, "Zuànshí Jiàn §7[钻石剑]§r")

        # Recall mode with slash
        res_recall_slash = convert_to_pinyin("钻石剑", bracket_style="slash", recall=True)
        self.assertEqual(res_recall_slash, "Zuànshí Jiàn §7/ 钻石剑§r")

    def test_config_casing_and_brackets(self):
        """Verify pinyin_case, bracket_style, and offline options can be loaded from .config."""
        import tempfile

        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".config") as f:
            f.write("pinyin_case = lower\nbracket_style = brackets\noffline = true\n")
            tmp_cfg = f.name
        try:
            parsed = parse_args(["--config", tmp_cfg])
            self.assertEqual(parsed.pinyin_case, "lower")
            self.assertEqual(parsed.bracket_style, "brackets")
            self.assertTrue(parsed.offline)

            # CLI flag overrides config
            parsed_override = parse_args(["--config", tmp_cfg, "--pinyin-case", "upper", "--bracket-style", "angle"])
            self.assertEqual(parsed_override.pinyin_case, "upper")
            self.assertEqual(parsed_override.bracket_style, "angle")
        finally:
            os.remove(tmp_cfg)

    def test_offline_mode(self):
        """Verify offline mode behavior with cache and missing files (no dependency on a local .cache)."""
        with tempfile.TemporaryDirectory() as cache_dir:
            manifest = {
                "latest": {"release": "26.3"},
                "versions": [{"id": "26.3", "url": "https://piston-meta.mojang.com/v1/packages/x/26.3.json"}]
            }
            with open(os.path.join(cache_dir, "version_manifest_v2.json"), "w", encoding="utf-8") as f:
                json.dump(manifest, f)

            # When cache exists, offline mode retrieves version info successfully
            v_id, v_url = get_version_info(target_version="26.3", cache_dir=cache_dir, offline=True)
            self.assertEqual(v_id, "26.3")
            self.assertTrue(v_url.startswith("http"))

            # Latest release is resolved from the cached manifest
            self.assertEqual(get_version_info(cache_dir=cache_dir, offline=True)[0], "26.3")

            # When cache is missing and offline=True, fetch_json raises RuntimeError
            with self.assertRaises(RuntimeError) as ctx:
                fetch_json("https://dummy.example.com", cache_path=os.path.join(cache_dir, "missing.json"), offline=True)
            self.assertIn("Offline mode", str(ctx.exception))

    def test_bedrock_casing_and_brackets(self):
        """Verify process_bedrock_lang applies custom casing and bracket styling."""
        raw = "item.diamond_sword.name=钻石剑\n"
        res = process_bedrock_lang(raw, {}, pinyin_case="lower", bracket_style="brackets")
        self.assertIn("item.diamond_sword.name=钻石剑 §7[zuànshí jiàn]§r", res)



class TestV130(unittest.TestCase):
    """Regression tests for v1.3.0 bug fixes and features."""

    @classmethod
    def setUpClass(cls):
        load_overrides(os.path.abspath(OVERRIDES_PATH))
        load_jyutping_overrides()

    # --- Pronunciation -----------------------------------------------------------------------

    def test_golden_pronunciations(self):
        """Every golden case (Simplified, Traditional, Zhuyin, Jyutping, Classical) matches exactly."""
        with open(os.path.join(TESTS_DIR, "data", "pronunciation_cases.json"), encoding="utf-8") as f:
            cases = json.load(f)["cases"]
        for case in cases:
            with self.subTest(text=case["text"], style=case.get("style", "marks")):
                result = convert_to_pinyin(
                    case["text"],
                    is_classical=case.get("classical", False),
                    pinyin_style=case.get("style", "marks"),
                    pinyin_color=None
                )
                self.assertEqual(result, case["expected"])

    def test_jyutping_never_falls_back_to_mandarin(self):
        """Characters missing from the old 2,050-entry dictionary get real Jyutping."""
        res = convert_to_pinyin("錶劃寸詞頗賦陣窄副唯揮象晴疫予", pinyin_style="jyutping", pinyin_color=None)
        self.assertNotRegex(res, r'\b(zh|ch|sh|x|q)[a-zü]*\d')
        self.assertIn("biu1 waak6 cyun3", res)

    def test_pinyin_apostrophe(self):
        """GB/T 16159: a syllable starting with a/o/e inside a word is preceded by an apostrophe."""
        self.assertEqual(convert_to_pinyin("图案", pinyin_color=None), "图案 (Tú'àn)")
        self.assertEqual(convert_to_pinyin("图案", pinyin_color=None, pinyin_case="upper"), "图案 (TÚ'ÀN)")
        self.assertEqual(convert_to_pinyin("图案", pinyin_color=None, pinyin_style="plain"), "图案 (Tu'an)")
        # Word-initial vowels and tone numbers take no apostrophe
        self.assertEqual(convert_to_pinyin("恶魂", pinyin_color=None), "恶魂 (Èhún)")
        self.assertEqual(convert_to_pinyin("图案", pinyin_color=None, pinyin_style="numbers"), "图案 (Tu2an4)")

    # --- Formatting and spacing --------------------------------------------------------------

    def test_formatting_codes_are_preserved(self):
        """Source § codes are re-applied after annotations and never treated as Latin words."""
        self.assertEqual(
            convert_to_pinyin("设置§e重生点§f，好"),
            "设置 §7(Shèzhì)§r§e 重生点 §7(Chóngshēng Diǎn)§r§e§f，好 §7(Hǎo)§r§f"
        )
        self.assertEqual(
            convert_to_pinyin("§7体验。关闭"),
            "§7体验 §7(Tǐyàn)§r§7。关闭 §7(Guānbì)§r§7"
        )
        # Bedrock line with a colored placeholder
        bedrock = process_bedrock_lang("a.b=与最多 §d%d§r 名好友\n", {})
        self.assertIn("与最多 §7(Yǔ Zuì Duō)§r §d%d§r 名好友 §7(Míng Hǎoyǒu)§r", bedrock)

    def test_recall_preserves_camel_case(self):
        """Recall mode must not split Latin words such as PvP or macOS."""
        self.assertEqual(convert_to_pinyin("启用PvP", recall=True), "Qǐyòng §7(启用)§r PvP")
        self.assertEqual(convert_to_pinyin("仅适用于macOS。", recall=True), "Jǐn Shìyòng Yú §7(仅适用于)§r macOS。")
        self.assertEqual(convert_to_pinyin("%sHz", recall=True), "%sHz")

    def test_placeholder_spacing(self):
        """A placeholder following an annotation is separated by a space; '%' alone is not a word."""
        self.assertEqual(convert_to_pinyin("下落的%s"), "下落的 §7(Xiàluò De)§r %s")
        self.assertEqual(convert_to_pinyin("%1$s的%2$s"), "%1$s 的 §7(De)§r %2$s")
        self.assertEqual(convert_to_pinyin("50%的"), "50%的 §7(De)§r")

    # --- Configuration -----------------------------------------------------------------------

    def test_config_inline_comments(self):
        """The README's commented .config example parses to the intended values."""
        tmp = write_temp_config(
            "pinyin_color  = §7           # Formatting code (§7, §6), color name, or 'none'\n"
            "pinyin_style  = marks        # marks, numbers, plain, bopomofo, jyutping\n"
            "pinyin_case   = title        # title, lower, upper\n"
            "bracket_style = parentheses  ; parentheses, brackets\n"
            "recall        = false        # true or false\n"
            "offline       = false        # true or false\n"
        )
        try:
            parsed = parse_args(["--config", tmp])
            self.assertEqual(parsed.pinyin_color, "§7")
            self.assertEqual(parsed.pinyin_style, "marks")
            self.assertEqual(parsed.pinyin_case, "title")
            self.assertEqual(parsed.bracket_style, "parentheses")
            self.assertFalse(parsed.recall)
            self.assertFalse(parsed.offline)
        finally:
            os.remove(tmp)

    def test_config_string_values_not_coerced_to_bool(self):
        """'off' is a valid bracket style and color value, not a boolean."""
        tmp = write_temp_config("bracket_style = off\npinyin_color = off\n")
        try:
            parsed = parse_args(["--config", tmp])
            self.assertEqual(parsed.bracket_style, "none")
            self.assertIsNone(parsed.pinyin_color)
        finally:
            os.remove(tmp)

    def test_cli_can_disable_config_booleans(self):
        tmp = write_temp_config("recall = true\noffline = yes\ntone_colors = on\n")
        try:
            parsed = parse_args(["--config", tmp])
            self.assertTrue(parsed.recall)
            self.assertTrue(parsed.offline)
            self.assertTrue(parsed.tone_colors)
            parsed = parse_args(["--config", tmp, "--no-recall", "--no-offline", "--no-tone-colors"])
            self.assertFalse(parsed.recall)
            self.assertFalse(parsed.offline)
            self.assertFalse(parsed.tone_colors)
        finally:
            os.remove(tmp)

    def test_config_invalid_values_fall_back(self):
        tmp = write_temp_config(
            "pinyin_style = Klingon\npinyin_case = UPPER\nannotate = sometimes\n"
            "pinyin_color = sparkly\ntone_palette = c,6\n"
        )
        try:
            parsed = parse_args(["--config", tmp])
            self.assertEqual(parsed.pinyin_style, "marks")
            self.assertEqual(parsed.pinyin_case, "upper")
            self.assertEqual(parsed.annotate, "all")
            self.assertEqual(parsed.pinyin_color, "§7")
            self.assertEqual(parsed.tone_palette, DEFAULT_TONE_PALETTE)
        finally:
            os.remove(tmp)
        with self.assertRaises(ValueError):
            normalize_color_code("sparkly")

    def test_style_aliases(self):
        tmp = write_temp_config("pinyin_style = zhuyin\nannotate = names\n")
        try:
            parsed = parse_args(["--config", tmp])
            self.assertEqual(parsed.pinyin_style, "bopomofo")
            self.assertEqual(parsed.annotate, "names")
        finally:
            os.remove(tmp)

    # --- Tone colors ------------------------------------------------------------------------

    def test_tone_colors(self):
        self.assertEqual(convert_to_pinyin("钻石剑", tone_colors=True), "钻石剑 §7(§9Zuàn§6shí §9Jiàn§7)§r")
        self.assertEqual(
            convert_to_pinyin("钻石剑", tone_colors=True, pinyin_color=None),
            "钻石剑 (§9Zuàn§6shí §9Jiàn§r)"
        )
        self.assertEqual(
            convert_to_pinyin("钻石剑", tone_colors=True, recall=True),
            "§9Zuàn§6shí §9Jiàn§r §7(钻石剑)§r"
        )
        # Neutral tone uses the fifth palette color; repeated tones do not repeat the code
        self.assertEqual(
            convert_to_pinyin("竹子", tone_colors=True, pinyin_style="numbers"),
            "竹子 §7(§6Zhu2§7zi§7)§r"
        )
        self.assertEqual(convert_to_pinyin("设置", tone_colors=True), "设置 §7(§9Shèzhì§7)§r")
        # Zhuyin is colored; Jyutping is out of scope and stays plain
        self.assertEqual(
            convert_to_pinyin("鑽石", tone_colors=True, pinyin_style="bopomofo"),
            "鑽石 §7(§9ㄗㄨㄢˋ §6ㄕˊ§7)§r"
        )
        self.assertEqual(convert_to_pinyin("鑽石", tone_colors=True, pinyin_style="jyutping"), "鑽石 §7(zyun3 sek6)§r")
        # Custom palette by name, no brackets
        self.assertEqual(
            convert_to_pinyin("钻石剑", tone_colors=True, tone_palette="aqua,yellow,green,red,gray", bracket_style="none"),
            "钻石剑 §cZuàn§eshí §cJiàn§r"
        )

    def test_tone_palette_validation(self):
        self.assertEqual(normalize_tone_palette(None), DEFAULT_TONE_PALETTE)
        self.assertEqual(normalize_tone_palette("c,6,a,9,7"), DEFAULT_TONE_PALETTE)
        with self.assertRaises(ValueError):
            normalize_tone_palette("c,6,a")
        with self.assertRaises(ValueError):
            normalize_tone_palette("c,6,a,9,none")

    # --- Annotation scope -------------------------------------------------------------------

    def test_should_annotate_scope(self):
        self.assertTrue(should_annotate("gui.done", "完成", "all"))
        self.assertTrue(should_annotate("item.minecraft.diamond_sword", "钻石剑", "names"))
        self.assertTrue(should_annotate("block.minecraft.player_head.named", "%s的头颅", "names"))
        self.assertFalse(should_annotate("gui.done", "完成", "names"))
        self.assertFalse(should_annotate("item.minecraft.smithing_template.upgrade.desc", "放入下界合金锭。", "names"))
        self.assertFalse(should_annotate("block.minecraft.x", "一二三四五六七八九十一二三", "names"))
        self.assertTrue(should_annotate("tile.stone.name", "石头", "names", "bedrock"))
        self.assertFalse(should_annotate("tile.stone.name", "石头", "names", "java"))

    def test_annotate_names_in_lang_data(self):
        raw = {
            "item.minecraft.diamond_sword": "钻石剑",
            "options.title": "选项",
            "commands.give.success": "给予",
        }
        en = {"commands.give.success": "Gave"}
        out = convert_lang_data(raw, en, annotate="names", pinyin_color=None)
        self.assertEqual(out["item.minecraft.diamond_sword"], "钻石剑 (Zuànshí Jiàn)")
        self.assertEqual(out["options.title"], "选项")
        self.assertEqual(out["commands.give.success"], "Gave")
        bedrock = process_bedrock_lang("item.diamond_sword.name=钻石剑\noptions.title=选项\n", {}, annotate="names")
        self.assertIn("item.diamond_sword.name=钻石剑 §7(Zuànshí Jiàn)§r", bedrock)
        self.assertIn("options.title=选项\n", bedrock)

    # --- Caching and command keys -------------------------------------------------------------

    def test_fetch_refresh_and_fallback(self):
        """Refreshed files are re-downloaded online, fall back to cache on network errors, and never refresh offline."""
        import requests

        class FakeResponse:
            def __init__(self, data):
                self.data = data

            def raise_for_status(self):
                pass

            def json(self):
                return self.data

        class FakeSession:
            def __init__(self, data=None, fail=False):
                self.data, self.fail, self.calls = data, fail, 0

            def get(self, url, timeout=None):
                self.calls += 1
                if self.fail:
                    raise requests.ConnectionError("offline")
                return FakeResponse(self.data)

        with tempfile.TemporaryDirectory() as cache_dir:
            cache = os.path.join(cache_dir, "manifest.json")
            with open(cache, "w", encoding="utf-8") as f:
                json.dump({"v": 1}, f)

            # Without refresh, the cache wins
            session = FakeSession({"v": 2})
            self.assertEqual(fetch_json("u", cache, session), {"v": 1})
            self.assertEqual(session.calls, 0)
            # With refresh, the network wins and the cache is updated
            self.assertEqual(fetch_json("u", cache, FakeSession({"v": 2}), refresh=True), {"v": 2})
            self.assertEqual(fetch_json("u", cache, FakeSession(fail=True), refresh=True), {"v": 2})
            # Offline never touches the network
            session = FakeSession({"v": 3})
            self.assertEqual(fetch_json("u", cache, session, offline=True, refresh=True), {"v": 2})
            self.assertEqual(session.calls, 0)

    def test_command_keys_without_english_are_omitted(self):
        """Command keys missing from the target version's en_us are dropped, never left in Chinese."""
        raw = {"commands.give.success": "给予", "commands.future.only": "未来的命令", "gui.done": "完成"}
        out = convert_lang_data(raw, {"commands.give.success": "Gave"}, pinyin_color=None)
        self.assertEqual(out["commands.give.success"], "Gave")
        self.assertNotIn("commands.future.only", out)
        self.assertEqual(out["gui.done"], "完成 (Wánchéng)")
        bedrock = process_bedrock_lang("commands.future.only=未来的命令\ngui.done=完成\n", {})
        self.assertNotIn("commands.future.only", bedrock)
        self.assertIn("gui.done=完成", bedrock)

    # --- Packaging ---------------------------------------------------------------------------

    def test_pack_mcmeta_formats(self):
        """pack.mcmeta is valid before and after the 1.21.9 metadata change."""
        meta = build_pack_mcmeta(97, "desc", [("zh_py", "中文 (拼音)", "Chinese with Pinyin")])
        pack = meta["pack"]
        self.assertEqual(pack["pack_format"], 97)
        self.assertEqual(pack["min_format"], 32)
        self.assertEqual(pack["max_format"], 97)
        self.assertEqual(pack["supported_formats"], {"min_inclusive": 32, "max_inclusive": 97})
        self.assertIn("zh_py", meta["language"])
        old = build_pack_mcmeta(22, "desc", [])["pack"]
        self.assertEqual((old["min_format"], old["max_format"]), (22, 22))

    def test_java_build_icon_languages_and_clean_rebuild(self):
        raw_langs = {
            "zh_cn.json": {"item.minecraft.diamond_sword": "钻石剑"},
            "zh_tw.json": {"item.minecraft.diamond_sword": "鑽石劍"},
            "zh_hk.json": {"item.minecraft.diamond_sword": "鑽石劍"},
        }
        with tempfile.TemporaryDirectory() as dist:
            pack_dir = os.path.join(dist, "Pinyin_Resource_Pack")
            os.makedirs(pack_dir)
            stale = os.path.join(pack_dir, "stale.txt")
            open(stale, "w").close()

            build_pack_variant(dist, "Pinyin_Resource_Pack", 97, list(raw_langs), raw_langs, {})
            self.assertFalse(os.path.exists(stale), "stale files must not survive a rebuild")

            with zipfile.ZipFile(os.path.join(dist, "Pinyin_Resource_Pack.zip")) as zf:
                names = zf.namelist()
                meta = json.loads(zf.read("pack.mcmeta"))
                zh_pyt = json.loads(zf.read("assets/minecraft/lang/zh_pyt.json"))
            self.assertIn("pack.png", names)
            self.assertNotIn("stale.txt", names)
            self.assertEqual(list(meta["language"]), ["zh_py", "zh_pyt", "zh_zy", "zh_yue"])
            self.assertEqual(zh_pyt["item.minecraft.diamond_sword"], "鑽石劍 §7(Zuànshí Jiàn)§r")
            self.assertEqual(zh_pyt["language.name"], "中文 (繁體拼音)")

    def test_bedrock_variants_are_distinct(self):
        texts = {
            "en_US": "item.diamond_sword.name=Diamond Sword\n",
            "zh_CN": "item.diamond_sword.name=钻石剑\n",
            "zh_TW": "item.diamond_sword.name=鑽石劍\n",
        }
        with tempfile.TemporaryDirectory() as dist:
            headers = []
            for suffix, style, recall, label in VARIANTS:
                name = "Pinyin_Bedrock_Pack" + (f"_{suffix}" if suffix else "")
                build_bedrock_pack(dist, texts, pack_name=name, pinyin_style=style, recall=recall,
                                   label=label, mcpack_filename=name + ".mcpack")
                with zipfile.ZipFile(os.path.join(dist, name + ".mcpack")) as zf:
                    self.assertIn("pack_icon.png", zf.namelist())
                    headers.append(json.loads(zf.read("manifest.json"))["header"])
            self.assertEqual(len({h["uuid"] for h in headers}), 3)
            self.assertEqual(len({h["name"] for h in headers}), 3)
            self.assertEqual(headers[0]["name"], "Minecraft Chinese with Pinyin")
            self.assertEqual(headers[0]["uuid"], "2ff38f9d-48a2-5bd5-b819-07baeb1fe6b7",
                             "standard variant UUID must stay stable so installs upgrade in place")


class TestBuiltAssets(unittest.TestCase):
    """Validates the generated assets if dist/Pinyin_Resource_Pack exists."""

    @classmethod
    def setUpClass(cls):
        cls.dist_dir = os.path.join(os.path.dirname(__file__), "..", "dist", "Pinyin_Resource_Pack")
        cls.dist_dir = os.path.abspath(cls.dist_dir)
        cls.assets_exist = os.path.isdir(cls.dist_dir)

    def test_pack_mcmeta(self):
        if not self.assets_exist:
            self.skipTest("dist assets not built yet")
        mcmeta_path = os.path.join(self.dist_dir, "pack.mcmeta")
        self.assertTrue(os.path.exists(mcmeta_path))
        with open(mcmeta_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertIn("pack", data)
        self.assertIn("pack_format", data["pack"])
        self.assertIn("supported_formats", data["pack"])
        self.assertIn("language", data)
        self.assertIn("zh_py", data["language"])
        self.assertEqual(data["language"]["zh_py"]["name"], "中文 (拼音)")
        self.assertIn("zh_zy", data["language"])
        self.assertEqual(data["language"]["zh_zy"]["name"], "中文 (注音)")
        self.assertIn("zh_yue", data["language"])
        self.assertEqual(data["language"]["zh_yue"]["name"], "廣東話 (粵拼)")
        self.assertIn("zh_pyt", data["language"])
        self.assertEqual(data["language"]["zh_pyt"]["name"], "中文 (繁體拼音)")
        # 1.21.9+ metadata fields, consistent with the legacy range
        self.assertEqual(data["pack"]["min_format"], data["pack"]["supported_formats"]["min_inclusive"])
        self.assertEqual(data["pack"]["max_format"], data["pack"]["supported_formats"]["max_inclusive"])
        self.assertTrue(os.path.exists(os.path.join(self.dist_dir, "pack.png")))

    def test_command_keys_are_english_in_zh_cn(self):
        if not self.assets_exist:
            self.skipTest("dist assets not built yet")
        zh_cn_path = os.path.join(self.dist_dir, "assets", "minecraft", "lang", "zh_cn.json")
        self.assertTrue(os.path.exists(zh_cn_path))
        with open(zh_cn_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        chinese_char_re = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')
        leaked_keys = []
        for key, value in data.items():
            if is_command_key(key):
                if chinese_char_re.search(value):
                    leaked_keys.append((key, value))

        self.assertEqual(
            len(leaked_keys), 0,
            f"Found {len(leaked_keys)} command keys still containing Chinese: {leaked_keys[:5]}"
        )

    def test_custom_and_fallback_languages(self):
        if not self.assets_exist:
            self.skipTest("dist assets not built yet")
        lang_dir = os.path.join(self.dist_dir, "assets", "minecraft", "lang")

        # zh_py.json
        zh_py_path = os.path.join(lang_dir, "zh_py.json")
        self.assertTrue(os.path.exists(zh_py_path))
        with open(zh_py_path, "r", encoding="utf-8") as f:
            zh_py = json.load(f)
        self.assertEqual(zh_py.get("language.code"), "zh_py")
        self.assertEqual(zh_py.get("language.name"), "中文 (拼音)")

        # zh_zy.json (Bopomofo)
        zh_zy_path = os.path.join(lang_dir, "zh_zy.json")
        self.assertTrue(os.path.exists(zh_zy_path))
        with open(zh_zy_path, "r", encoding="utf-8") as f:
            zh_zy = json.load(f)
        self.assertEqual(zh_zy.get("language.code"), "zh_zy")
        self.assertEqual(zh_zy.get("language.name"), "中文 (注音)")
        sword_zy = zh_zy.get("item.minecraft.diamond_sword")
        if sword_zy:
            self.assertIn("ㄗㄨㄢ", sword_zy)

        # zh_yue.json (Cantonese Jyutping)
        zh_yue_path = os.path.join(lang_dir, "zh_yue.json")
        self.assertTrue(os.path.exists(zh_yue_path))
        with open(zh_yue_path, "r", encoding="utf-8") as f:
            zh_yue = json.load(f)
        self.assertEqual(zh_yue.get("language.code"), "zh_yue")
        self.assertEqual(zh_yue.get("language.name"), "廣東話 (粵拼)")
        sword_yue = zh_yue.get("item.minecraft.diamond_sword")
        if sword_yue:
            self.assertIn("zyun3", sword_yue)

        # en_us.json fallback
        en_us_path = os.path.join(lang_dir, "en_us.json")
        self.assertTrue(os.path.exists(en_us_path))
        with open(en_us_path, "r", encoding="utf-8") as f:
            en_us = json.load(f)
        self.assertEqual(en_us.get("language.name"), "English")
        self.assertIn("Chinese Pinyin Fallback", en_us.get("language.region", ""))

    def test_format_specifiers_integrity(self):
        if not self.assets_exist:
            self.skipTest("dist assets not built yet")
        zh_cn_path = os.path.join(self.dist_dir, "assets", "minecraft", "lang", "zh_cn.json")
        with open(zh_cn_path, "r", encoding="utf-8") as f:
            zh_cn = json.load(f)

        # Check for malformed format specifiers like % s or broken %
        for key, value in zh_cn.items():
            # If percentage exists, it shouldn't have broken spaces in % s, % d
            self.assertFalse(
                re.search(r'%\s+[sdf]', value),
                f"Malformed format specifier in {key}: {value}"
            )

    def test_pinyin_styling_in_built_assets(self):
        if not self.assets_exist:
            self.skipTest("dist assets not built yet")
        zh_cn_path = os.path.join(self.dist_dir, "assets", "minecraft", "lang", "zh_cn.json")
        with open(zh_cn_path, "r", encoding="utf-8") as f:
            zh_cn = json.load(f)

        diamond_sword = zh_cn.get("item.minecraft.diamond_sword")
        self.assertIsNotNone(diamond_sword)
        self.assertIn("§7(", diamond_sword)
        self.assertTrue(diamond_sword.endswith("§r"))

    def test_bedrock_built_assets(self):
        bedrock_dir = os.path.join(os.path.dirname(__file__), "..", "dist", "Pinyin_Bedrock_Pack")
        if not os.path.isdir(bedrock_dir):
            self.skipTest("dist/Pinyin_Bedrock_Pack not built yet")

        manifest_path = os.path.join(bedrock_dir, "manifest.json")
        self.assertTrue(os.path.exists(manifest_path))
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        self.assertEqual(manifest.get("format_version"), 2)
        self.assertIn("header", manifest)
        expected_version = [int(p) for p in __version__.split(".") if p.isdigit()]
        self.assertEqual(manifest["header"].get("version"), expected_version)
        self.assertEqual(manifest["header"].get("min_engine_version"), [1, 20, 0])
        self.assertIn("uuid", manifest["header"])
        self.assertIn("modules", manifest)

        # pack_icon.png
        self.assertTrue(os.path.exists(os.path.join(bedrock_dir, "pack_icon.png")))

        # texts/languages.json
        lang_json_path = os.path.join(bedrock_dir, "texts", "languages.json")
        self.assertTrue(os.path.exists(lang_json_path))
        with open(lang_json_path, "r", encoding="utf-8") as f:
            languages = json.load(f)
        self.assertIn("zh_CN", languages)
        self.assertIn("zh_TW", languages)
        self.assertIn("en_US", languages)

        # texts/zh_CN.lang
        zh_cn_path = os.path.join(bedrock_dir, "texts", "zh_CN.lang")
        self.assertTrue(os.path.exists(zh_cn_path))
        with open(zh_cn_path, "r", encoding="utf-8") as f:
            zh_cn_content = f.read()

        # Commands should be English
        self.assertIn("commands.ability.description=Sets a player's ability.", zh_cn_content)
        # Normal items have pinyin
        self.assertIn("item.diamond_sword.name=钻石剑 §7(Zuànshí Jiàn)§r", zh_cn_content)


if __name__ == "__main__":
    unittest.main()
