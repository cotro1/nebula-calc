#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for NEBULA CALC. Run with: python -m unittest -v"""

from __future__ import annotations

import json
import math
import os
import queue
import random
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_deb
import build_exe
import calculator as c


class NormalizeTests(unittest.TestCase):
    def test_single_caret(self):
        self.assertEqual(c.normalize("2^10"), "2**10")
        self.assertEqual(c.normalize("2**10"), "2**10")

    def test_function_names_ending_in_digits(self):
        self.assertEqual(c.normalize("log2(8)"), "log2(8)")
        self.assertEqual(c.normalize("log10(100)"), "log10(100)")
        self.assertEqual(c.normalize("atan2(1,1)"), "atan2(1,1)")

    def test_implicit_multiplication(self):
        self.assertEqual(c.normalize("2pi"), "2*pi")
        self.assertEqual(c.normalize("2sqrt(9)"), "2*sqrt(9)")
        self.assertEqual(c.normalize("(1+2)(3+4)"), "(1+2)*(3+4)")
        self.assertEqual(c.normalize("2pi2"), "2*pi*2")
        self.assertEqual(c.normalize("sin(30)cos(60)"), "sin(30)*cos(60)")

    def test_scientific_notation_is_not_split(self):
        self.assertEqual(c.normalize("2e3"), "2e3")
        self.assertEqual(c.normalize("2.5E-4"), "2.5e-4")
        self.assertEqual(c.normalize("2e3pi"), "2e3*pi")

    def test_friendly_unicode_and_factorial(self):
        self.assertEqual(c.normalize("2×3"), "2*3")
        self.assertEqual(c.normalize("√(16)"), "sqrt(16)")
        self.assertEqual(c.normalize("5!"), "fact(5)")
        self.assertEqual(c.normalize("3!2"), "fact(3)*2")

    def test_multiple_roots_do_not_swallow_the_expression(self):
        state = c.State()
        self.assertAlmostEqual(
            c.calc("√(16)+∛(27)+φ", state),
            4 + 3 + (1 + math.sqrt(5)) / 2,
        )

    def test_missing_closing_parens_are_balanced(self):
        self.assertEqual(c.normalize("(1+2"), "(1+2)")


class CalculateTests(unittest.TestCase):
    def check(self, expression, expected, angle="DEG"):
        state = c.State(angle=angle)
        actual = c.calc(expression, state)
        if isinstance(expected, float):
            self.assertAlmostEqual(actual, expected, places=9, msg=expression)
        else:
            self.assertEqual(actual, expected, msg=expression)

    def test_arithmetic_and_precedence(self):
        for expression, expected in [
            ("2*(3+4)", 14),
            ("2^3^2", 512),
            ("-2^2", -4),
            ("7%3", 1),
            ("7//3", 2),
            ("0.1+0.2", 0.3),
        ]:
            self.check(expression, expected)

    def test_functions_ending_in_digits(self):
        self.check("log2(8)", 3)
        self.check("log10(1000)", 3)
        self.check("atan2(1,1)", 45)

    def test_angle_modes(self):
        self.check("sin(30)", 0.5, "DEG")
        self.check("sin(pi/2)", 1.0, "RAD")
        self.check("asin(0.5)", 30.0, "DEG")
        self.check("atan2(1,1)", math.pi / 4, "RAD")

    def test_new_functions(self):
        self.check("ncr(5,2)", 10)
        self.check("npr(5,2)", 20)
        self.check("comb(6,3)", 20)
        self.check("perm(4,2)", 12)
        self.check("root(27,3)", 3.0)
        self.check("root(-8,3)", -2.0)
        self.check("clamp(5,0,3)", 3)
        self.check("lerp(0,10,0.25)", 2.5)
        self.check("mod(-7,3)", 2)
        self.check("sec(60)", 2.0)
        self.check("csc(30)", 2.0)
        self.check("cot(45)", 1.0)
        self.check("gamma(5)", 24.0)
        self.check("erf(0)", 0.0)
        self.check("log1p(0)", 0.0)
        self.check("expm1(0)", 0.0)
        self.check("asinh(0)", 0.0)
        self.check("degrees(pi)", 180.0)
        self.check("radians(180)", math.pi)
        self.check("phi", (1 + math.sqrt(5)) / 2)

    def test_friendly_input(self):
        self.check("2pi2", 4 * math.pi)
        self.check("(1+2)(3+4)", 21)
        self.check("sin(30)cos(60)", 0.25)
        self.check("5!", 120)
        self.check("3!2", 12)
        self.check("2e3", 2000)

    def test_errors_are_friendly(self):
        cases = {
            "1/0": "除以零",
            "sqrt(-1)": "数学域错误",
            "1+2)": "语法错误，检查括号与运算符",
            "2**10001": "指数过大",
            "ncr(5.5,2)": "需要整数",
            "min()": "min 的参数不正确",
        }
        for expression, message in cases.items():
            with self.assertRaises(c.CalcError, msg=expression) as caught:
                c.calc(expression, c.State())
            self.assertEqual(str(caught.exception), message)

    def test_type_errors_do_not_escape(self):
        with self.assertRaises(c.CalcError):
            c.calc("log2+1", c.State())

    def test_ans_and_memory(self):
        state = c.State(ans=41, memory=2)
        self.assertEqual(c.calc("ans+1", state), 42)
        self.assertEqual(c.calc("m*3", state), 6)

    def test_graph_variable(self):
        state = c.State()
        self.assertEqual(c.calc("x^2", state, x=3), 9)
        self.assertEqual(c.calc("2x+1", state, x=4), 9)
        self.assertAlmostEqual(c.calc("sin(x)", state, x=30), 0.5)
        self.assertAlmostEqual(c.calc("sin(x)", c.State(angle="RAD"), x=math.pi / 2), 1.0)
        with self.assertRaises(c.CalcError):
            c.calc("x", state)

    def test_auto_plot_ranges(self):
        state = c.State(plot_expr="sin(x)")
        self.assertEqual(c.plot_range(state), (-360.0, 360.0))
        state.angle = "RAD"
        self.assertEqual(c.plot_range(state), (-2 * math.pi, 2 * math.pi))
        state.plot_expr = "x^2"
        self.assertEqual(c.plot_range(state), (-10.0, 10.0))
        state.plot_custom_range = True
        state.plot_xmin, state.plot_xmax = -2.0, 5.0
        self.assertEqual(c.plot_range(state), (-2.0, 5.0))


class FormatTests(unittest.TestCase):
    def test_number_formatting(self):
        self.assertEqual(c.fmt_number(0), "0")
        self.assertEqual(c.fmt_number(1024), "1,024")
        self.assertEqual(c.fmt_number(1 / 3), "0.333333333333")
        self.assertEqual(c.fmt_number(1.5), "1.5")
        self.assertEqual(c.fmt_plain(2.5), "2.5")
        self.assertEqual(c.fmt_plain(3.0), "3")

    def test_huge_integer_is_shortened(self):
        text = c.fmt_number(2 ** 10000)
        self.assertLessEqual(c.text_width(text), 34)
        self.assertTrue(text.endswith("…"))

    def test_pretty_output(self):
        self.assertEqual(c.pretty("2*(3+4)"), "2×(3+4)")
        self.assertEqual(c.pretty("sqrt(16)/2"), "√(16)÷2")

    def test_cut_text_respects_width(self):
        for width in range(0, 12):
            self.assertLessEqual(c.text_width(c.cut_text("中文abc测试", width)), width)


