# -*- coding: utf-8 -*-
"""Tests for the touch build's non-GUI core.

    python -m unittest -v test_mobile

Everything here runs head-lessly: mobile_core never imports Kivy, so CI and a
desktop checkout can both exercise the rules that the phone depends on.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import unittest

import calculator as engine
import mobile_core as core
import mobile_theme as theme
from mobile_core import (
    ACTION_ANGLE,
    ACTION_ANS,
    ACTION_BACK,
    ACTION_CLEAR,
    ACTION_MEM_ADD,
    ACTION_MEM_CLEAR,
    ACTION_MEM_READ,
    ACTION_PAGE,
    ACTION_SIGN,
    Session,
    Settings,
)


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nebula-mobile-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # Session() mutates the engine's module-level language; leaking that
        # into another test module makes Chinese assertions fail in English.
        self.addCleanup(engine.set_lang, "zh")


class SessionArithmetic(TempDirCase):
    def setUp(self):
        super().setUp()
        self.s = Session(self.tmp, "zh")

    def submit(self, text):
        self.s.set_buffer(text)
        return self.s.submit()

    def test_plain_arithmetic(self):
        self.assertEqual(self.submit("2+3*4").text, "14")

    def test_precedence_and_parentheses(self):
        self.assertEqual(self.submit("2*(3+4)").text, "14")

    def test_angle_mode_affects_trigonometry(self):
        self.assertEqual(self.submit("sin(30)").text, "0.5")
        self.s.state.angle = "RAD"
        self.assertAlmostEqual(float(self.submit("sin(1)").text.replace(",", "")), 0.8414709848, 6)

    def test_root_and_factorial(self):
        self.assertEqual(self.submit("sqrt(16)").text, "4")
        self.assertEqual(self.submit("5!").text, "120")

    def test_square_root_symbol_is_normalised(self):
        self.assertEqual(self.submit("√9").text, "3")

    def test_thousands_separator(self):
        self.assertEqual(self.submit("2^10").text, "1,024")

    def test_error_is_reported_without_raising(self):
        outcome = self.submit("0/0")
        self.assertEqual(outcome.kind, "error")
        self.assertTrue(outcome.text)

    def test_syntax_error(self):
        self.assertEqual(self.submit("sqrt(").kind, "error")

    def test_empty_submission(self):
        self.assertEqual(self.submit("   ").kind, "empty")

    def test_ans_reuses_last_value(self):
        self.submit("6*7")
        self.assertEqual(self.s.state.ans, 42)
        self.s.insert(ACTION_ANS)
        self.assertEqual(self.s.buffer, "42")

    def test_history_records_expression_and_result(self):
        self.submit("1+1")
        styles = [line.style for line in self.s.lines[-2:]]
        self.assertEqual(styles, ["expr", "result"])
        self.assertEqual(self.s.lines[-1].text, "2")


class SessionEditing(TempDirCase):
    def setUp(self):
        super().setUp()
        self.s = Session(self.tmp, "zh")

    def test_insert_and_backspace_single_char(self):
        self.s.insert("1")
        self.s.insert("2")
        self.assertEqual(self.s.backspace(), "1")

    def test_backspace_eats_whole_function_name(self):
        self.s.insert("sin(")
        self.assertEqual(self.s.backspace(), "")

    def test_backspace_keeps_lone_token(self):
        self.s.insert("pi")
        self.assertEqual(self.s.backspace(), "")

    def test_clear_entry(self):
        self.s.insert("123")
        self.assertEqual(self.s.insert(ACTION_CLEAR), "")

    def test_sign_toggles(self):
        self.s.insert("5")
        self.s.insert(ACTION_SIGN)
        self.assertEqual(self.s.buffer, "-5")
        self.s.insert(ACTION_SIGN)
        self.assertEqual(self.s.buffer, "5")

    def test_angle_toggle(self):
        self.assertEqual(self.s.state.angle, "DEG")
        self.s.insert(ACTION_ANGLE)
        self.assertEqual(self.s.state.angle, "RAD")
        self.s.insert(ACTION_ANGLE)
        self.assertEqual(self.s.state.angle, "DEG")

    def test_memory_roundtrip(self):
        self.s.set_buffer("2+3")
        self.s.insert(ACTION_MEM_ADD)
        self.assertEqual(self.s.state.memory, 5.0)
        self.s.set_buffer("")
        self.s.insert(ACTION_MEM_READ)
        self.assertEqual(self.s.buffer, "5")
        self.s.insert(ACTION_MEM_CLEAR)
        self.assertIsNone(self.s.state.memory)

    def test_preview_matches_submit(self):
        self.s.set_buffer("9*9")
        self.assertEqual(self.s.preview(), "81")

    def test_preview_is_quiet_while_typing(self):
        self.s.set_buffer("9*")
        self.assertEqual(self.s.preview(), "")


class SessionKeypad(TempDirCase):
    def setUp(self):
        super().setUp()
        self.s = Session(self.tmp, "zh")

    def test_two_pages_of_five_rows(self):
        self.assertEqual(len(self.s.keypad.rows), 5)
        self.assertEqual(len(self.s.keypad.rows[0]), 5)
        self.s.keypad.toggle()
        self.assertEqual(self.s.keypad.page, 1)
        self.assertEqual(len(self.s.keypad.rows), 5)
        self.s.keypad.toggle()
        self.assertEqual(self.s.keypad.page, 0)

    def test_every_row_is_five_keys(self):
        for page in core.PAGES:
            for row in page:
                self.assertEqual(len(row), 5)

    def test_page_token_switches(self):
        before = self.s.keypad.page
        self.s.insert(ACTION_PAGE)
        self.assertNotEqual(self.s.keypad.page, before)

    def test_no_tofu_glyphs_in_labels(self):
        """Labels must stay inside the bundled font's coverage."""
        from tools.make_font import charset  # noqa: WPS433
        allowed = charset()
        for page in core.PAGES:
            for row in page:
                for label, _token in row:
                    for ch in label:
                        self.assertIn(ch, allowed, f"glyph {ch!r} in {label!r}")


