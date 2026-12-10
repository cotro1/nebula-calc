# -*- coding: utf-8 -*-
"""NEBULA CALC · mobile core.

Nothing in this module imports Kivy, so every rule below can be unit-tested
head-lessly on the desktop.  The GUI layer (main.py) owns widgets and threads;
this layer owns arithmetic, history, and the MOSS uplink script.

The calculation engine itself is *not* reimplemented here — it is imported
straight from ``calculator.py`` so the phone and the terminal can never drift
apart on precedence, unit conversion or formatting.
"""

from __future__ import annotations

import os
import random
import threading
from dataclasses import dataclass, field
from typing import Callable

import calculator as engine
from calculator import (
    AI_DEFAULT_BASE,
    AI_DEFAULT_MODEL,
    AIConfig,
    CalcError,
    MOSS_QUOTES,
    MOSS_STAGES,
    State,
    ai_chat,
    calc,
    fmt_number,
    is_moss_trigger,
    load_ai_config,
    make_moss_plan,
    save_ai_config,
    set_lang,
    t,
)

__all__ = [
    "Line", "Outcome", "Session", "Settings", "Keypad",
    "MOSS_QUOTES", "MOSS_STAGES",
]

VERSION = engine.VERSION

MAX_LINES = 260
"""Older log lines are dropped so a long session cannot bloat the widget tree."""


# --------------------------------------------------------------------------
# log model
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Line:
    """One rendered row. ``style`` is a keyword the theme maps to a colour."""

    style: str
    text: str


@dataclass
class Outcome:
    """What the UI should do after Return."""

    kind: str                 # "value" | "error" | "moss" | "ai" | "empty"
    text: str = ""
    raw: str = ""

    @property
    def opens_moss(self) -> bool:
        return self.kind == "moss"

    @property
    def opens_ai(self) -> bool:
        return self.kind == "ai"


# --------------------------------------------------------------------------
# keypad definition
# --------------------------------------------------------------------------
# Each key is (label, token). A token ending in "(" inserts a call; ACTION_*
# tokens are handled by the session; a leading "!" marks a special command.

ACTION_CLEAR = "\x01clear"
ACTION_BACK = "\x01back"
ACTION_SIGN = "\x01sign"
ACTION_ANS = "\x01ans"
ACTION_EQUALS = "\x01equals"
ACTION_PAGE = "\x01page"
ACTION_ANGLE = "\x01angle"
ACTION_MEM_ADD = "\x01madd"
ACTION_MEM_SUB = "\x01msub"
ACTION_MEM_READ = "\x01mr"
ACTION_MEM_CLEAR = "\x01mc"

PAGE_BASIC = (
    (("AC", ACTION_CLEAR), ("←", ACTION_BACK), ("(", "("), (")", ")"), ("ƒx", ACTION_PAGE)),
    (("7", "7"), ("8", "8"), ("9", "9"), ("×", "*"), ("÷", "/")),
    (("4", "4"), ("5", "5"), ("6", "6"), ("−", "-"), ("^", "^")),
    (("1", "1"), ("2", "2"), ("3", "3"), ("+", "+"), ("√", "sqrt(")),
    (("0", "0"), (".", "."), ("±", ACTION_SIGN), ("ANS", ACTION_ANS), ("=", ACTION_EQUALS)),
)