class InteractionTests(unittest.TestCase):
    def test_submit_and_history(self):
        state = c.State()
        state.buffer = "2+3"
        state.cursor = 3
        c.submit(state)
        self.assertEqual(state.history, [("2+3", "5")])
        self.assertEqual(state.ans, 5)
        self.assertEqual(state.buffer, "")
        self.assertEqual(state.cursor, 0)
        self.assertTrue(state.last_ok)

    def test_submit_error_keeps_input(self):
        state = c.State()
        state.buffer = "1/0"
        state.cursor = 3
        c.submit(state)
        self.assertEqual(state.buffer, "1/0")
        self.assertFalse(state.last_ok)
        self.assertEqual(state.history, [])
        self.assertEqual(state.error, "除以零")

    def test_history_navigation_and_draft(self):
        state = c.State(history=[("1+1", "2"), ("2+2", "4")])
        state.buffer = "9"
        state.cursor = 1
        c.recall_previous(state)
        self.assertEqual(state.buffer, "2+2")
        c.recall_previous(state)
        self.assertEqual(state.buffer, "1+1")
        c.recall_next(state)
        self.assertEqual(state.buffer, "2+2")
        c.recall_next(state)
        self.assertEqual(state.buffer, "9")
        self.assertIsNone(state.hist_idx)

    def test_autocomplete(self):
        state = c.State(buffer="sq", cursor=2)
        c.autocomplete(state)
        self.assertEqual(state.buffer, "sqrt(")
        self.assertEqual(state.cursor, 5)

        state = c.State(buffer="log", cursor=3)
        c.autocomplete(state)
        self.assertEqual(state.buffer, "log(")

        state = c.State(buffer="lo", cursor=2)
        c.autocomplete(state)
        self.assertEqual(state.buffer, "log(")

    def test_insert_is_capped(self):
        state = c.State(buffer="a" * 239, cursor=239)
        c.insert_text(state, "bc")
        self.assertEqual(len(state.buffer), 240)
        self.assertTrue(state.buffer.endswith("b"))

    def test_commands(self):
        state = c.State()
        state.buffer = ":rad"
        state.cursor = 4
        c.submit(state)
        self.assertEqual(state.angle, "RAD")

        state.buffer = "2+2"
        state.cursor = 3
        c.submit(state)
        state.buffer = ":m+"
        state.cursor = 3
        c.submit(state)
        self.assertEqual(state.memory, 4)

        state.buffer = ":mc"
        state.cursor = 3
        c.submit(state)
        self.assertIsNone(state.memory)

        state.buffer = ":clear"
        state.cursor = 6
        c.submit(state)
        self.assertEqual(state.history, [])
        self.assertEqual(state.ans, 0)

    def test_graph_mode_keys(self):
        state = c.State()
        state.buffer = "x^2"
        state.cursor = 3
        c.handle_key("f6", state)
        self.assertEqual(state.mode, "graph")
        self.assertEqual(state.buffer, "x^2")
        c.handle_key("enter", state)
        self.assertEqual(state.plot_expr, "x^2")
        self.assertEqual(state.buffer, "")
        before = c.plot_range(state)
        c.handle_key("pagedown", state)
        self.assertTrue(state.plot_custom_range)
        after = c.plot_range(state)
        self.assertLess(after[1] - after[0], before[1] - before[0])
        c.handle_key("f6", state)
        self.assertEqual(state.mode, "calc")
        self.assertEqual(state.plot_expr, "x^2")

    def test_graph_commands(self):
        state = c.State()
        state.buffer = ":plot sin(x)"
        state.cursor = len(state.buffer)
        c.submit(state)
        self.assertEqual(state.mode, "graph")
        self.assertEqual(state.plot_expr, "sin(x)")
        self.assertFalse(state.plot_custom_range)

        state.buffer = ":range -5 5"
        state.cursor = len(state.buffer)
        c.submit(state)
        self.assertEqual(state.mode, "graph")
        self.assertTrue(state.plot_custom_range)
        self.assertEqual((state.plot_xmin, state.plot_xmax), (-5.0, 5.0))

        state.buffer = ":range 5 -5"
        state.cursor = len(state.buffer)
        c.submit(state)
        self.assertEqual(state.error, "范围需要 最小值 < 最大值")

        state.buffer = ":calc"
        state.cursor = len(state.buffer)
        c.submit(state)
        self.assertEqual(state.mode, "calc")

        state.buffer = ":resetgraph"
        state.cursor = len(state.buffer)
        c.submit(state)
        self.assertEqual(state.mode, "graph")
        self.assertFalse(state.plot_custom_range)

    def test_graph_copy(self):
        from unittest import mock

        state = c.State(mode="graph", plot_expr="x^2")
        with mock.patch.object(c, "write_clipboard", return_value=True) as writer:
            c.handle_key("f5", state)
        writer.assert_called_once_with("f(x) = x^2")
        self.assertIn("已复制", state.notice)

    def test_current_value_does_not_hide_bad_input(self):
        state = c.State(buffer="2+", cursor=2, ans=9, last_ok=True)
        self.assertIsNone(c.current_value(state))
        state.buffer = ":m+"
        self.assertEqual(c.current_value(state), 9)

    def test_memory_keys(self):
        state = c.State(buffer="2+3", cursor=3)
        c.handle_key("f3", state)
        self.assertEqual(state.memory, 5)
        self.assertIn("已存入", state.notice)

        empty = c.State()
        c.handle_key("f3", empty)
        self.assertEqual(empty.error, "没有可存入记忆的数值")

        c.handle_key("f4", empty)
        self.assertEqual(empty.error, "记忆为空")

        state.buffer = ""
        state.cursor = 0
        c.handle_key("f4", state)
        self.assertEqual(state.buffer, "5")
        self.assertEqual(state.cursor, 1)

    def test_copy_and_paste_keys(self):
        from unittest import mock

        state = c.State(buffer="2+3", cursor=3)
        with mock.patch.object(c, "write_clipboard", return_value=True):
            c.handle_key("f5", state)
        self.assertIn("已复制", state.notice)

        state = c.State(buffer="1+", cursor=2)
        with mock.patch.object(c, "read_clipboard", return_value="2\n*3"):
            c.handle_key("ctrl+v", state)
        self.assertEqual(state.buffer, "1+2 *3")
        self.assertEqual(state.cursor, 6)

    def test_delete_word(self):
        state = c.State(buffer="12 + 345", cursor=8)
        c.delete_word(state)
        self.assertEqual(state.buffer, "12 + ")
        self.assertEqual(state.cursor, 5)


class SessionTests(unittest.TestCase):
    def test_round_trip(self):
        state = c.State(angle="RAD", memory=-3.5, ans=12)
        state.history = [("1+1", "2"), ("2+2", "4")]
        state.last_raw = "2+2"
        state.last_result = "4"
        state.last_ok = True
        state.mode = "graph"
        state.plot_expr = "sin(x)+1"
        state.plot_xmin = -3.0
        state.plot_xmax = 7.0
        state.plot_custom_range = True
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "session.json")
            self.assertTrue(c.save_session(state, path))
            loaded = c.State()
            self.assertTrue(c.load_session(loaded, path))
            self.assertEqual(loaded.angle, "RAD")
            self.assertEqual(loaded.memory, -3.5)
            self.assertEqual(loaded.ans, 12)
            self.assertEqual(loaded.history, [("1+1", "2"), ("2+2", "4")])
            self.assertEqual(loaded.last_raw, "2+2")
            self.assertEqual(loaded.last_result, "4")
            self.assertTrue(loaded.last_ok)
            self.assertEqual(loaded.mode, "graph")
            self.assertEqual(loaded.plot_expr, "sin(x)+1")
            self.assertEqual((loaded.plot_xmin, loaded.plot_xmax), (-3.0, 7.0))
            self.assertTrue(loaded.plot_custom_range)

    def test_missing_or_broken_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = os.path.join(folder, "missing.json")
            state = c.State()
            self.assertFalse(c.load_session(state, missing))

            broken = os.path.join(folder, "broken.json")
            with open(broken, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            self.assertFalse(c.load_session(state, broken))
            self.assertEqual(state.history, [])

    def test_dirty_history_is_filtered(self):
        state = c.State()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "session.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(
                    '{"angle":"RAD","memory":null,"ans":3,'
                    '"history":[[1,2],["ok","1"],["","x"],["a","b","c"]]}'
                )
            self.assertTrue(c.load_session(state, path))
            self.assertEqual(state.history, [("ok", "1")])

    def test_moss_mode_is_not_persisted(self):
        state = c.State()
        c.activate_moss(state)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "session.json")
            self.assertTrue(c.save_session(state, path))
            with open(path, encoding="utf-8") as handle:
                raw = handle.read()
            self.assertNotIn("moss", raw.lower())
            loaded = c.State()
            self.assertTrue(c.load_session(loaded, path))
            self.assertFalse(loaded.moss)
            self.assertEqual(loaded.moss_lines, [])

    def test_nasa_mode_is_not_persisted(self):
        state = c.State()
        plan = c.NasaLinkPlan("ISS", "WHITE SANDS", "0xDEADBEEF")
        c.activate_nasa(state, plan, random.Random(3))
        state.nasa_login = True
        state.nasa_pw = "secret"
        state.nasa_pw_error = "ACCESS DENIED"
        state.nasa_selected = 3
        state.nasa_cmd = "status"
        state.nasa_log.append("private terminal line")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "session.json")
            self.assertTrue(c.save_session(state, path))
            with open(path, encoding="utf-8") as handle:
                raw = handle.read()
            self.assertNotIn("nasa", raw.lower())
            loaded = c.State()
            self.assertTrue(c.load_session(loaded, path))
            self.assertFalse(loaded.nasa)
            self.assertFalse(loaded.nasa_login)
            self.assertEqual(loaded.nasa_pw, "")
            self.assertEqual(loaded.nasa_pw_error, "")
            self.assertEqual(loaded.nasa_message, "")
            self.assertEqual(loaded.nasa_session, "0x00000000")
            self.assertEqual(loaded.nasa_fleet, [])
            self.assertEqual(loaded.nasa_selected, -1)
            self.assertEqual(loaded.nasa_cmd, "")
            self.assertEqual(loaded.nasa_log, [])
            self.assertEqual(loaded.nasa_hits, [])
            self.assertEqual(loaded.nasa_orbit_rect, (0, 0, 0, 0))