class SessionEasterEgg(TempDirCase):
    def setUp(self):
        super().setUp()
        self.s = Session(self.tmp, "zh")

    def test_moss_trigger_opens_overlay(self):
        self.s.set_buffer("550w")
        self.assertEqual(self.s.submit().kind, "moss")

    def test_moss_trigger_is_case_insensitive(self):
        self.s.set_buffer("550W")
        self.assertEqual(self.s.submit().kind, "moss")

    def test_question_mark_routes_to_ai(self):
        self.s.set_buffer("? 为什么天空是蓝的")
        outcome = self.s.submit()
        self.assertEqual(outcome.kind, "ai")
        self.assertEqual(outcome.raw, "为什么天空是蓝的")

    def test_bare_question_mark_is_empty(self):
        self.s.set_buffer("?")
        self.assertEqual(self.s.submit().kind, "empty")

    def test_plan_has_identity(self):
        plan = self.s.moss_plan()
        self.assertIn(plan.node, engine.MOSS_NODES)
        self.assertIn(plan.cipher, engine.MOSS_CIPHERS)
        self.assertTrue(plan.session.startswith("0x"))
        if plan.denied:
            self.assertIn(plan.reason, engine.MOSS_DENIAL_REASONS)

    def test_plan_denial_rate_is_sane(self):
        s = Session(self.tmp, "zh")
        denied = sum(1 for _ in range(400) if s.moss_plan().denied)
        self.assertGreater(denied, 20)
        self.assertLess(denied, 160)

    def test_quote_never_repeats_twice_in_a_row(self):
        previous = None
        for _ in range(50):
            quote = self.s.moss_quote()
            self.assertTrue(quote)
            self.assertNotEqual(quote, previous)
            previous = quote

    def test_stages_are_translated(self):
        stages = self.s.moss_stages()
        self.assertEqual(len(stages), len(engine.MOSS_STAGES))
        for name, code in stages:
            self.assertTrue(name)
            self.assertTrue(code)


class SettingsFile(TempDirCase):
    def test_save_and_load(self):
        store = Settings(self.tmp)
        self.assertFalse(store.configured())
        self.assertTrue(store.save("sk-test-123456789", "https://example.com/v1", "m1"))
        cfg = store.load()
        self.assertEqual(cfg.api_key, "sk-test-123456789")
        self.assertEqual(cfg.base, "https://example.com/v1")
        self.assertEqual(cfg.model, "m1")
        self.assertTrue(store.configured())

    def test_defaults_when_file_missing(self):
        cfg = Settings(os.path.join(self.tmp, "nope")).load()
        self.assertEqual(cfg.base, engine.AI_DEFAULT_BASE)
        self.assertEqual(cfg.model, engine.AI_DEFAULT_MODEL)

    def test_clear(self):
        store = Settings(self.tmp)
        store.save("sk-x", "", "")
        store.clear()
        self.assertFalse(store.configured())

    def test_file_is_json_and_private_on_posix(self):
        store = Settings(self.tmp)
        store.save("sk-secret", "", "")
        with open(store.path, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["api_key"], "sk-secret")
        if os.name != "nt":
            self.assertEqual(os.stat(store.path).st_mode & 0o777, 0o600)

    def test_ai_messages_carry_system_and_question(self):
        s = Session(self.tmp, "zh")
        messages = s.ai_messages("你好", [{"role": "user", "content": "earlier"}])
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[-1]["content"], "你好")
        self.assertEqual(len(messages), 3)

    def test_english_system_prompt(self):
        s = Session(self.tmp, "en")
        s.set_language("en")
        messages = s.ai_messages("hi")
        self.assertIn("MOSS", messages[0]["content"])