PAGE_SCI = (
    (("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("π", "pi"), ("123", ACTION_PAGE)),
    (("asin", "asin("), ("acos", "acos("), ("atan", "atan("), ("e", "e"), ("abs", "abs(")),
    (("ln", "ln("), ("log", "log("), ("exp", "exp("), ("x²", "^2"), ("n!", "!")),
    (("1/x", "1/"), ("%", "%"), ("DEG", ACTION_ANGLE), ("M+", ACTION_MEM_ADD), ("MR", ACTION_MEM_READ)),
    (("AC", ACTION_CLEAR), ("←", ACTION_BACK), ("MC", ACTION_MEM_CLEAR), ("ANS", ACTION_ANS), ("=", ACTION_EQUALS)),
)

PAGES = (PAGE_BASIC, PAGE_SCI)

# Longest-first so backspace can remove a whole function name at once.
TOKENS = sorted(
    ("sqrt(", "cbrt(", "sin(", "cos(", "tan(", "asin(", "acos(", "atan(",
     "ln(", "log(", "exp(", "abs(", "pi", "e", "^2", "1/"),
    key=len,
    reverse=True,
)


class Keypad:
    """Page state for the on-screen keyboard."""

    def __init__(self) -> None:
        self.page = 0

    @property
    def rows(self):
        return PAGES[self.page]

    @property
    def label(self) -> str:
        return "ƒx" if self.page == 0 else "123"

    def toggle(self) -> int:
        self.page = (self.page + 1) % len(PAGES)
        return self.page


# --------------------------------------------------------------------------
# AI settings
# --------------------------------------------------------------------------

class Settings:
    """API credentials, stored beside the app's private data (never in git)."""

    FILENAME = "ai.json"

    def __init__(self, data_dir: str) -> None:
        self.path = os.path.join(data_dir, self.FILENAME)

    def load(self) -> AIConfig:
        return load_ai_config(self.path)

    def save(self, api_key: str, base: str = "", model: str = "") -> bool:
        cfg = AIConfig(
            api_key=(api_key or "").strip(),
            base=(base or "").strip() or AI_DEFAULT_BASE,
            model=(model or "").strip() or AI_DEFAULT_MODEL,
            source="file",
        )
        return save_ai_config(cfg, self.path)

    def clear(self) -> bool:
        return self.save("")

    def configured(self) -> bool:
        return bool(self.load().api_key)


# --------------------------------------------------------------------------
# session
# --------------------------------------------------------------------------

class Session:
    """Arithmetic state plus the visible scrollback."""

    def __init__(self, data_dir: str | None = None, lang: str = "zh") -> None:
        self.state = State()
        self.lines: list[Line] = []
        self.buffer = ""
        self.keypad = Keypad()
        self.settings = Settings(data_dir or os.path.expanduser("~"))
        self._rng = random.Random()
        self._last_quote = ""
        set_lang(lang)
        self.angle_updates = 0

    # -- language ---------------------------------------------------------
    def set_language(self, lang: str) -> None:
        set_lang(lang)

    @property
    def language(self) -> str:
        return engine.LANG

    # -- log --------------------------------------------------------------
    def log(self, style: str, text: str) -> Line:
        line = Line(style, text)
        self.lines.append(line)
        if len(self.lines) > MAX_LINES:
            del self.lines[: len(self.lines) - MAX_LINES]
        return line

    def clear_log(self) -> None:
        self.lines.clear()

    # -- editing ----------------------------------------------------------
    def insert(self, token: str) -> str:
        if token.startswith("\x01"):
            return self.command(token)
        self.buffer += token
        return self.buffer

    def backspace(self) -> str:
        if not self.buffer:
            return self.buffer
        for tok in TOKENS:
            if self.buffer.endswith(tok) and len(self.buffer) >= len(tok):
                self.buffer = self.buffer[: -len(tok)]
                return self.buffer
        self.buffer = self.buffer[:-1]
        return self.buffer

    def clear_entry(self) -> str:
        self.buffer = ""
        return self.buffer

    def set_buffer(self, text: str) -> str:
        self.buffer = text
        return self.buffer

    def command(self, token: str) -> str:
        if token == ACTION_CLEAR:
            return self.clear_entry()
        if token == ACTION_BACK:
            return self.backspace()
        if token == ACTION_SIGN:
            if self.buffer.startswith("-"):
                self.buffer = self.buffer[1:]
            else:
                self.buffer = "-" + self.buffer
            return self.buffer
        if token == ACTION_ANS:
            self.buffer += fmt_number(self.state.ans).replace(",", "")
            return self.buffer
        if token == ACTION_ANGLE:
            self.state.angle = "RAD" if self.state.angle == "DEG" else "DEG"
            self.angle_updates += 1
            return self.buffer
        if token == ACTION_MEM_ADD:
            current = self._current_value()
            if current is not None:
                base = self.state.memory or 0.0
                self.state.memory = base + current
                self.log("info", f"M+  {fmt_number(self.state.memory)}")
            return self.buffer
        if token == ACTION_MEM_SUB:
            current = self._current_value()
            if current is not None:
                base = self.state.memory or 0.0
                self.state.memory = base - current
                self.log("info", f"M−  {fmt_number(self.state.memory)}")
            return self.buffer
        if token == ACTION_MEM_READ:
            if self.state.memory is None:
                self.log("info", t("记忆区为空"))
            else:
                self.buffer += fmt_number(self.state.memory).replace(",", "")
            return self.buffer
        if token == ACTION_MEM_CLEAR:
            self.state.memory = None
            self.log("info", t("记忆已清空"))
            return self.buffer
        if token == ACTION_PAGE:
            self.keypad.toggle()
            return self.buffer
        return self.buffer

    def _current_value(self) -> float | None:
        try:
            return float(calc(self.buffer, self.state)) if self.buffer.strip() else None
        except CalcError:
            return None

    # -- evaluation -------------------------------------------------------
    def preview(self) -> str:
        """Live result shown under the entry, or "" when it makes no sense yet."""
        raw = self.buffer.strip()
        if len(raw) < 2 or raw.startswith("?"):
            return ""
        try:
            return fmt_number(calc(raw, self.state))
        except CalcError:
            return ""
        except Exception:       # a half-typed expression must never raise
            return ""

    def submit(self) -> Outcome:
        raw = self.buffer.strip()
        self.buffer = ""
        if not raw:
            return Outcome("empty")
        if is_moss_trigger(raw):
            self.log("expr", raw)
            return Outcome("moss", raw=raw)
        if raw.startswith("?"):
            question = raw[1:].strip()
            self.log("expr", raw)
            if not question:
                self.log("sys", t("MOSS 在等你说点什么"))
                return Outcome("empty")
            return Outcome("ai", raw=question)

        self.log("expr", raw)
        try:
            value = calc(raw, self.state)
        except CalcError as err:
            self.state.last_ok = False
            self.log("error", str(err))
            return Outcome("error", text=str(err), raw=raw)

        text = fmt_number(value)
        self.state.ans = value
        self.state.last_raw = raw
        self.state.last_result = text
        self.state.last_ok = True
        self.log("result", text)
        return Outcome("value", text=text, raw=raw)

    # -- MOSS -------------------------------------------------------------
    def moss_plan(self):
        return make_moss_plan(self._rng)

    def moss_quote(self) -> str:
        pool = [q for q in MOSS_QUOTES if q != self._last_quote] or list(MOSS_QUOTES)
        pick = self._rng.choice(pool)
        self._last_quote = pick
        return t(pick)

    def moss_stages(self):
        return [(t(name), code) for name, code in MOSS_STAGES]

    # -- AI ---------------------------------------------------------------
    def ai_messages(self, question: str, history: list | None = None) -> list:
        system = engine.MOSS_AI_SYSTEM_EN if self.language == "en" else engine.MOSS_AI_SYSTEM
        messages = [{"role": "system", "content": system}]
        for item in (history or [])[-engine.AI_HISTORY_LIMIT:]:
            messages.append(item)
        messages.append({"role": "user", "content": question})
        return messages

    def ask(
        self,
        question: str,
        history: list | None = None,
        on_done: Callable[[bool, str], None] | None = None,
    ) -> threading.Thread:
        """Ask MOSS off the UI thread; ``on_done(ok, text)`` fires when ready."""
        messages = self.ai_messages(question, history)

        def worker() -> None:
            try:
                ok, text = ai_chat(messages)
            except Exception as err:            # a transport must never kill the app
                ok, text = False, str(err)[:160]
            if on_done is not None:
                on_done(ok, text)

        thread = threading.Thread(target=worker, name="nebula-ai", daemon=True)
        thread.start()
        return thread