class MossTests(unittest.TestCase):
    def test_trigger_is_exact_and_case_insensitive(self):
        for text in ("550w", "550W", " 550w ", "\t550W\n"):
            self.assertTrue(c.is_moss_trigger(text), text)
        for text in ("550", "w550", "550ww", "", "sin(550)"):
            self.assertFalse(c.is_moss_trigger(text), text)

    def test_quotes_are_clean(self):
        self.assertEqual(len(c.MOSS_QUOTES), 8)
        for quote in c.MOSS_QUOTES:
            self.assertNotIn("BaiduBaidu", quote)
            self.assertTrue(quote.strip())
        self.assertEqual(c.MOSS_QUOTES[0], "回来吧，加入我们一起战斗。")
        self.assertEqual(c.MOSS_QUOTES[-1], "总有一天，贝加尔湖的冰会化为水的")

    def test_random_quote_comes_from_the_clean_list(self):
        state = c.State()
        quote = c.add_moss_quote(state, random.Random(7))
        self.assertIn(quote, c.MOSS_QUOTES)
        self.assertNotIn("BaiduBaidu", state.moss_lines[-1])
        self.assertEqual(len(state.moss_lines), 1)

    def test_activate_moss_seeds_the_terminal_with_one_quote(self):
        state = c.State()
        c.activate_moss(state)
        self.assertTrue(state.moss)
        self.assertEqual(state.moss_lines[: len(c.MOSS_BOOT_LINES)], list(c.MOSS_BOOT_LINES))
        self.assertEqual(len(state.moss_lines), len(c.MOSS_BOOT_LINES) + 1)
        self.assertTrue(state.moss_lines[-1].startswith("MOSS > "))
        self.assertTrue(any(state.moss_lines[-1].endswith(quote) for quote in c.MOSS_QUOTES))

    def test_moss_frames_fit_and_hide_the_calculator_panels(self):
        palette = c.Palette(False)
        for cols in (40, 52, 66, 88, 110, 120):
            for rows in (16, 20, 24, 30, 40):
                state = c.State(moss=True)
                state.moss_lines = list(c.MOSS_BOOT_LINES) + ["MOSS > " + c.MOSS_QUOTES[0]]
                lines = c.build_frame(state, palette, cols, rows, 0.0)
                self.assertLessEqual(len(lines), rows, (cols, rows))
                for line in lines:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows))
                joined = "\n".join(lines)
                self.assertNotIn("HISTORY", joined)
                self.assertNotIn("EXPRESSION", joined)
                self.assertIn("TERMINAL", joined)
                self.assertIn(c.MOSS_QUOTES[0], joined)
                if cols >= 88 and rows >= 30:
                    self.assertTrue(any("@@@@@" in line for line in lines), (cols, rows))

    def test_connection_animation_progress_and_dots(self):
        palette = c.Palette(False)
        start = c.moss_connect_frame(0, 110, 34, palette)
        joined_start = "\n".join(start)
        self.assertIn("正在连接服务器 0%········", joined_start)
        self.assertIn("ACCESS GATE", joined_start)
        self.assertIn("解析深空中继", joined_start)
        for cols, rows in ((40, 16), (88, 30), (120, 40)):
            for progress in (0, 25, 50, 75, 100):
                frame = c.moss_connect_frame(progress, cols, rows, palette)
                self.assertLessEqual(len(frame), rows, (cols, rows, progress))
                for line in frame:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows, progress))
        done = "\n".join(c.moss_connect_frame(100, 110, 34, palette))
        self.assertIn("连接成功", done)
        denied_plan = c.MossLinkPlan(denied=True, reason=c.MOSS_DENIAL_REASONS[0])
        blocked = "\n".join(c.moss_connect_frame(100, 110, 34, palette, denied_plan))
        self.assertIn("访问授权被拒绝", blocked)
        self.assertNotIn("连接成功", blocked)

    def test_access_decision_is_probabilistic(self):
        self.assertGreater(c.MOSS_DENIAL_RATE, 0.0)
        self.assertLess(c.MOSS_DENIAL_RATE, 1.0)

        class FixedRng:
            def __init__(self, roll):
                self.roll = roll

            def random(self):
                return self.roll

            def choice(self, sequence):
                return sequence[0]

            def getrandbits(self, bits):
                return 0x1234ABCD

        granted = c.make_moss_plan(FixedRng(c.MOSS_DENIAL_RATE + 0.01))
        self.assertFalse(granted.denied)
        self.assertEqual(granted.reason, "")
        self.assertEqual(granted.session, "0x1234ABCD")

        denied = c.make_moss_plan(FixedRng(c.MOSS_DENIAL_RATE - 0.01))
        self.assertTrue(denied.denied)
        self.assertEqual(denied.reason, c.MOSS_DENIAL_REASONS[0])
        self.assertEqual(denied.node, c.MOSS_NODES[0])

    def test_denied_frame_fits_and_explains_the_refusal(self):
        palette = c.Palette(False)
        plan = c.MossLinkPlan(
            denied=True,
            node="LAGRANGE-3",
            cipher="LATTICE-9",
            session="0xDEADBEEF",
            reason=c.MOSS_DENIAL_REASONS[1],
        )
        for cols, rows in ((40, 16), (88, 30), (120, 40)):
            frame = c.moss_denied_frame(cols, rows, palette, plan)
            self.assertLessEqual(len(frame), rows, (cols, rows))
            for line in frame:
                self.assertLessEqual(c.text_width(line), cols, (cols, rows))
            joined = "\n".join(frame)
            self.assertIn("ACCESS", joined)
            self.assertIn("DENIED", joined)
            self.assertIn("拒绝", joined)
            if cols >= 88:
                self.assertIn(plan.reason, joined)
            else:
                self.assertIn(plan.reason[:12], joined)
            self.assertIn(plan.node, joined)
            self.assertIn("ENTER", joined)

    def test_connect_respects_denial_and_restores_the_backdrop(self):
        backdrop = (9, 14, 26)
        denied_plan = c.MossLinkPlan(
            denied=True,
            reason=c.MOSS_DENIAL_REASONS[2],
        )
        refusal_screens = []
        palette = c.Palette(False, backdrop=backdrop)
        state = c.State()
        with mock.patch.multiple(
            c,
            make_moss_plan=lambda rng=None: denied_plan,
            present=lambda *args, **kwargs: None,
            _moss_wait=lambda *args, **kwargs: None,
            moss_denied=lambda pal, reader, plan: refusal_screens.append(plan),
        ):
            with mock.patch.object(c.sys, "stdout", mock.Mock()):
                self.assertFalse(c.moss_connect(state, palette))
        self.assertEqual(refusal_screens, [denied_plan])
        self.assertEqual(palette.backdrop, backdrop)
        self.assertFalse(state.moss)

    def test_moss_start_denial_keeps_calculator_mode(self):
        state = c.State()
        palette = c.Palette(False, backdrop=(9, 14, 26))
        with mock.patch.object(c, "moss_connect", return_value=False):
            with mock.patch.object(c.sys, "stdout", mock.Mock()):
                self.assertFalse(c.moss_start(state, palette))
        self.assertFalse(state.moss)
        self.assertFalse(state.moss_lines)
        self.assertIn("拒绝访问", state.error)

    def test_run_app_routes_the_550w_trigger(self):
        activated = []

        class FakeReader:
            def __init__(self):
                self.keys = iter(("5", "5", "0", "w", "enter", None, None, None, "ctrl+c"))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def poll(self, timeout=None):
                return next(self.keys, "ctrl+c")

        class FakeOut:
            def isatty(self):
                return True

            def write(self, text):
                pass

            def flush(self):
                pass

        class FakeIn:
            def isatty(self):
                return True

        def fake_moss_start(state, palette, reader=None):
            activated.append(state)
            c.activate_moss(state)

        with mock.patch.multiple(
            c,
            RawInput=FakeReader,
            splash=lambda *args: None,
            draw=lambda *args, **kwargs: None,
            save_session=lambda *args, **kwargs: True,
            enable_vt=lambda: None,
            term_size=lambda: (88, 30),
            moss_start=fake_moss_start,
        ):
            with mock.patch.object(c.sys, "stdout", FakeOut()):
                with mock.patch.object(c.sys, "stdin", FakeIn()):
                    self.assertEqual(c.run_app(False, persist=True), 0)

        self.assertEqual(len(activated), 1)
        self.assertTrue(activated[0].moss)
        quote_lines = [line for line in activated[0].moss_lines if line.startswith("MOSS > ")]
        self.assertEqual(len(quote_lines), 1)