class Limits(TempDirCase):
    def test_log_is_capped(self):
        s = Session(self.tmp, "zh")
        for i in range(core.MAX_LINES * 2):
            s.log("info", str(i))
        self.assertEqual(len(s.lines), core.MAX_LINES)
        self.assertEqual(s.lines[-1].text, str(core.MAX_LINES * 2 - 1))

    def test_version_matches_engine(self):
        self.assertEqual(core.VERSION, engine.VERSION)


class ThemeMarkup(unittest.TestCase):
    def test_escaping_neutralises_tags(self):
        self.assertEqual(theme.escape_markup("[b]x[/b]"), "&bl;b&br;x&bl;/b&br;")

    def test_ampersand_is_escaped_first(self):
        self.assertEqual(theme.escape_markup("a&bl;b"), "a&amp;bl;b")

    def test_line_markup_has_colour(self):
        markup = theme.line_markup("result", "42")
        self.assertIn("[color=", markup)
        self.assertIn("42", markup)

    def test_gradient_covers_every_char(self):
        markup = theme.gradient_markup("ABC")
        self.assertEqual(markup.count("[color="), 3)

    def test_every_style_resolves(self):
        for style in theme.LINE_STYLE:
            self.assertIn("[color=", theme.line_markup(style, "x"))

    def test_font_is_bundled(self):
        self.assertTrue(os.path.exists(theme.font_path()), "assets/fonts/NebulaSans.otf missing")
        self.assertGreater(os.path.getsize(theme.font_path()), 200_000)

    def test_bold_face_is_bundled(self):
        """The visual hierarchy depends on a real bold, not a faux one."""
        self.assertTrue(os.path.exists(theme.font_path_bold()),
                        "assets/fonts/NebulaSans-Bold.otf missing")
        self.assertGreater(os.path.getsize(theme.font_path_bold()), 200_000)


class ThemeTokens(unittest.TestCase):
    REQUIRED = {
        "label", "note", "dark", "bg", "bg2", "surface", "surface_hi", "stroke",
        "text", "muted", "dim", "accent", "accent2", "on_accent",
        "key", "key_text", "key_op", "key_op_text", "key_fn", "key_fn_text",
        "key_eq", "key_eq_text", "green", "amber", "red", "violet",
        "radius", "radius_card", "gap",
        "shadow", "glow", "grid", "scan", "glass",
    }

    def test_every_theme_is_complete(self):
        for name in theme.theme_names():
            tk = theme.theme(name)
            self.assertEqual(self.REQUIRED - set(tk), set(), f"{name} is missing tokens")

    def test_keycap_tiers_stay_distinct(self):
        """Number, operator and function keys must not collapse into one grey."""
        for name in theme.theme_names():
            tk = theme.theme(name)
            fills = [tuple(tk[k]) for k in ("key", "key_op", "key_fn")]
            self.assertEqual(len(set(fills)), 3, f"{name}: keycap tiers look alike")

    def test_theme_switching_round_trips(self):
        before = theme.current_name()
        try:
            for name in theme.theme_names():
                self.assertTrue(theme.set_theme(name))
                self.assertEqual(theme.current_name(), name)
            self.assertFalse(theme.set_theme("no-such-skin"))
            self.assertEqual(theme.current_name(), theme.theme_names()[-1])
        finally:
            theme.set_theme(before)


class TranslationCoverage(unittest.TestCase):
    """An English build must not leak Chinese UI text."""

    def _literals(self):
        import re
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
        with io.open(path, encoding="utf-8") as handle:
            source = handle.read()
        found = re.findall(r't\("((?:[^"\\]|\\.)*)"\)', source)
        return [s.encode().decode("unicode_escape") if "\\" in s else s for s in found]

    def test_every_mobile_string_has_english(self):
        missing = [s for s in self._literals()
                   if any("\u4e00" <= ch <= "\u9fff" for ch in s)
                   and s not in engine.EN_TEXT]
        self.assertEqual(missing, [], f"untranslated: {missing}")


if __name__ == "__main__":
    unittest.main()