class MossAITests(unittest.TestCase):
    """The 550W AI channel: config resolution, wire format, and key handling."""

    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")
        self.tmp = tempfile.mkdtemp()
        self.config = os.path.join(self.tmp, "ai.json")
        patcher = mock.patch.dict(
            os.environ,
            {"NEBULA_AI_CONFIG": self.config},
            clear=False,
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in (c.AI_KEY_ENV, c.AI_BASE_ENV, c.AI_MODEL_ENV):
            os.environ.pop(name, None)

    def tearDown(self):
        for name in (c.AI_KEY_ENV, c.AI_BASE_ENV, c.AI_MODEL_ENV):
            os.environ.pop(name, None)

    def test_config_roundtrip_and_permissions(self):
        cfg = c.AIConfig(api_key="sk-roundtrip-0001", base="https://example.test/v1", model="m1")
        self.assertTrue(c.save_ai_config(cfg))
        loaded = c.load_ai_config()
        self.assertEqual(loaded.api_key, "sk-roundtrip-0001")
        self.assertEqual(loaded.base, "https://example.test/v1")
        self.assertEqual(loaded.model, "m1")
        self.assertEqual(loaded.source, "file")
        if os.name != "nt":
            self.assertEqual(os.stat(self.config).st_mode & 0o777, 0o600)

    def test_environment_overrides_the_file(self):
        c.save_ai_config(c.AIConfig(api_key="file-key", model="file-model"))
        os.environ[c.AI_KEY_ENV] = "env-key"
        os.environ[c.AI_MODEL_ENV] = "env-model"
        cfg = c.load_ai_config()
        self.assertEqual(cfg.api_key, "env-key")
        self.assertEqual(cfg.model, "env-model")
        self.assertEqual(cfg.source, "env")

    def test_missing_file_falls_back_to_defaults(self):
        cfg = c.load_ai_config()
        self.assertEqual(cfg.api_key, "")
        self.assertEqual(cfg.base, c.AI_DEFAULT_BASE)
        self.assertEqual(cfg.model, c.AI_DEFAULT_MODEL)
        self.assertEqual(cfg.source, "none")

    def test_endpoint_join(self):
        self.assertEqual(
            c.ai_endpoint("https://api.deepseek.com/v1"),
            "https://api.deepseek.com/v1/chat/completions",
        )
        self.assertEqual(
            c.ai_endpoint("https://x.test/v1/chat/completions"),
            "https://x.test/v1/chat/completions",
        )
        self.assertEqual(c.ai_endpoint("https://x.test/v1/"), "https://x.test/v1/chat/completions")

    def test_key_is_masked(self):
        self.assertEqual(c.mask_key(""), "")
        self.assertNotIn("abcdef", c.mask_key("sk-abcdef123456"))
        self.assertTrue(c.mask_key("sk-abcdef123456").startswith("sk-ab"))
        self.assertTrue(c.mask_key("sk-abcdef123456").endswith("3456"))
        self.assertEqual(set(c.mask_key("short")), {"s", "h", "*"})

    def test_request_shape(self):
        cfg = c.AIConfig(api_key="k", base="https://api.test/v1", model="m")
        url, headers, data = c.build_ai_request(cfg, [{"role": "user", "content": "hi"}])
        self.assertEqual(url, "https://api.test/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer k")
        payload = json.loads(data.decode("utf-8"))
        self.assertEqual(payload["model"], "m")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["messages"][0]["content"], "hi")

    def test_chat_parses_a_reply(self):
        cfg = c.AIConfig(api_key="k")

        def poster(url, headers, data, timeout):
            return 200, json.dumps({"choices": [{"message": {"content": "  OK  "}}]})

        ok, text = c.ai_chat([{"role": "user", "content": "hi"}], cfg, poster=poster)
        self.assertTrue(ok)
        self.assertEqual(text, "OK")

    def test_chat_reports_http_and_transport_failures(self):
        cfg = c.AIConfig(api_key="k")
        ok, text = c.ai_chat(
            [{"role": "user", "content": "hi"}],
            cfg,
            poster=lambda *a: (401, '{"error": {"message": "Invalid API key"}}'),
        )
        self.assertFalse(ok)
        self.assertIn("Invalid API key", text)

        ok, text = c.ai_chat(
            [{"role": "user", "content": "hi"}], cfg, poster=lambda *a: (0, "refused")
        )
        self.assertFalse(ok)
        self.assertIn("refused", text)

        ok, text = c.ai_chat(
            [{"role": "user", "content": "hi"}], cfg, poster=lambda *a: (200, "<html>")
        )
        self.assertFalse(ok)

    def test_chat_without_a_key_never_calls_out(self):
        def poster(*args):
            raise AssertionError("no network without a key")

        ok, text = c.ai_chat([{"role": "user", "content": "hi"}], c.AIConfig(), poster=poster)
        self.assertFalse(ok)
        self.assertIn("API key", text)

    def test_wrapping_keeps_rows_inside_the_box(self):
        long = "操作员，这是一段用于测试自动折行的较长回答。" * 4
        rows = c._moss_ai_rows(long, 60)
        self.assertGreater(len(rows), 1)
        self.assertTrue(rows[0].startswith("MOSS > "))
        for row in rows[1:]:
            self.assertTrue(row.startswith("       "))
        for row in rows:
            self.assertLessEqual(c.text_width(row), 60 - 6)

    def test_status_reports_inactive_then_active(self):
        st = c.State(moss=True)
        self.assertTrue(c.moss_ai_command("ai", st))
        joined = "\n".join(st.moss_lines)
        self.assertIn("INACTIVE", joined)
        self.assertIn(c.AI_DEFAULT_MODEL, joined)

        c.save_ai_config(c.AIConfig(api_key="sk-abcdef123456"))
        st.moss_lines = []
        c.moss_ai_command("ai status", st)
        joined = "\n".join(st.moss_lines)
        self.assertIn("ACTIVE", joined)
        self.assertNotIn("sk-abcdef123456", joined)

    def test_key_command_saves_and_masks(self):
        st = c.State(moss=True)
        self.assertTrue(c.moss_ai_command("ai key sk-abcdef123456", st))
        self.assertEqual(c.load_ai_config().api_key, "sk-abcdef123456")
        self.assertFalse(any("sk-abcdef123456" in line for line in st.moss_lines))

    def test_bare_key_command_enters_masked_mode(self):
        st = c.State(moss=True)
        st.moss_cmd = "ai key"
        c._handle_moss_key("enter", st)
        self.assertTrue(st.moss_key_mode)
        for ch in "sk-live-999":
            c._handle_moss_key(ch, st)
        self.assertEqual(st.moss_key_buf, "sk-live-999")
        c._handle_moss_key("enter", st)
        self.assertFalse(st.moss_key_mode)
        self.assertEqual(st.moss_key_buf, "")
        self.assertEqual(c.load_ai_config().api_key, "sk-live-999")

    def test_base_and_model_commands(self):
        st = c.State(moss=True)
        c.moss_ai_command("ai base https://api.moonshot.cn/v1", st)
        c.moss_ai_command("ai model kimi-k2", st)
        cfg = c.load_ai_config()
        self.assertEqual(cfg.base, "https://api.moonshot.cn/v1")
        self.assertEqual(cfg.model, "kimi-k2")

    def test_reset_clears_the_key(self):
        c.save_ai_config(c.AIConfig(api_key="sk-abcdef123456"))
        st = c.State(moss=True)
        c.moss_ai_command("ai reset", st)
        self.assertEqual(c.load_ai_config().api_key, "")

    def test_ordinary_mode_prompts_for_a_key_without_denying(self):
        st = c.State(moss=True)
        st.moss_cmd = "ls -la"
        c._handle_moss_key("enter", st)
        joined = "\n".join(st.moss_lines)
        self.assertNotIn("权限不足", joined)
        self.assertNotIn("[DENY]", joined)
        self.assertIn("ai key", joined)

    def test_ordinary_mode_routes_free_text_to_moss(self):
        c.save_ai_config(c.AIConfig(api_key="sk-abcdef123456"))
        seen = []

        def fake_ask(state, prompt):
            seen.append(prompt)
            return True

        with mock.patch.object(c, "moss_ai_ask", fake_ask):
            st = c.State(moss=True)
            st.moss_cmd = "太阳什么时候氦闪"
            c._handle_moss_key("enter", st)
        self.assertEqual(seen, ["太阳什么时候氦闪"])

    def test_super_admin_still_reaches_ai_commands(self):
        st = c.State(moss=True, moss_super=True)
        st.moss_cmd = "ai"
        with mock.patch.object(c, "run_shell") as shell:
            c._handle_moss_key("enter", st)
        shell.assert_not_called()
        self.assertIn("AI 通道", "\n".join(st.moss_lines))

    def test_pump_reveals_one_row_per_frame(self):
        st = c.State(moss=True)
        slot = queue.Queue()
        slot.put((True, "第一行\n第二行\n第三行"))
        st.moss_ai_pending = slot
        st.moss_ai_busy = True
        c.moss_ai_pump(st)
        self.assertFalse(st.moss_ai_busy)
        self.assertEqual(len(st.moss_ai_stream), 2)
        self.assertEqual(len(st.moss_lines), 1)
        for _ in range(2):
            c.moss_ai_pump(st)
        self.assertEqual(len(st.moss_lines), 3)
        self.assertEqual(st.moss_ai_hist[-1]["role"], "assistant")

    def test_pump_reports_errors_as_deny_lines(self):
        st = c.State(moss=True)
        slot = queue.Queue()
        slot.put((False, "Invalid API key"))
        st.moss_ai_pending = slot
        st.moss_ai_busy = True
        c.moss_ai_pump(st)
        c.moss_ai_pump(st)
        self.assertTrue(st.moss_lines[-1].startswith("[DENY] "))
        self.assertIn("Invalid API key", st.moss_lines[-1])

    def test_busy_state_renders_a_spinner_row(self):
        palette = c.Palette(False)
        st = c.State(moss=True, moss_ai_busy=True)
        st.moss_lines = ["OPERATOR > 在吗", "MOSS > 在线。"]
        for cols, rows in ((52, 20), (88, 30), (120, 40)):
            frame = c.build_frame(st, palette, cols, rows, 0.0)
            self.assertLessEqual(len(frame), rows, (cols, rows))
            joined = "\n".join(frame)
            self.assertIn("推演", joined)
            for line in frame:
                self.assertLessEqual(c.text_width(line), cols)

    def test_history_is_capped(self):
        st = c.State(moss=True)
        c.save_ai_config(c.AIConfig(api_key="sk-abcdef123456"))
        with mock.patch.object(c, "ai_chat", lambda messages, cfg=None: (True, "OK")):
            for index in range(c.AI_HISTORY_LIMIT):
                st.moss_lines = []
                st.moss_ai_stream = []
                st.moss_cmd = f"问题 {index}"
                c._handle_moss_key("enter", st)
                for _ in range(100):
                    c.moss_ai_pump(st)
                    if not st.moss_ai_busy and not st.moss_ai_stream:
                        break
        self.assertLessEqual(len(st.moss_ai_hist), c.AI_HISTORY_LIMIT)

    def test_status_says_the_key_is_missing(self):
        st = c.State(moss=True)
        c.moss_ai_command("ai", st)
        joined = "\n".join(st.moss_lines)
        self.assertIn("未设置", joined)
        self.assertIn("ai key", joined)
        # The endpoint line shows the base the operator configured, not the
        # fully derived /chat/completions URL.
        self.assertIn(c.AI_DEFAULT_BASE, joined)
        self.assertNotIn("/chat/completions", joined)


class NasaTests(unittest.TestCase):
    """The NASA access gate and the visual LEO mission dashboard."""

    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")

    def test_trigger_is_exact_and_case_insensitive(self):
        for text in ("nasa", "NASA", " Nasa ", "\tNASA\n"):
            self.assertTrue(c.is_nasa_trigger(text), text)
        for text in ("nas", "nasa1", "nasa calc", "", "sin(nasa)"):
            self.assertFalse(c.is_nasa_trigger(text), text)

    def test_plan_and_activation_prepare_the_dashboard(self):
        rng = random.Random(7)
        plan = c.make_nasa_plan(rng)
        self.assertIn(plan.craft, c.NASA_CRAFT)
        self.assertIn(plan.station, c.NASA_STATIONS)
        self.assertRegex(plan.session, r"^0x[0-9A-F]{8}$")
        self.assertGreaterEqual(len(c.NASA_SATELLITES), 12)
        self.assertEqual(len(c.NASA_CRAFT), len(set(c.NASA_CRAFT)))

        state = c.State()
        c.activate_nasa(state, plan, rng)
        self.assertTrue(state.nasa)
        self.assertFalse(state.moss)
        self.assertFalse(state.nasa_login)
        self.assertEqual(state.nasa_craft, plan.craft)
        self.assertEqual(state.nasa_station, plan.station)
        self.assertEqual(state.nasa_session, plan.session)
        self.assertIn(state.nasa_message, c.NASA_MESSAGES)
        self.assertEqual(state.nasa_pw, "")
        self.assertEqual(state.nasa_pw_error, "")
        self.assertEqual(len(state.nasa_fleet), 7)
        self.assertEqual(state.nasa_craft, c.NASA_SATELLITES[state.nasa_fleet[0]].name)
        self.assertEqual(state.nasa_selected, -1)
        self.assertEqual(state.nasa_cmd, "")
        self.assertTrue(state.nasa_log)

    def test_access_gate_requires_the_nasa_code(self):
        palette = c.Palette(False)
        state = c.State(nasa_login=True)
        for cols, rows in ((40, 16), (40, 30), (88, 30), (110, 34), (120, 40)):
            lines = c.nasa_gate_frame(state, palette, cols, rows, 7)
            self.assertEqual(len(lines), rows, (cols, rows))
            for line in lines:
                self.assertLessEqual(c.text_width(line), cols, (cols, rows))
            joined = "\n".join(lines)
            self.assertIn("任务操作员访问", joined)
            self.assertIn("访问码", joined)
            self.assertIn("提示 · 机构缩写", joined)
            self.assertIn("回车认证", joined)
            self.assertNotIn("▰", joined)
            self.assertNotIn("550W", joined)

        state.nasa_pw = "nasa"
        masked = "\n".join(c.nasa_gate_frame(state, palette, 110, 34, 7))
        self.assertIn("••••", masked)
        self.assertNotIn("> nasa", masked)

        state.nasa_pw_error = "拒绝访问 · 访问码无法识别"
        denied = "\n".join(c.nasa_gate_frame(state, palette, 110, 34, 7))
        self.assertIn("拒绝访问 · 访问码无法识别", denied)

    def test_nasa_start_rejects_a_wrong_code_then_accepts_nasa(self):
        state = c.State()
        palette = c.Palette(False, backdrop=(9, 14, 26))
        plan = c.NasaLinkPlan("TERRA", "MADRID", "0xCAFEBABE")
        seen_errors = []

        class GateReader:
            def __init__(self):
                self.keys = iter(("x", "enter", "n", "a", "s", "a", "enter"))

            def poll(self, timeout=None):
                return next(self.keys, "ctrl+c")

        def fake_present(lines, palette, first=False):
            seen_errors.append(state.nasa_pw_error)

        def fake_nasa_connect(state, palette, reader=None, rng=None):
            palette.backdrop = c.NASA_BG
            return plan

        with mock.patch.multiple(
            c,
            present=fake_present,
            term_size=lambda: (110, 34),
            nasa_connect=fake_nasa_connect,
        ):
            with mock.patch.object(c.sys, "stdout", mock.Mock()):
                self.assertTrue(
                    c.nasa_start(state, palette, reader=GateReader(), rng=random.Random(5))
                )

        self.assertIn("拒绝访问 · 访问码无法识别", seen_errors)
        self.assertTrue(state.nasa)
        self.assertFalse(state.nasa_login)
        self.assertFalse(state.moss)
        self.assertEqual(state.nasa_craft, "TERRA")
        self.assertEqual(state.nasa_station, "MADRID")
        self.assertEqual(palette.backdrop, c.NASA_BG)

    def test_escape_cancels_the_gate_and_restores_the_calculator(self):
        state = c.State()
        palette = c.Palette(False, backdrop=(9, 14, 26))

        class EscReader:
            def poll(self, timeout=None):
                return "esc"

        with mock.patch.multiple(
            c,
            present=lambda *args, **kwargs: None,
            term_size=lambda: (88, 30),
        ):
            with mock.patch.object(c.sys, "stdout", mock.Mock()):
                self.assertFalse(c.nasa_start(state, palette, reader=EscReader()))

        self.assertFalse(state.nasa)
        self.assertFalse(state.nasa_login)
        self.assertEqual(state.nasa_pw, "")
        self.assertEqual(palette.backdrop, (9, 14, 26))

    def test_grant_transition_is_visual_and_fits(self):
        palette = c.Palette(False)
        plan = c.NasaLinkPlan("AQUA", "GOLDSTONE", "0x1234ABCD")
        for cols, rows in ((40, 16), (88, 30), (120, 40)):
            for tick in (0, 5, 11):
                frame = c.nasa_grant_frame(cols, rows, palette, plan, tick)
                self.assertEqual(len(frame), rows, (cols, rows, tick))
                for line in frame:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows, tick))
                joined = "\n".join(frame)
                self.assertIn("授权通过", joined)
                self.assertIn("LEO 控制台已上线", joined)
                self.assertIn("N A S A", joined)

    def test_visual_console_frames_fit_and_hide_the_calculator_panels(self):
        palette = c.Palette(False)
        for cols in (40, 52, 66, 76, 88, 110, 120):
            for rows in (16, 20, 24, 30, 40):
                state = c.State(nasa=True)
                state.nasa_craft = "ISS"
                state.nasa_station = "WHITE SANDS"
                state.nasa_session = "0xDEADBEEF"
                state.nasa_message = "轨道稳定 · 控制台就绪"
                lines = c.build_frame(state, palette, cols, rows, 0.0)
                self.assertLessEqual(len(lines), rows, (cols, rows))
                for line in lines:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows))
                joined = "\n".join(lines)
                self.assertNotIn("HISTORY", joined)
                self.assertNotIn("EXPRESSION", joined)
                self.assertNotIn("NASA://", joined)
                self.assertIn("轨道视窗", joined)
                self.assertIn("点击卫星", joined)
                self.assertIn("遥测", joined)
                self.assertIn("高度", joined)
                self.assertIn("信号", joined)
                self.assertIn("命令行终端", joined)
                self.assertIn("NASA> ", joined)
                if cols >= 76:
                    self.assertIn("地球", joined)

    def test_clicking_a_satellite_shows_details_and_blank_clears_it(self):
        palette = c.Palette(False)
        state = c.State(nasa=True)
        c.activate_nasa(
            state,
            c.NasaLinkPlan("ISS", "WHITE SANDS", "0xABCDEF01"),
            random.Random(2),
        )
        c.build_nasa_frame(state, palette, 110, 34, 0.0)
        self.assertTrue(state.nasa_hits)
        x, y, _width, catalog_index = state.nasa_hits[0]
        self.assertTrue(c._handle_nasa_mouse(f"mouse:0:{x}:{y}:press", state))
        self.assertEqual(state.nasa_selected, catalog_index)
        self.assertTrue(any("已选择卫星" in line for line in state.nasa_log))

        detail = "\n".join(c.build_nasa_frame(state, palette, 110, 34, 0.0))
        self.assertIn("卫星详情", detail)
        self.assertIn(c.NASA_SATELLITES[catalog_index].name_zh, detail)

        hit_cells = {
            (hit_x + offset, hit_y)
            for hit_x, hit_y, hit_w, _index in state.nasa_hits
            for offset in range(hit_w)
        }
        orbit_x, orbit_y, orbit_w, orbit_h = state.nasa_orbit_rect
        blank = next(
            (bx, by)
            for by in range(orbit_y, orbit_y + orbit_h)
            for bx in range(orbit_x, orbit_x + orbit_w)
            if (bx, by) not in hit_cells
        )
        self.assertTrue(
            c._handle_nasa_mouse(f"mouse:0:{blank[0]}:{blank[1]}:press", state)
        )
        self.assertEqual(state.nasa_selected, -1)

    def test_terminal_accepts_commands_and_exits(self):
        palette = c.Palette(False, backdrop=(9, 14, 26))
        state = c.State(nasa=True)
        c.activate_nasa(
            state,
            c.NasaLinkPlan("TERRA", "MADRID", "0x0BADF00D"),
            random.Random(4),
        )
        state.nasa_backdrop = (9, 14, 26)
        for key in "help":
            self.assertFalse(c._handle_nasa_key(key, state))
        self.assertFalse(c._handle_nasa_key("enter", state))
        self.assertTrue(any("exit" in line for line in state.nasa_log))

        for key in "status":
            c._handle_nasa_key(key, state)
        self.assertFalse(c._handle_nasa_key("enter", state))
        self.assertTrue(any("当前卫星" in line for line in state.nasa_log))

        for key in "exit":
            self.assertFalse(c._handle_nasa_key(key, state))
        self.assertTrue(c._handle_nasa_key("enter", state))
        c.deactivate_nasa(state, palette)
        self.assertFalse(state.nasa)
        self.assertEqual(palette.backdrop, (9, 14, 26))
        self.assertEqual(state.nasa_cmd, "")

    def test_sgr_mouse_sequence_parser(self):
        self.assertEqual(
            c._parse_mouse_sequence(b"[<0;10;5M"), "mouse:0:9:4:press"
        )
        self.assertEqual(
            c._parse_mouse_sequence(b"[<0;10;5m"), "mouse:0:9:4:release"
        )
        self.assertIsNone(c._parse_mouse_sequence(b"[A"))
        self.assertIsNone(c._parse_mouse_sequence(b"[<x;1;2M"))

    def test_run_app_routes_the_nasa_trigger(self):
        activated = []

        class FakeReader:
            def __init__(self):
                self.keys = iter(("n", "a", "s", "a", "enter", None, None, "ctrl+c"))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def poll(self, timeout=None):
                return next(self.keys, "ctrl+c")

        class FakeOut:
            def isatty(self):
                return True

            def write(self, text):
                pass

            def flush(self):
                pass

        class FakeIn:
            def isatty(self):
                return True

        def fake_nasa_start(state, palette, reader=None):
            activated.append(state)
            c.activate_nasa(
                state,
                c.NasaLinkPlan("ISS", "WHITE SANDS", "0x11111111"),
                random.Random(1),
            )
            return True

        with mock.patch.multiple(
            c,
            RawInput=FakeReader,
            splash=lambda *args: None,
            draw=lambda *args, **kwargs: None,
            save_session=lambda *args, **kwargs: True,
            enable_vt=lambda: None,
            enable_mouse=lambda: None,
            disable_mouse=lambda: None,
            term_size=lambda: (88, 30),
            nasa_start=fake_nasa_start,
        ):
            with mock.patch.object(c.sys, "stdout", FakeOut()):
                with mock.patch.object(c.sys, "stdin", FakeIn()):
                    self.assertEqual(c.run_app(False, persist=True), 0)

        self.assertEqual(len(activated), 1)
        self.assertTrue(activated[0].nasa)
        self.assertFalse(activated[0].moss)


class StockTests(unittest.TestCase):
    """The A-share terminal: simulated quotes, A-share colours, Esc recovery."""

    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")

    def test_trigger_accepts_stock_and_chinese_aliases(self):
        for text in ("stock", "STOCK", " Stock ", "a股", "股市"):
            self.assertTrue(c.is_stock_trigger(text), text)
        for text in ("sto", "stock1", "stocks", "", "sin(stock)", "600519"):
            self.assertFalse(c.is_stock_trigger(text), text)

    def test_watchlist_fits_and_keeps_red_up_green_down(self):
        palette = c.Palette(False)
        state = c.State(stock_tick=42)
        for cols, rows in ((60, 20), (80, 26), (100, 32), (120, 40)):
            lines = c.build_stock_frame(state, palette, cols, rows)
            self.assertEqual(len(lines), rows, (cols, rows))
            for line in lines:
                self.assertLessEqual(c.text_width(line), cols, (cols, rows))
            joined = "\n".join(lines)
            self.assertIn("A股行情终端", joined)
            self.assertIn("模拟行情", joined)
            self.assertIn("快讯", joined)
            self.assertIn("韭菜指数", joined)
            self.assertIn("板块热度", joined)
            self.assertIn("600519", joined)

        # With colour on,上涨 must be the A-share red and 下跌 the green.
        coloured = "\n".join(c.build_stock_frame(state, c.Palette(True), 100, 32))
        self.assertIn("38;2;%d;%d;%d" % c.STOCK_UP, coloured)
        self.assertIn("38;2;%d;%d;%d" % c.STOCK_DOWN, coloured)
        # Red must lead on the up colour, green on the down colour.
        self.assertGreater(c.STOCK_UP[0], c.STOCK_UP[1])
        self.assertGreater(c.STOCK_UP[0], c.STOCK_UP[2])
        self.assertGreater(c.STOCK_DOWN[1], c.STOCK_DOWN[0])
        self.assertGreater(c.STOCK_DOWN[1], c.STOCK_DOWN[2])

    def test_quotes_are_deterministic_and_bounded(self):
        for index in range(len(c.STOCK_UNIVERSE)):
            a = c._stock_quote(index, 30)
            b = c._stock_quote(index, 30)
            self.assertEqual(a, b)
            price, change, delta = a
            self.assertGreater(price, 0)
            self.assertAlmostEqual(delta, price - c.STOCK_UNIVERSE[index][2])
            self.assertLess(abs(change), 0.12)
        self.assertNotEqual(c._stock_quote(0, 30), c._stock_quote(0, 31))

    def test_detail_frame_has_book_and_same_dimensions(self):
        palette = c.Palette(False)
        state = c.State(stock_tick=12, stock_selected=2, stock_detail=True)
        for cols, rows in ((70, 24), (100, 32)):
            lines = c.build_stock_detail_frame(state, palette, cols, rows)
            self.assertEqual(len(lines), rows)
            for line in lines:
                self.assertLessEqual(c.text_width(line), cols, (cols, rows))
            joined = "\n".join(lines)
            self.assertIn("601318", joined)
            self.assertIn("五档盘口", joined)
            self.assertIn("卖五", joined)
            self.assertIn("买一", joined)
            self.assertIn("市盈率", joined)

    def test_english_frame_has_no_chinese_leak(self):
        c.set_lang("en")
        state = c.State(stock_tick=42)
        palette = c.Palette(False)
        for frame in (c.build_stock_frame(state, palette, 100, 32),
                      c.build_stock_detail_frame(state, palette, 100, 32)):
            joined = "\n".join(frame)
            self.assertNotRegex(joined, r"[\u4e00-\u9fff]")
            self.assertIn("MARKET TERMINAL", joined)
        detail = "\n".join(c.build_stock_detail_frame(state, palette, 100, 32))
        self.assertIn("SELL 5", detail)
        self.assertIn("BUY 1", detail)

    def test_stock_start_restores_state_on_esc(self):
        state = c.State()
        palette = c.Palette(False, backdrop=(9, 14, 26))

        class Reader:
            def __init__(self):
                self.keys = iter(("up", "down", "right", "enter", "esc", "esc"))

            def poll(self, timeout=None):
                return next(self.keys, "esc")

        with mock.patch.multiple(
            c,
            present=lambda *args, **kwargs: None,
            term_size=lambda: (100, 32),
        ):
            self.assertTrue(c.stock_start(state, palette, Reader()))

        self.assertFalse(state.stock)
        self.assertFalse(state.stock_detail)
        self.assertEqual(palette.backdrop, (9, 14, 26))
        self.assertIsNone(state.stock_backdrop)
        self.assertEqual(state.buffer, "")


class CrossTests(unittest.TestCase):
    """The GOD easter egg: a rotating 3D cross rendered from a point cloud."""

    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")

    def test_trigger_is_case_insensitive(self):
        seen = []

        class FakeReader:
            def __init__(self):
                self.keys = iter(("G", "O", "D", "enter", None, "ctrl+c"))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def poll(self, timeout=None):
                return next(self.keys, "ctrl+c")

        class FakeOut:
            def isatty(self):
                return True

            def write(self, text):
                pass

            def flush(self):
                pass

        class FakeIn:
            def isatty(self):
                return True

        with mock.patch.multiple(
            c,
            RawInput=FakeReader,
            splash=lambda *args: None,
            draw=lambda *args, **kwargs: None,
            save_session=lambda *args, **kwargs: True,
            enable_vt=lambda: None,
            term_size=lambda: (88, 30),
            holy_cross=lambda *args, **kwargs: seen.append(args[0]),
        ):
            with mock.patch.object(c.sys, "stdout", FakeOut()):
                with mock.patch.object(c.sys, "stdin", FakeIn()):
                    self.assertEqual(c.run_app(False, persist=False), 0)

        self.assertEqual(len(seen), 1)
        self.assertFalse(seen[0].buffer)

    def test_frame_is_a_solid_cross(self):
        pal = c.Palette(False)
        lines = c._cross_frame(0.0, 0.0, 100, 30, 0, pal)
        self.assertEqual(len(lines), 30)
        for line in lines:
            self.assertLessEqual(c.text_width(line), 100)

        spans = []
        for line in lines:
            cells = [i for i, ch in enumerate(line) if ch != " "]
            spans.append((cells[0], cells[-1], len(cells)) if cells else None)
        filled = [span for span in spans if span]
        self.assertGreaterEqual(len(filled), 18)  # tall enough to read as a cross

        widest = max(span[2] for span in filled)
        narrowest = min(span[2] for span in filled[len(filled) // 2:])
        self.assertGreater(widest, 28)  # the arms
        self.assertLess(narrowest, 16)  # the shaft
        # Everything stays inside the screen and roughly centred.
        self.assertGreaterEqual(min(span[0] for span in filled), 20)
        self.assertLessEqual(max(span[1] for span in filled), 80)

    def test_frame_survives_tiny_terminals(self):
        pal = c.Palette(False)
        for cols, rows in ((44, 16), (32, 14), (24, 12)):
            lines = c._cross_frame(0.3, 0.0, cols, rows, 0, pal)
            self.assertEqual(len(lines), rows)
            for line in lines:
                self.assertLessEqual(c.text_width(line), cols)

    def test_rotation_changes_the_shading(self):
        pal = c.Palette(False)
        front = c._cross_frame(0.0, 0.0, 100, 30, 0, pal)
        turned = c._cross_frame(0.6, 0.0, 100, 30, 0, pal)
        self.assertNotEqual(front[len(front) // 2], turned[len(turned) // 2])

    def test_english_cross_has_no_chinese(self):
        c.set_lang("en")
        pal = c.Palette(False)
        title = c.t("✝  天 国 之 门   ·   KINGDOM COME  ✝")
        lines = c._cross_frame(0.0, 0.0, 100, 30, 0, pal, title=title, hint=c.t("按任意键返回"))
        han = re.compile(r"[\u4e00-\u9fff]")
        for line in lines:
            self.assertIsNone(han.search(line), line)

    def test_holy_cross_restores_the_backdrop(self):
        pal = c.Palette(True, backdrop=(9, 14, 26))

        class FakeReader:
            def poll(self, timeout=None):
                return "enter"

        with mock.patch.multiple(
            c,
            term_size=lambda: (100, 30),
            present=lambda *args, **kwargs: None,
            _pulse=lambda reader, seconds: True,
        ):
            with mock.patch.object(c.sys, "stdout", mock.MagicMock()):
                c.holy_cross(c.State(), pal, FakeReader())
        self.assertEqual(pal.backdrop, (9, 14, 26))


class ConversionTests(unittest.TestCase):
    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")

    def test_length_conversions(self):
        self.assertAlmostEqual(c.convert_units(10, "km", "mi"), 6.2137119223733395, places=9)
        self.assertAlmostEqual(c.convert_units(1, "mi", "ft"), 5280.0, places=6)
        self.assertAlmostEqual(c.convert_units(1, "in", "cm"), 2.54, places=9)

    def test_temperature_conversions(self):
        self.assertEqual(c.convert_units(100, "C", "F"), 212.0)
        self.assertEqual(c.convert_units(-40, "C", "F"), -40.0)
        self.assertAlmostEqual(c.convert_units(0, "K", "C"), -273.15, places=9)
        self.assertAlmostEqual(c.convert_units(98.6, "fahrenheit", "celsius"), 37.0, places=6)

    def test_aliases_and_chinese_units(self):
        self.assertAlmostEqual(
            c.convert_units(10, "公里", "英里"), c.convert_units(10, "km", "mi"), places=9
        )
        self.assertAlmostEqual(c.convert_units(1, "gb", "mib"), 953.67431640625, places=6)

    def test_unit_errors(self):
        with self.assertRaises(c.CalcError) as ctx:
            c.convert_units(1, "km", "kg")
        self.assertIn("同一类别", str(ctx.exception))
        with self.assertRaises(c.CalcError) as ctx:
            c.convert_units(1, "xyz", "m")
        self.assertIn("未知单位", str(ctx.exception))

    def test_unit_command_stores_result(self):
        state = c.State()
        c.run_command(":unit 10 km mi", state)
        self.assertIn("mi", state.last_result)
        self.assertAlmostEqual(state.ans, 6.2137119223733395, places=9)
        self.assertEqual(state.history[-1][0], ":unit 10 km mi")
        # the converted value must be usable by the next expression
        state.buffer = "ans*2"
        c.submit(state)
        self.assertAlmostEqual(state.ans, 12.427423844746679, places=6)

    def test_unit_command_accepts_inline_unit(self):
        state = c.State()
        c.run_command(":unit 10km mi", state)
        self.assertIn("6.21", state.last_result)

    def test_unit_command_usage_errors(self):
        state = c.State()
        for bad in (":unit", ":unit 10 km", ":unit 10 km kg"):
            with self.assertRaises(c.CalcError):
                c.run_command(bad, state)

    def test_fractions(self):
        self.assertEqual(c.fraction_text(0.75), "3/4")
        self.assertEqual(c.fraction_text(0.1), "1/10")
        self.assertEqual(c.fraction_text(2 / 3), "2/3")
        self.assertIn("1 1/2", c.fraction_text(1.5))
        self.assertIn("-1 1/2", c.fraction_text(-1.5))
        # irrational numbers must not pretend to be exact
        self.assertTrue(c.fraction_text(math.pi).startswith("≈"))

    def test_scientific_notation(self):
        self.assertEqual(c.sci_text(123456), "1.23456 × 10^5")
        self.assertEqual(c.sci_text(0.00042), "4.2 × 10^-4")
        self.assertEqual(c.sci_text(-1.5e10), "-1.5 × 10^10")
        self.assertEqual(c.sci_text(0), "0")
        # big integers keep every digit instead of going through a float
        self.assertEqual(c.sci_text(10 ** 30), "1 × 10^30")
        self.assertEqual(c.sci_text(123456789012345678901234567890), "1.2345678901234567890123456789 × 10^29")

    def test_commands_are_bilingual(self):
        c.set_lang("en")
        state = c.State()
        for bad in (":unit 1 km kg", ":unit 1 xyz m", ":frac", ":sci"):
            with self.assertRaises(c.CalcError) as ctx:
                c.run_command(bad, state)
            self.assertNotRegex(str(ctx.exception), r"[\u4e00-\u9fff]")


class LanguageTests(unittest.TestCase):
    HAN = re.compile(r"[\u4e00-\u9fff]")

    def setUp(self):
        c.set_lang("zh")
        self.addCleanup(c.set_lang, "zh")

    def test_switch_and_fallback(self):
        self.assertTrue(c.set_lang("en"))
        self.assertEqual(c.LANG, "en")
        self.assertEqual(c.t("除以零"), "division by zero")
        self.assertEqual(c.t("not a known string"), "not a known string")
        self.assertFalse(c.set_lang("klingon"))
        self.assertEqual(c.LANG, "en")
        self.assertTrue(c.set_lang("zh"))
        self.assertEqual(c.t("除以零"), "除以零")

    def test_every_translated_string_has_an_entry(self):
        with open(c.__file__, encoding="utf-8") as handle:
            source = handle.read()
        keys = set(re.findall(r'\b(?:t|tf)\("([^"]*)"', source))
        keys |= set(re.findall(r"\b(?:t|tf)\('([^']*)'", source))
        keys = {key for key in keys if self.HAN.search(key)}
        missing = sorted(key for key in keys if key not in c.EN_TEXT)
        self.assertEqual(missing, [], "missing EN_TEXT entries: %r" % missing)

    def test_english_entries_are_english(self):
        leftovers = [zh for zh, en in c.EN_TEXT.items() if self.HAN.search(en)]
        self.assertEqual(leftovers, [])

    def test_placeholders_match(self):
        for zh, en in c.EN_TEXT.items():
            self.assertEqual(
                set(re.findall(r"\{(\w+)\}", zh)),
                set(re.findall(r"\{(\w+)\}", en)),
                "placeholder mismatch in %r" % zh,
            )

    def test_english_frame_has_no_chinese(self):
        c.set_lang("en")
        palette = c.Palette(False)
        state = c.demo_state()
        for cols, rows in ((110, 34), (88, 30), (60, 20)):
            lines = c.build_frame(state, palette, cols, rows, 0.0)
            leaks = [line for line in lines if self.HAN.search(c.ANSI_RE.sub("", line))]
            self.assertEqual(leaks, [], "%dx%d leaked %r" % (cols, rows, leaks[:2]))

    def test_english_poem_has_no_chinese(self):
        for title, body in c.HELL_POEM_LAYERS_EN:
            self.assertFalse(self.HAN.search(title + "".join(body)), title)

    def test_english_moss_and_help_have_no_chinese(self):
        c.set_lang("en")
        palette = c.Palette(False)
        frames = [
            c.moss_warning_frame(palette, 100, 28, 3, 2),
            c.moss_boot_frame(palette, 100, 28, 6, 9),
            c.moss_connect_frame(64, 100, 28, palette, c.MossLinkPlan()),
            c.moss_grant_frame(palette, 100, 28, 1),
        ]
        state = c.demo_state()
        state.help_open = True
        frames.append(c.build_frame(state, palette, 100, 30, 0.0))
        state.moss = True
        state.moss_super = True
        state.moss_cmd = "Get-Date"
        frames.append(c.build_moss_frame(state, palette, 100, 30, 0.0))

        for lines in frames:
            leaks = [line for line in lines if self.HAN.search(c.ANSI_RE.sub("", line))]
            self.assertEqual(leaks, [], "leaked %r" % (leaks[:2],))

    def test_english_nasa_frames_have_no_chinese(self):
        c.set_lang("en")
        palette = c.Palette(False)
        plan = c.NasaLinkPlan("ISS", "WHITE SANDS", "0x12345678")
        gate_state = c.State(nasa_login=True)
        console_state = c.State(nasa=True)
        console_state.nasa_craft = "ISS"
        console_state.nasa_station = "WHITE SANDS"
        console_state.nasa_session = "0x12345678"
        console_state.nasa_message = "ORBIT STABLE · GO FOR CONSOLE"
        console_state.nasa_log = [c.t("终端已连接 · 输入 exit 退出")]
        console_state.nasa_selected = 0
        frames = [
            c.nasa_gate_frame(gate_state, palette, 100, 30, 5),
            c.nasa_grant_frame(100, 30, palette, plan, 5),
            c.build_nasa_frame(console_state, palette, 100, 30, 0.0),
        ]
        for lines in frames:
            leaks = [line for line in lines if self.HAN.search(c.ANSI_RE.sub("", line))]
            self.assertEqual(leaks, [], "leaked %r" % (leaks[:2],))


class RenderTests(unittest.TestCase):
    def test_frames_fit_the_screen(self):
        palette = c.Palette(False)
        for cols in (40, 52, 66, 88, 120):
            for rows in (16, 20, 24, 30, 40):
                state = c.demo_state()
                lines = c.build_frame(state, palette, cols, rows, 0.0)
                self.assertLessEqual(len(lines), rows, (cols, rows))
                for line in lines:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows))

    def test_help_panel_fits_width(self):
        palette = c.Palette(False)
        for cols in (40, 52, 88):
            state = c.demo_state()
            state.help_open = True
            lines = c.build_frame(state, palette, cols, 30, 0.0)
            for line in lines:
                self.assertLessEqual(c.text_width(line), cols, cols)

    def test_results_and_errors_render(self):
        palette = c.Palette(False)
        state = c.demo_state()
        state.buffer = "1/0"
        state.error = "除以零"
        lines = c.build_frame(state, palette, 88, 30, 0.0)
        self.assertTrue(any("除以零" in line for line in lines))

    def test_graph_frames_fit_the_screen(self):
        palette = c.Palette(False)
        for cols in (40, 52, 66, 88, 120):
            for rows in (16, 20, 24, 30, 40):
                state = c.State(mode="graph", plot_expr="sin(x)")
                lines = c.build_frame(state, palette, cols, rows, 0.0)
                self.assertLessEqual(len(lines), rows, (cols, rows))
                for line in lines:
                    self.assertLessEqual(c.text_width(line), cols, (cols, rows))
                if cols >= 52 and rows >= 20:
                    joined = "\n".join(lines)
                    self.assertTrue(
                        any(0x2800 <= ord(ch) <= 0x28FF for ch in joined),
                        (cols, rows),
                    )

    def test_graph_errors_are_visible(self):
        palette = c.Palette(False)
        state = c.State(mode="graph", plot_expr="nosuch(x)")
        lines = c.build_frame(state, palette, 88, 30, 0.0)
        self.assertTrue(any("未知函数" in line for line in lines))

    def test_wide_characters(self):
        self.assertEqual(c.text_width("中文"), 4)
        self.assertEqual(c.text_width("abc"), 3)
        padded = c.seg_row([("中文", "")], 8, "center")
        self.assertEqual(c.text_width(padded), 8)


class DebPackagingTests(unittest.TestCase):
    """The .deb writer is pure Python, so it is checked on both platforms."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def _fake_binaries(self, suffix="-linux-x86_64"):
        for base in ("NEBULA_CALC", "NEBULA_CALC_EN"):
            (self.tmp / (base + suffix)).write_bytes(b"\x7fELF" + b"\x00" * 512)

    def test_deb_members_and_control(self):
        self._fake_binaries()
        deb = build_deb.build("1.12", self.tmp, "amd64", 1765330000)
        info = build_deb.inspect(deb)
        self.assertEqual(info["members"], ["debian-binary", "control.tar.gz", "data.tar.gz"])
        self.assertIn("./usr/bin/nebula-calc", info["files"])
        control = info["control"]
        self.assertIn("Package: nebula-calc", control)
        self.assertIn("Version: 1.12", control)
        self.assertIn("Architecture: amd64", control)
        self.assertIn("Depends: libc6", control)

    def test_deb_install_locations(self):
        self._fake_binaries()
        deb = build_deb.build("1.12", self.tmp, "amd64", 1765330000)
        files = build_deb.inspect(deb)["files"]
        for path in (
            "./usr/bin/nebula-calc",
            "./usr/bin/nebula-calc-en",
            "./usr/share/applications/nebula-calc.desktop",
            "./usr/share/doc/nebula-calc/copyright",
        ):
            self.assertIn(path, files)
        # Nothing may escape the package root.
        for path in files:
            self.assertTrue(path.startswith("./"), path)
            self.assertNotIn("..", path)

    def test_missing_binaries_are_reported(self):
        with self.assertRaises(SystemExit):
            build_deb.build("1.12", self.tmp, "amd64", 1765330000)

    def test_installed_size_is_in_kib(self):
        self._fake_binaries()
        deb = build_deb.build("1.12", self.tmp, "amd64", 1765330000)
        control = build_deb.inspect(deb)["control"]
        size_line = [line for line in control.splitlines() if line.startswith("Installed-Size:")][0]
        self.assertGreater(int(size_line.split(":")[1]), 0)


class FakeTerminal:
    """A very small VT100 screen, enough to replay what ``_emit`` writes.

    It counts wraps: a wrap is exactly what pushes an embedded panel's picture
    up by one line and reads as flicker on the device.
    """

    def __init__(self, cols, rows):
        self.cols = cols
        self.rows = rows
        self.grid = [[" "] * cols for _ in range(rows)]
        self.row = 0
        self.col = 0
        self.wraps = 0

    def feed(self, stream):
        index = 0
        while index < len(stream):
            char = stream[index]
            if char == "\x1b":
                match = re.match(r"\x1b\[([0-9;?]*)([A-Za-z])", stream[index:])
                if not match:
                    index += 1
                    continue
                params, final = match.group(1), match.group(2)
                numbers = [p for p in params.split(";") if p]
                if final == "H":
                    self.row = int(numbers[0]) - 1 if numbers else 0
                    self.col = int(numbers[1]) - 1 if len(numbers) > 1 else 0
                elif final == "J":
                    self.grid = [[" "] * self.cols for _ in range(self.rows)]
                elif final == "K":
                    for x in range(max(0, self.col), self.cols):
                        self.grid[self.row][x] = " "
                index += match.end()
                continue
            if char == "\n":
                self.row += 1
                index += 1
                continue
            if char == "\r":
                self.col = 0
                index += 1
                continue
            width = c.char_width(char)
            if self.col + width > self.cols:
                self.wraps += 1
                self.row += 1
                self.col = 0
            if 0 <= self.row < self.rows and self.col < self.cols:
                self.grid[self.row][self.col] = char
                if width == 2 and self.col + 1 < self.cols:
                    self.grid[self.row][self.col + 1] = ""
            self.col += width
            index += 1
        return self

    def text(self):
        return ["".join(row).rstrip() for row in self.grid]


class ScreenWriteTests(unittest.TestCase):
    """What goes on the wire: no wrap, no scroll, no needless repaints.

    A big-screen panel (HiteVision and friends) shows every whole-screen
    rewrite as a flicker, and scrolls itself up by a line whenever a row is
    pushed past the right margin. These tests pin both behaviours down.
    """

    def setUp(self):
        import io

        self.io = io
        c.reset_screen()
        self.addCleanup(c.reset_screen)
        size = mock.patch.object(c, "screen_size", lambda: (60, 12))
        size.start()
        self.addCleanup(size.stop)
        self.buffer = io.StringIO()
        stdout = mock.patch.object(c.sys, "stdout", self.buffer)
        stdout.start()
        self.addCleanup(stdout.stop)
        self.pal = c.Palette(True)

    def paint(self, rows, first=False):
        self.buffer.seek(0)
        self.buffer.truncate(0)
        c._emit(rows, self.pal, first)
        return self.buffer.getvalue()

    def payloads(self, painted):
        parts = re.split(r"\x1b\[\d+;1H", painted)
        return parts[0], parts[1:]

    def test_a_frame_never_wraps_or_scrolls(self):
        head, rows = self.payloads(self.paint(["x" * 500] * 12, first=True))
        self.assertEqual(head, "\x1b[H\x1b[2J")
        self.assertEqual(len(rows), 12)
        # Every row is clipped to cols - 1 and padded to exactly that width, so
        # the terminal never has to wrap (wrapping is what scrolls the screen).
        for row in rows:
            self.assertEqual(c.visible_width(row), 59)
        # Absolute addressing only: a stray newline would shift rows on a
        # terminal that treats LF differently from CRLF.
        self.assertNotIn("\n", "".join(rows))

    def test_wide_glyphs_are_never_split(self):
        clipped = c.clip_line("中文中文中文", 5)
        self.assertEqual(c.visible_width(clipped), 4)
        self.assertTrue("中文中文".startswith(clipped))

    def test_clipping_keeps_the_colour_codes(self):
        clipped = c.clip_line("\x1b[38;2;1;2;3m" + "字" * 40, 9)
        self.assertTrue(clipped.startswith("\x1b[38;2;1;2;3m"))
        self.assertEqual(c.visible_width(clipped), 8)

    def test_an_unchanged_frame_writes_nothing(self):
        rows = [f"row {index}" for index in range(12)]
        self.assertTrue(self.paint(rows, first=True))
        self.assertEqual(self.paint(rows), "")

    def test_only_the_changed_rows_are_repainted(self):
        rows = [f"row {index}" for index in range(12)]
        self.paint(rows, first=True)
        changed = list(rows)
        changed[3] = "something else"
        painted = self.paint(changed)
        self.assertIn("\x1b[4;1H", painted)
        self.assertEqual(painted.count(";1H"), 1)

    def test_a_resize_repaints_every_row(self):
        rows = ["same"] * 12
        self.paint(rows, first=True)
        with mock.patch.object(c, "screen_size", lambda: (70, 12)):
            painted = self.paint(rows)
        self.assertIn("\x1b[2J", painted)
        self.assertIn("\x1b[12;1H", painted)

    def test_a_real_frame_replays_exactly(self):
        # The layout is built for term_size() (60x16 floor) but the panel only
        # has twelve rows: the extra lines are clipped, never scrolled.
        frame = c.build_frame(c.State(), self.pal, 60, 16, 0.0)
        self.assertLessEqual(len(frame), 16)
        painted = self.paint(frame, first=True)
        term = FakeTerminal(60, 12).feed(painted)
        self.assertEqual(term.wraps, 0)
        expected = [c.ANSI_RE.sub("", line).rstrip() for line in frame][:12]
        self.assertEqual(term.text(), expected)

    def test_layout_floor_never_reaches_the_wire(self):
        with mock.patch.object(c, "screen_size", lambda: (30, 9)):
            self.assertEqual(c.term_size(), (40, 16))
            _, rows = self.payloads(self.paint(["y" * 100] * 16, first=True))
        # Only the nine rows the screen really has are written.
        self.assertEqual(len(rows), 9)
        for row in rows:
            self.assertEqual(c.visible_width(row), 29)


class PlatformTests(unittest.TestCase):
    """macOS and Android only change a handful of seams — pin them here."""

    def test_artifact_suffix_per_platform(self):
        with mock.patch.object(build_exe.os, "name", "nt"):
            self.assertEqual(build_exe.artifact_suffix(), ".exe")
        with (
            mock.patch.object(build_exe.os, "name", "posix"),
            mock.patch.object(build_exe.sys, "platform", "darwin"),
            mock.patch.object(build_exe.platform, "machine", lambda: "arm64"),
        ):
            self.assertEqual(build_exe.artifact_suffix(), "-macos-arm64")
        with (
            mock.patch.object(build_exe.os, "name", "posix"),
            mock.patch.object(build_exe.sys, "platform", "darwin"),
            mock.patch.object(build_exe.platform, "machine", lambda: "x86_64"),
        ):
            self.assertEqual(build_exe.artifact_suffix(), "-macos-x86_64")
        with (
            mock.patch.object(build_exe.os, "name", "posix"),
            mock.patch.object(build_exe.sys, "platform", "linux"),
            mock.patch.object(build_exe.platform, "machine", lambda: "aarch64"),
        ):
            self.assertEqual(build_exe.artifact_suffix(), "-linux-aarch64")

    def test_shell_name_follows_the_platform(self):
        with mock.patch.object(c.os, "name", "nt"):
            self.assertEqual(c.shell_name(), "PowerShell")
        with mock.patch.object(c.os, "name", "posix"):
            self.assertEqual(c.shell_name(), "shell")

    def _posix(self):
        return mock.patch.object(c.os, "name", "posix")

    def test_android_reads_the_clipboard_through_termux_api(self):
        def which(name):
            if name == "termux-clipboard-get":
                return "/data/data/com.termux/files/usr/bin/termux-clipboard-get"
            return None

        done = mock.Mock(returncode=0, stdout=b"2*(3+4)")
        with (
            self._posix(),
            mock.patch.object(c.shutil, "which", which),
            mock.patch("subprocess.run", return_value=done) as runner,
        ):
            self.assertEqual(c.read_clipboard(), "2*(3+4)")
        self.assertEqual(
            runner.call_args[0][0], ["/data/data/com.termux/files/usr/bin/termux-clipboard-get"]
        )

    def test_android_writes_the_clipboard_through_termux_api(self):
        def which(name):
            if name == "termux-clipboard-set":
                return "/data/data/com.termux/files/usr/bin/termux-clipboard-set"
            return None

        done = mock.Mock(returncode=0)
        with (
            self._posix(),
            mock.patch.object(c.shutil, "which", which),
            mock.patch("subprocess.run", return_value=done) as runner,
        ):
            self.assertTrue(c.write_clipboard("42"))
        self.assertEqual(callable(runner.call_args[1].get("input")), False)
        self.assertEqual(runner.call_args[1]["input"], b"42")

    def test_macos_still_uses_pbcopy(self):
        def which(name):
            if name in ("pbcopy", "pbpaste"):
                return "/usr/bin/" + name
            return None

        done = mock.Mock(returncode=0, stdout="")
        with (
            self._posix(),
            mock.patch.object(c.shutil, "which", which),
            mock.patch("subprocess.run", return_value=done),
        ):
            self.assertTrue(c.write_clipboard("ok"))

    def test_clipboard_channel_order_prefers_the_local_one(self):
        read_seen, write_seen = [], []

        def read_which(name):
            read_seen.append(name)
            return None

        def write_which(name):
            write_seen.append(name)
            return None

        with self._posix(), mock.patch.object(c.shutil, "which", read_which):
            self.assertEqual(c.read_clipboard(), "")
        with self._posix(), mock.patch.object(c.shutil, "which", write_which):
            self.assertFalse(c.write_clipboard("x"))
        self.assertEqual(read_seen[0], "termux-clipboard-get")
        self.assertEqual(write_seen[0], "termux-clipboard-set")


if __name__ == "__main__":
    unittest.main()
