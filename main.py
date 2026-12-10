# -*- coding: utf-8 -*-
"""NEBULA CALC · touch build (Android + desktop preview).

Four skins, one engine.  The calculator kernel is imported straight from
``calculator.py`` so a result can never disagree with the terminal build; only
the body is rewritten for fingers.

    NEBULA_THEME=day python main.py
"""

from __future__ import annotations

import json
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

import calculator as engine
import mobile_theme as th
from mobile_core import (
    ACTION_ANGLE,
    ACTION_ANS,
    ACTION_BACK,
    ACTION_CLEAR,
    ACTION_EQUALS,
    ACTION_MEM_ADD,
    ACTION_MEM_CLEAR,
    ACTION_MEM_READ,
    ACTION_MEM_SUB,
    ACTION_PAGE,
    ACTION_SIGN,
    Session,
    VERSION,
)
from mobile_theme import LINE_STYLE, escape_markup, hex_of, line_markup, rgba

t = engine.t


def _is_android() -> bool:
    try:
        import android  # noqa: F401
        return True
    except Exception:
        return "ANDROID_ARGUMENT" in os.environ


ANDROID = _is_android()

# The 550W uplink keeps its own colours in every skin: stepping out of the
# calculator and into a dead terminal is the whole point of the easter egg.
MOSS_BG = (3, 13, 16)
MOSS_INK = (112, 255, 202)
MOSS_DIM = (48, 134, 112)

if ANDROID:
    # python-for-android ships no system CA bundle; without this every HTTPS
    # call to the model endpoint dies in certificate verification.
    try:
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        os.environ.setdefault("SSL_CERT_DIR", os.path.dirname(certifi.where()))
    except Exception:
        pass


# --------------------------------------------------------------------------
# textures
# --------------------------------------------------------------------------
# Every atmosphere (gradient, grid, scanlines, glass blobs) is one small
# texture stretched over the widget, built once and cached by its parameters.

_TEX: dict = {}


def _vgrad_texture(bottom, top, rows: int = 96) -> Texture:
    key = ("grad", tuple(bottom), tuple(top), rows)
    hit = _TEX.get(key)
    if hit is not None:
        return hit
    tex = Texture.create(size=(1, rows), colorfmt="rgba")
    buf = bytearray()
    for i in range(rows):
        col = th.mix(bottom, top, i / (rows - 1))
        buf += bytes((int(col[0]), int(col[1]), int(col[2]),
                      int(th.alpha_of(col) * 255)))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear"
    _TEX[key] = tex
    return tex


def _fade_texture(top_alpha: float, bottom_alpha: float = 0.0,
                  rows: int = 64) -> Texture:
    """White gradient used as a keycap highlight and as panel sheen."""
    key = ("fade", round(top_alpha, 3), round(bottom_alpha, 3), rows)
    hit = _TEX.get(key)
    if hit is not None:
        return hit
    tex = Texture.create(size=(1, rows), colorfmt="rgba")
    buf = bytearray()
    for i in range(rows):
        frac = i / (rows - 1)
        a = bottom_alpha + (top_alpha - bottom_alpha) * frac
        buf += bytes((255, 255, 255, int(max(0.0, min(1.0, a)) * 255)))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear"
    _TEX[key] = tex
    return tex


def _grid_texture(cell: int = 64, ink=(255, 255, 255), alpha: float = 0.05) -> Texture:
    key = ("grid", cell, tuple(ink), round(alpha, 3))
    hit = _TEX.get(key)
    if hit is not None:
        return hit
    tex = Texture.create(size=(cell, cell), colorfmt="rgba")
    buf = bytearray()
    a = int(alpha * 255)
    for y in range(cell):
        for x in range(cell):
            buf += bytes((ink[0], ink[1], ink[2], a if (x == 0 or y == 0) else 0))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.wrap = "repeat"
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    _TEX[key] = tex
    return tex


def _scan_texture(period: int = 6, alpha: float = 0.07) -> Texture:
    key = ("scan", period, round(alpha, 3))
    hit = _TEX.get(key)
    if hit is not None:
        return hit
    tex = Texture.create(size=(1, period), colorfmt="rgba")
    buf = bytearray()
    for y in range(period):
        a = int(alpha * 255) if y == 0 else 0
        buf += bytes((0, 0, 0, a))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.wrap = "repeat"
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    _TEX[key] = tex
    return tex


def _blob_texture(size: int = 160) -> Texture:
    """Radial falloff used for the frosted-glass light blooms."""
    key = ("blob", size)
    hit = _TEX.get(key)
    if hit is not None:
        return hit
    tex = Texture.create(size=(size, size), colorfmt="rgba")
    half = size / 2.0
    buf = bytearray()
    for y in range(size):
        for x in range(size):
            dx = (x - half) / half
            dy = (y - half) / half
            dist = (dx * dx + dy * dy) ** 0.5
            a = max(0.0, 1.0 - dist)
            buf += bytes((255, 255, 255, int(a * a * 255)))
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear"
    _TEX[key] = tex
    return tex


# --------------------------------------------------------------------------
# painting helpers
# --------------------------------------------------------------------------

def rounded_plate(widget, colour, radius, stroke=None, stroke_alpha=0.9,
                  sheen=0.0, alpha=1.0, glow=0.0):
    """Filled rounded rectangle behind ``widget``, kept in sync with its box.

    ``sheen`` adds a top-down white gradient inside the plate — one texture
    draw, which is what gives the keycaps a little dimension without paying
    for a real shadow on every one of twenty-five keys.

    ``glow`` paints two translucent rings just outside the plate; only the
    HUD skin uses it, and only on the keys that should read as lit.
    """
    ctx = {}
    with widget.canvas.before:
        if glow > 0:
            ctx["glow_c"] = Color(*rgba(colour, glow))
            ctx["glow"] = RoundedRectangle(radius=[radius + dp(5)])
            ctx["glow2_c"] = Color(*rgba(colour, glow * 1.6))
            ctx["glow2"] = RoundedRectangle(radius=[radius + dp(2)])
        ctx["fill_c"] = Color(*rgba(colour, alpha))
        ctx["fill"] = RoundedRectangle(radius=[radius])
        if sheen > 0:
            ctx["sheen_c"] = Color(1, 1, 1, 1)
            ctx["sheen"] = Rectangle(texture=_fade_texture(sheen))
        if stroke is not None:
            ctx["line_c"] = Color(*rgba(stroke, stroke_alpha))
            ctx["line"] = Line(width=dp(1))

    def _sync(*_):
        x, y = widget.pos
        w, h = widget.size
        if "glow" in ctx:
            ctx["glow"].pos = (x - dp(5), y - dp(5))
            ctx["glow"].size = (w + dp(10), h + dp(10))
            ctx["glow"].radius = [radius + dp(5)]
            ctx["glow2"].pos = (x - dp(2), y - dp(2))
            ctx["glow2"].size = (w + dp(4), h + dp(4))
            ctx["glow2"].radius = [radius + dp(2)]
        ctx["fill"].pos = (x, y)
        ctx["fill"].size = (w, h)
        ctx["fill"].radius = [radius]
        if "sheen" in ctx:
            ctx["sheen"].pos = (x, y)
            ctx["sheen"].size = (w, h)
        if "line" in ctx:
            ctx["line"].rounded_rectangle = (x, y, w, h, radius)

    widget.bind(pos=_sync, size=_sync)
    _sync()
    return ctx


def soft_shadow(widget, radius, offset=(0, -dp(3)), blur=dp(10), spread=-dp(2),
                colour=(0, 0, 0, 0.34)):
    """GPU box shadow; silently skipped on backends that cannot run it."""
    try:
        from kivy.graphics import BoxShadow
        shadow = BoxShadow(offset=offset, blur_radius=blur,
                           spread_radius=spread, border_radius=[radius],
                           color=colour)
        # Insert before the plate so the shadow sits under the panel, not on top.
        widget.canvas.before.insert(0, shadow)

        def _sync(*_):
            shadow.pos = widget.pos
            shadow.size = widget.size

        widget.bind(pos=_sync, size=_sync)
        _sync()
        return shadow
    except Exception:
        return None


class Backdrop(Widget):
    """Full-bleed skin background: gradient plus the skin's own atmosphere."""

    def __init__(self, tk: dict, **kw):
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("pos_hint", {"x": 0, "y": 0})
        super().__init__(**kw)
        self.tk = tk
        with self.canvas.before:
            self._grad_c = Color(1, 1, 1, 1)
            self._grad = Rectangle(texture=_vgrad_texture(tk["bg"], tk["bg2"]))
            self._blobs = []
            if tk.get("glass"):
                for rel_x, rel_y, rel_r, tint, a in (
                    (0.08, 0.95, 1.05, tk["accent"], 0.42),
                    (0.98, 0.60, 0.90, tk["accent2"], 0.38),
                    (0.44, 0.00, 0.80, tk["accent"], 0.22),
                ):
                    c = Color(*rgba(tint, a))
                    r = Rectangle(texture=_blob_texture())
                    self._blobs.append((c, r, rel_x, rel_y, rel_r))
            self._grid = None
            if tk.get("grid"):
                self._grid_c = Color(*rgba((255, 255, 255), 0.05))
                self._grid = Rectangle(texture=_grid_texture(alpha=0.055))
            self._scan = None
            if tk.get("scan"):
                self._scan_c = Color(1, 1, 1, 1)
                self._scan = Rectangle(texture=_scan_texture(alpha=0.16))
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size
        self._grad.pos = (x, y)
        self._grad.size = (w, h)
        for _c, rect, rel_x, rel_y, rel_r in self._blobs:
            side = max(w, h) * rel_r
            rect.pos = (x + w * rel_x - side / 2, y + h * rel_y - side / 2)
            rect.size = (side, side)
        if self._grid is not None:
            cell = dp(40)
            self._grid.pos = (x, y)
            self._grid.size = (w, h)
            self._grid.tex_coords = (0, 0, w / cell, 0, w / cell, h / cell, 0, h / cell)
        if self._scan is not None:
            period = dp(3)
            self._scan.pos = (x, y)
            self._scan.size = (w, h)
            self._scan.tex_coords = (0, 0, 1, 0, 1, h / period, 0, h / period)


# --------------------------------------------------------------------------
# keycap
# --------------------------------------------------------------------------

class Key(ButtonBehavior, Label):
    """One keycap: rounded plate, top sheen, brightens while held."""

    KINDS = {
        "num": ("key", "key_text"),
        "op": ("key_op", "key_op_text"),
        "fn": ("key_fn", "key_fn_text"),
        "eq": ("key_eq", "key_eq_text"),
        "toggle": ("key_op", "key_op_text"),
        "danger": ("key_fn", "red"),
    }

    def __init__(self, label: str, token: str, kind: str = "num", tk: dict | None = None,
                 ink=None, **kw):
        self.tk = tk or th.theme()
        tk = self.tk
        fill_key, ink_key = self.KINDS.get(kind, ("key", "key_text"))
        self._radius = dp(tk["radius"])
        self._fill = tk[fill_key]
        # ``ink`` lets one key stand apart (the 550W chip, a red close button)
        # without inventing a whole new kind for it.
        self._ink = ink if ink is not None else tk[ink_key]

        kw.setdefault("font_name", th.FONT_FAMILY_BOLD if kind in ("num", "eq") else th.FONT_FAMILY)
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("markup", False)
        kw.setdefault("color", rgba(self._ink))
        kw.setdefault("font_size", dp(26) if kind == "eq"
                      else (dp(21) if kind == "num" else dp(15)))
        kw.setdefault("size_hint", (1, 1))
        super().__init__(**kw)
        self.text = label
        self.token = token
        self.kind = kind

        self._ctx = rounded_plate(
            self, self._fill, self._radius,
            stroke=tk["stroke"], stroke_alpha=0.55 if tk["dark"] else 0.9,
            # A white sheen does nothing on a white keycap; light skins rely on
            # the hairline stroke and the shadow instead.
            sheen=0.05 if tk["dark"] else 0.0,
            glow=0.16 if (tk.get("glow") and kind == "eq") else 0.0,
        )
        self.bind(state=self._restyle)

    def _restyle(self, *_):
        held = self.state == "down"
        base = th.pressed(self._fill, self.tk["dark"]) if held else self._fill
        self._ctx["fill_c"].rgba = rgba(base)
        self.color = rgba(self._ink, 0.82 if held else 1.0)


class Hairline(Widget):
    def __init__(self, colour, alpha=1.0, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(1))
        super().__init__(**kw)
        with self.canvas:
            self._c = Color(*rgba(colour, alpha))
            self._r = Rectangle()
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size


# --------------------------------------------------------------------------
# scrollback
# --------------------------------------------------------------------------

class RowLabel(Label):
    """One scrollback row that grows to fit whatever the engine printed."""

    def __init__(self, style: str, text: str, tk: dict, **kw):
        _prefix, _colour, size = LINE_STYLE.get(style, ("", "text", 14))
        kw.setdefault("markup", True)
        kw.setdefault("size_hint_y", None)
        kw.setdefault("halign", "left")
        kw.setdefault("valign", "top")
        kw.setdefault("font_name", th.FONT_FAMILY_BOLD if style == "result" else th.FONT_FAMILY)
        kw.setdefault("font_size", dp(size))
        kw.setdefault("padding", (dp(20), dp(2), dp(20), dp(2)))
        kw.setdefault("height", dp(20))
        super().__init__(**kw)
        self._pad = kw["padding"][0] + kw["padding"][2]
        self.text = line_markup(style, text)
        self.bind(width=self._on_width, texture_size=self._on_texture)

    def _on_width(self, *_):
        width = max(dp(32), self.width - self._pad)
        if self.text_size[0] is None or abs(self.text_size[0] - width) > 0.5:
            self.text_size = (width, None)

    def _on_texture(self, *_):
        want = max(self.texture_size[1], dp(18))
        if abs(self.height - want) > 0.5:
            self.height = want


class TopVeil(Widget):
    """Soft edge at the top of the scrollback.

    The log is pinned to its tail, so the first visible row is always half
    scrolled out. Painting the page colour over the top few pixels turns that
    hard cut into a fade instead of a sliced line of glyphs.
    """

    def __init__(self, tk: dict, **kw):
        kw.setdefault("size_hint", (1, None))
        kw.setdefault("height", dp(30))
        kw.setdefault("pos_hint", {"top": 1})
        super().__init__(**kw)
        with self.canvas:
            self._c = Color(*rgba(tk["bg"], 1.0))
            self._r = Rectangle(texture=_fade_texture(1.0, 0.0))
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size


class LogView(FloatLayout):
    def __init__(self, tk: dict, **kw):
        kw.setdefault("size_hint_y", 1)
        super().__init__(**kw)
        self.tk = tk
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(2),
                                 bar_color=rgba(tk["stroke"], 0.7),
                                 bar_inactive_color=rgba(tk["stroke"], 0.25),
                                 size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.stack = BoxLayout(orientation="vertical", size_hint_y=None,
                               spacing=dp(1), padding=[0, dp(4), 0, dp(8)])
        self.stack.bind(minimum_height=self._sync_stack)
        self.scroll.add_widget(self.stack)
        self.add_widget(self.scroll)
        # Only needed once the tail is pinned and a row is sliced at the edge.
        self.veil = TopVeil(tk)
        self.veil.opacity = 0
        self.add_widget(self.veil)
        # When the keypad steps aside the log grows; it has to re-anchor.
        self.scroll.bind(height=self._repin)
        self._pin = None

    def _sync_stack(self, *_):
        self.stack.height = max(self.stack.minimum_height, dp(1))
        self._repin()

    def _repin(self, *_):
        if self._pin:
            return
        self._pin = Clock.schedule_once(self._pin_bottom, 0)

    def add(self, style: str, text: str) -> RowLabel:
        row = RowLabel(style, text, self.tk)
        self.stack.add_widget(row)
        while len(self.stack.children) > 260:
            self.stack.remove_widget(self.stack.children[-1])
        self._repin()
        return row

    def _pin_bottom(self, _dt):
        self._pin = None
        if self.scroll.height < dp(40):
            return
        # Short logs hug the top; once they overflow, follow the tail.
        overflow = self.stack.height > self.scroll.height + dp(2)
        self.scroll.scroll_y = 0 if overflow else 1
        self.veil.opacity = 1 if overflow else 0

    def clear(self):
        self.stack.clear_widgets()


# --------------------------------------------------------------------------
# result stage
# --------------------------------------------------------------------------

class Stage(BoxLayout):
    """The hero area: an editable entry line, and what it comes to.

    The entry line is a real ``TextInput`` — tapping it hands the work to the
    phone's own keyboard, which is what people expect on a touch screen: word
    suggestions, their layout, their input language. The in-app keypad stays
    as a fast path for arithmetic, and both write the same session buffer.
    """

    def __init__(self, tk: dict, on_focus=None, on_change=None, on_commit=None, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("size_hint_y", 1)
        kw.setdefault("padding", [dp(20), dp(14), dp(20), dp(12)])
        kw.setdefault("spacing", dp(2))
        super().__init__(**kw)
        self.tk = tk
        self._on_focus = on_focus
        self._on_change = on_change
        self._on_commit = on_commit
        self._syncing = False

        self.field = TextInput(
            text="", multiline=False, font_name=th.FONT_FAMILY,
            font_size=dp(17), write_tab=False,
            # A transparent plate: the panel behind it is the plate.
            background_color=(0, 0, 0, 0),
            foreground_color=rgba(tk["text"]),
            cursor_color=rgba(tk["accent"]),
            cursor_width=dp(2),
            selection_color=rgba(tk["accent"], 0.28),
            hint_text=t("输入表达式"),
            hint_text_color=rgba(tk["dim"]),
            padding=[dp(0), dp(7)],
            size_hint_y=None, height=dp(32),
            keyboard_suggestions=False,
        )
        self.field.bind(focus=self._focus_changed, text=self._text_changed,
                        on_text_validate=lambda *_: self._commit())

        self.result = Label(text="", markup=True, font_name=th.FONT_FAMILY_BOLD,
                            font_size=dp(38), color=rgba(tk["text"]),
                            halign="right", valign="middle", size_hint_y=None,
                            height=dp(58), shorten=True, shorten_from="left")
        self.result.bind(size=self._sync_text)
        self.result.text = f"[color={hex_of(tk['stroke'])}]0[/color]"

        self.add_widget(self.field)
        self.add_widget(self.result)
        # The stage is a panel, not floating text: it needs an edge to sit on.
        rounded_plate(self, tk["surface"], dp(tk["radius_card"]),
                      stroke=tk["stroke"], stroke_alpha=0.75,
                      sheen=0.03 if tk["dark"] else 0.0)
        if tk["shadow"]:
            soft_shadow(self, dp(tk["radius_card"]), offset=(0, -dp(4)), blur=dp(16))

    # -- callbacks --------------------------------------------------------
    def _sync_text(self, w, *_):
        w.text_size = (max(dp(24), w.width), w.height)

    def _focus_changed(self, _field, focused):
        if self._on_focus:
            self._on_focus(bool(focused))

    def _text_changed(self, _field, text):
        if self._syncing:
            return
        if self._on_change:
            self._on_change(text)

    def _commit(self):
        if self._on_commit:
            self._on_commit()

    def on_touch_down(self, touch):
        # Anywhere on the panel is a hit target, not just the 32px line.
        # touch.pos arrives in parent coordinates, which is what collide_point wants.
        if self.collide_point(*touch.pos):
            self.field.focus = True
        return super().on_touch_down(touch)

    # -- content ----------------------------------------------------------
    def set_text(self, buffer: str, preview: str, angle: str = "DEG"):
        self.set_buffer(buffer)
        self.set_result(preview, bool(buffer))

    def set_buffer(self, buffer: str):
        if self.field.text == buffer:
            return
        self._syncing = True
        self.field.text = buffer
        self.field.cursor = (len(buffer), 0)
        self._syncing = False

    def set_result(self, preview: str, has_buffer: bool):
        tk = self.tk
        if preview:
            self.result.text = (f"[color={hex_of(tk['accent'])}]"
                                f"{escape_markup(preview)}[/color]")
        elif has_buffer:
            self.result.text = f"[color={hex_of(tk['stroke'])}]···[/color]"
        else:
            self.result.text = f"[color={hex_of(tk['stroke'])}]0[/color]"

    def set_history(self, expr: str, result: str):
        """Keep the last answer on the big line while the entry is empty."""
        if not result:
            return
        self.result.text = f"[color={hex_of(self.tk['text'])}]{escape_markup(result)}[/color]"


# --------------------------------------------------------------------------
# 550W overlay
# --------------------------------------------------------------------------

class MossOverlay(FloatLayout):
    """The 550W uplink retold for touch: same script, typewriter reveal."""

    def __init__(self, session: Session, tk: dict, content_factory=None, **kw):
        kw.setdefault("opacity", 0)
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("pos_hint", {"x": 0, "y": 0})
        super().__init__(**kw)
        self.session = session
        self.tk = tk
        self.visible = False
        self._committed: list[list] = []
        self._current: list | None = None
        self._queue: list[tuple[str, str]] = []
        self._clock = None
        self._auto = None
        self._pending_index = None
        self._busy = False
        self.history: list = []

        with self.canvas.before:
            self._bgc = Color(*rgba(MOSS_BG))
            self._bg = Rectangle()
            self._scan_c = Color(1, 1, 1, 1)
            self._scan = Rectangle(texture=_scan_texture(alpha=0.22))
        self.bind(pos=self._paint, size=self._paint)

        column = BoxLayout(orientation="vertical",
                           padding=[dp(16), dp(8), dp(16), dp(12)], spacing=dp(8))

        head = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.title = Label(text="", markup=True, font_name=th.FONT_FAMILY_BOLD,
                           font_size=dp(18), halign="left", valign="middle", size_hint_x=1)
        self.title.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        close = Key("×", "close", "danger", tk=tk, size_hint=(None, 1), width=dp(40),
                    font_size=dp(16), color=rgba(tk["red"]))
        close.bind(on_release=lambda *_: self.dismiss())
        head.add_widget(self.title)
        head.add_widget(close)
        column.add_widget(head)
        column.add_widget(Hairline(MOSS_DIM, 0.55))

        self.scroll = ScrollView(do_scroll_x=False)
        self.body = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                          font_size=dp(14), color=rgba(MOSS_INK), line_height=1.35,
                          halign="left", valign="top", size_hint_y=None, height=dp(12),
                          padding=(dp(2), dp(8), dp(2), dp(8)))
        self.body.bind(width=self._fit_body, texture_size=self._stretch)
        self.scroll.add_widget(self.body)
        column.add_widget(self.scroll)

        self.foot = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                          font_size=dp(12), color=rgba(MOSS_DIM),
                          halign="left", valign="bottom", size_hint_y=None, height=dp(22))
        self.foot.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        column.add_widget(self.foot)

        self.composer = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8),
                                  opacity=0, disabled=True)
        self.field = TextInput(text="", multiline=False, font_name=th.FONT_FAMILY,
                               font_size=dp(15), write_tab=False,
                               background_color=rgba(MOSS_BG, 0),
                               foreground_color=rgba(MOSS_INK),
                               cursor_color=rgba(MOSS_INK),
                               hint_text=t("向 MOSS 提问…"),
                               hint_text_color=rgba(MOSS_DIM),
                               padding=[dp(14), dp(13)])
        self.field.bind(on_text_validate=lambda *_: self._send())
        send = Key(t("发送"), "send", "eq", tk=tk, size_hint=(None, 1), width=dp(68),
                   font_size=dp(13), color=rgba(tk["key_eq_text"]))
        send.bind(on_release=lambda *_: self._send())
        self.composer.add_widget(self.field)
        self.composer.add_widget(send)
        column.add_widget(self.composer)

        self.add_widget(column)
        rounded_plate(self.field, MOSS_INK, dp(10), stroke=MOSS_DIM, stroke_alpha=0.6)

        if content_factory:
            content_factory(self)

    # -- paint / layout ---------------------------------------------------
    def _paint(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._scan.pos = self.pos
        self._scan.size = self.size
        period = dp(3)
        self._scan.tex_coords = (0, 0, 1, 0, 1, self.height / period, 0, self.height / period)

    def _fit_body(self, *_):
        width = max(dp(40), self.body.width - dp(4))
        current = self.body.text_size[0]
        if current is None or abs(current - width) > 0.5:
            self.body.text_size = (width, None)

    def _stretch(self, *_):
        want = max(self.body.texture_size[1], dp(12))
        if abs(self.body.height - want) > 0.5:
            self.body.height = want
        self._pin(None)

    def on_touch_down(self, touch):
        if not self.visible:
            return False
        super().on_touch_down(touch)
        return True

    # -- lifecycle --------------------------------------------------------
    def open(self):
        self.visible = True
        self.opacity = 1
        self.disabled = False
        self._queue.clear()
        self._committed.clear()
        self._current = None
        self._busy = False
        self._pending_index = None
        self.body.text = ""
        self.foot.text = ""
        self.title.text = th.accent_markup("MOSS // 550W")
        self.composer.opacity = 0
        self.composer.disabled = True
        self.field.text = ""

    def dismiss(self):
        self.visible = False
        self.opacity = 0
        self.disabled = True
        self._stop_clock()
        if self._auto:
            self._auto.cancel()
            self._auto = None

    def _stop_clock(self):
        if self._clock:
            self._clock.cancel()
            self._clock = None

    # -- script -----------------------------------------------------------
    def _say(self, colour: str, text: str):
        self._queue.append((colour, text))

    def run_script(self):
        plan = self.session.moss_plan()
        self._say("green", f"[SYS] LINK REQUEST  →  {engine.MOSS_TRIGGER.upper()}")
        self._say("dim", "")
        for name, code in self.session.moss_stages():
            self._say("moss", f"  {code:<6} {name} .......... OK")
        self._say("dim", "")
        if plan.denied:
            self._say("red", f"[SYS] ACCESS DENIED · {plan.reason}")
            self._say("dim", t("握手被权限矩阵拒绝，稍后可再次连接。"))
            self._auto = Clock.schedule_once(lambda *_: self.dismiss(), 4.5)
        else:
            self._say("green", "[SYS] UPLINK ESTABLISHED · 550W ONLINE")
            self._say("dim", f"  NODE {plan.node} · CIPHER {plan.cipher}")
            self._say("dim", f"  SESSION {plan.session}")
            self._say("dim", "")
            self._say("quote", f"“{self.session.moss_quote()}”")
        self._start_clock()

    def _start_clock(self):
        self._stop_clock()
        self._clock = Clock.schedule_interval(self._tick, 1 / 60.0)

    def _tick(self, _dt):
        if self._current is None:
            if not self._queue:
                self._stop_clock()
                self._finish()
                return
            colour, text = self._queue.pop(0)
            self._current = [colour, text, 0]

        colour, text, shown = self._current
        step = max(1, len(text) // 16 + 1)
        shown = min(len(text), shown + step)
        if shown >= len(text):
            self._committed.append([colour, text])
            self._current = None
        else:
            self._current = [colour, text, shown]
        self._render()

    def _ink(self, colour: str) -> str:
        table = {
            "green": MOSS_INK,
            "moss": MOSS_INK,
            "red": self.tk["red"],
            "dim": MOSS_DIM,
            "quote": (168, 232, 214),
            "violet": (176, 208, 255),
        }
        return hex_of(table.get(colour, MOSS_INK))

    def _render(self):
        rows = []
        for colour, text in self._committed:
            rows.append(f"[color={self._ink(colour)}]{escape_markup(text)}[/color]")
        if self._current:
            colour, text, shown = self._current
            rows.append(f"[color={self._ink(colour)}]{escape_markup(text[:shown])}[/color]")
        self.body.text = "\n".join(rows)
        Clock.schedule_once(self._pin, 0)

    def _pin(self, _dt):
        if self.body.height <= self.scroll.height + dp(2):
            self.scroll.scroll_y = 1
        else:
            self.scroll.scroll_y = 0

    def _finish(self):
        if self.session.settings.configured():
            self.composer.opacity = 1
            self.composer.disabled = False
        else:
            self.foot.text = escape_markup(t("未配置 AI 通道 · 返回后在设置里填入 key"))
            self.composer.opacity = 0
            self.composer.disabled = True

    # -- chat -------------------------------------------------------------
    def _say_now(self, colour: str, text: str):
        self._committed.append([colour, text])
        self._render()

    def _send(self):
        text = self.field.text.strip()
        if not text or self._busy:
            return
        self.field.text = ""
        self._busy = True
        self._say_now("quote", f"› {text}")
        self._say_now("dim", t("MOSS 正在推演…"))
        self._pending_index = len(self._committed) - 1

        def done(ok, answer):
            Clock.schedule_once(lambda *_: self.receive(ok, answer), 0)

        self.session.ask(text, self.history, done)

    def receive(self, ok: bool, answer: str):
        self._busy = False
        if self._pending_index is not None and 0 <= self._pending_index < len(self._committed):
            self._committed.pop(self._pending_index)
        self._pending_index = None
        colour = "violet" if ok else "red"
        if ok:
            self.history.append({"role": "assistant", "content": answer})
        self._queue.append((colour, answer))
        self._current = None
        self._start_clock()

    def ask_direct(self, question: str):
        """Entry point for `?question` typed on the calculator keypad."""
        self._say_now("quote", f"› {question}")
        self._say_now("dim", t("MOSS 正在推演…"))
        self._pending_index = len(self._committed) - 1
        self._busy = True
        self.history.append({"role": "user", "content": question})

        def done(ok, answer):
            Clock.schedule_once(lambda *_: self.receive(ok, answer), 0)

        self.session.ask(question, self.history[:-1], done)


# --------------------------------------------------------------------------
# settings overlay
# --------------------------------------------------------------------------

class Field(BoxLayout):
    """Rounded input well: the TextInput itself is transparent."""

    def __init__(self, tk: dict, hint: str, password: bool = False, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(46))
        super().__init__(**kw)
        self.tk = tk
        self.input = TextInput(text="", hint_text=hint, multiline=False, password=password,
                               font_name=th.FONT_FAMILY, font_size=dp(14), write_tab=False,
                               background_color=(0, 0, 0, 0), foreground_color=rgba(tk["text"]),
                               hint_text_color=rgba(tk["dim"]),
                               cursor_color=rgba(tk["accent"]),
                               padding=[dp(14), dp(13)])
        self.add_widget(self.input)
        rounded_plate(self, tk["surface_hi"], dp(12),
                      stroke=tk["stroke"], stroke_alpha=0.85)

    @property
    def text(self):
        return self.input.text

    @text.setter
    def text(self, value):
        self.input.text = value


class Dot(Widget):
    """A tiny colour chip; the swatches are read at a glance, not by name."""

    def __init__(self, colour, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(11), dp(11)))
        super().__init__(**kw)
        with self.canvas:
            self._c = Color(*rgba(colour))
            self._e = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def set_colour(self, colour):
        self._c.rgba = rgba(colour)

    def _sync(self, *_):
        self._e.pos = self.pos
        self._e.size = self.size


class StatusDot(ButtonBehavior, FloatLayout):
    """The AI-link lamp: a bare dot, no glyph, no keycap."""

    def __init__(self, tk: dict, **kw):
        kw.setdefault("size_hint", (None, 1))
        kw.setdefault("width", dp(34))
        super().__init__(**kw)
        self.tk = tk
        self.dot = Dot(tk["dim"], size_hint=(None, None), size=(dp(9), dp(9)),
                       pos_hint={"center_x": 0.5, "center_y": 0.5})
        self.add_widget(self.dot)

    def set_colour(self, colour):
        self.dot.set_colour(colour)


class ThemeSwatch(ButtonBehavior, BoxLayout):
    """One pickable skin: three colour dots and the name."""

    def __init__(self, name: str, active: bool, tk: dict, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("padding", [dp(13), dp(10), dp(13), dp(10)])
        kw.setdefault("spacing", dp(6))
        super().__init__(**kw)
        self.name = name
        self.tk = tk
        skin = th.theme(name)
        selected = name == active
        radius = dp(14)

        with self.canvas.before:
            self._fill_c = Color(*rgba(tk["surface_hi"]))
            self._fill = RoundedRectangle(radius=[radius])
            if tk["dark"]:
                self._sheen_c = Color(1, 1, 1, 1)
                self._sheen = Rectangle(texture=_fade_texture(0.05))
            self._line_c = Color(*rgba(tk["accent"] if selected else tk["stroke"],
                                       1.0 if selected else 0.6))
            self._line = Line(width=dp(2 if selected else 1))
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

        dots = BoxLayout(size_hint_y=None, height=dp(12), spacing=dp(5),
                         pos_hint={"x": 0})
        for colour in (skin["accent"], skin["accent2"], skin["key_eq"]):
            dots.add_widget(Dot(colour))
        self.add_widget(dots)

        cap = Label(text=skin["label"], font_name=th.FONT_FAMILY_BOLD, font_size=dp(12),
                    color=rgba(tk["accent"] if selected else tk["text"]),
                    halign="left", valign="bottom", size_hint_y=1)
        cap.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        self.add_widget(cap)

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size
        self._fill.pos = (x, y)
        self._fill.size = (w, h)
        self._fill.radius = [dp(14)]
        if hasattr(self, "_sheen"):
            self._sheen.pos = (x, y)
            self._sheen.size = (w, h)
        self._line.rounded_rectangle = (x, y, w, h, dp(14))


class SettingsOverlay(FloatLayout):
    def __init__(self, session: Session, on_language=None, on_theme=None,
                 tk: dict | None = None, **kw):
        kw.setdefault("opacity", 0)
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("pos_hint", {"x": 0, "y": 0})
        super().__init__(**kw)
        self.session = session
        self.tk = tk or th.theme()
        self._on_language = on_language
        self._on_theme = on_theme
        self.visible = False
        tk = self.tk

        with self.canvas.before:
            self._bgc = Color(*rgba(tk["bg"]))
            self._bg = Rectangle()
        self.bind(pos=self._paint, size=self._paint)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(2),
                            bar_color=rgba(tk["stroke"], 0.7))
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                        padding=[dp(18), dp(14), dp(18), dp(20)], spacing=dp(12))
        box.bind(minimum_height=box.setter("height"))

        head = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        cap = Label(text="", markup=True, font_name=th.FONT_FAMILY_BOLD, font_size=dp(21),
                    halign="left", valign="middle", size_hint_x=1, color=rgba(tk["text"]))
        cap.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        cap.text = escape_markup(t("设置"))
        close = Key("×", "close", "danger", tk=tk, size_hint=(None, 1), width=dp(40),
                    font_size=dp(16), color=rgba(tk["red"]))
        close.bind(on_release=lambda *_: self.dismiss())
        head.add_widget(cap)
        head.add_widget(close)
        box.add_widget(head)

        # -- appearance --------------------------------------------------
        box.add_widget(self._section(t("外观 · 主题")))
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(148))
        active = th.current_name()
        for name in th.theme_names():
            swatch = ThemeSwatch(name, active, tk)
            swatch.bind(on_release=lambda _w, n=name: self._set_theme(n))
            grid.add_widget(swatch)
        box.add_widget(grid)

        # -- language ----------------------------------------------------
        box.add_widget(self._section(t("语言")))
        lang = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self._lang_buttons = {}
        for code, label in (("zh", "中文"), ("en", "English")):
            btn = Key(label, code, "toggle", tk=tk, font_size=dp(14))
            btn.bind(on_release=lambda _w, c=code: self._set_lang(c))
            lang.add_widget(btn)
            self._lang_buttons[code] = btn
        box.add_widget(lang)

        # -- uplink ------------------------------------------------------
        box.add_widget(self._section(t("AI 通道 · MOSS UPLINK")))

        self.status = Label(text="", markup=True, font_name=th.FONT_FAMILY, font_size=dp(12),
                            color=rgba(tk["muted"]), halign="left", valign="middle",
                            size_hint_y=None, height=dp(22))
        self.status.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        box.add_widget(self.status)

        self.base = Field(tk, "https://api.deepseek.com/v1")
        self.model = Field(tk, "deepseek-chat")
        self.key = Field(tk, "sk-...", password=True)
        for label, widget in (("base · " + t("端点"), self.base),
                              ("model · " + t("模型"), self.model),
                              ("api key", self.key)):
            box.add_widget(self._caption(label))
            box.add_widget(widget)

        buttons = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        save = Key(t("保存并测试"), "save", "eq", tk=tk, font_size=dp(14))
        save.bind(on_release=lambda *_: self._save(test=True))
        only = Key(t("仅保存"), "save2", "fn", tk=tk, font_size=dp(14))
        only.bind(on_release=lambda *_: self._save(test=False))
        buttons.add_widget(save)
        buttons.add_widget(only)
        box.add_widget(buttons)

        self.hint = Label(
            text=escape_markup(
                t("key 只保存在本机应用私有目录，不进任何日志。\n"
                  "任意 OpenAI 兼容端点均可：改 base 与 model 即可。")),
            markup=True, font_name=th.FONT_FAMILY, font_size=dp(11),
            color=rgba(tk["dim"]), halign="left", valign="top",
            size_hint_y=None, height=dp(40), padding=(0, dp(6), 0, 0))
        self.hint.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        box.add_widget(self.hint)

        scroll.add_widget(box)
        self.add_widget(scroll)

    def _section(self, text: str) -> Label:
        tk = self.tk
        lbl = Label(text=escape_markup(text), markup=True, font_name=th.FONT_FAMILY_BOLD,
                    font_size=dp(12), color=rgba(tk["accent"]), halign="left",
                    valign="middle", size_hint_y=None, height=dp(26))
        lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        return lbl

    def _caption(self, text):
        tk = self.tk
        lbl = Label(text=escape_markup(text), font_name=th.FONT_FAMILY, font_size=dp(11),
                    color=rgba(tk["muted"]), halign="left", valign="middle",
                    size_hint_y=None, height=dp(18), markup=True)
        lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        return lbl

    def _paint(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def on_touch_down(self, touch):
        if not self.visible:
            return False
        super().on_touch_down(touch)
        return True

    def open(self):
        self.visible = True
        self.opacity = 1
        self.disabled = False
        cfg = self.session.settings.load()
        self.base.text = cfg.base
        self.model.text = cfg.model
        self.key.text = cfg.api_key
        self._paint_languages()
        self._refresh()

    def _paint_languages(self):
        active = self.session.language
        for code, btn in self._lang_buttons.items():
            on = code == active
            btn._fill = self.tk["accent"] if on else self.tk["key_fn"]
            btn._ink = self.tk["on_accent"] if on else self.tk["key_fn_text"]
            btn.color = rgba(btn._ink)
            btn._ctx["fill_c"].rgba = rgba(btn._fill)

    def dismiss(self):
        self.visible = False
        self.opacity = 0
        self.disabled = True

    def _refresh(self, note=None):
        cfg = self.session.settings.load()
        if cfg.api_key:
            head = tf_(t("已连接 · key {mask}"), mask=engine.mask_key(cfg.api_key))
            ink = hex_of(self.tk["green"])
        else:
            head = t("未配置 · 填入 key 后 550W 才能应答")
            ink = hex_of(self.tk["amber"])
        line = f"[color={ink}]{escape_markup(head)}[/color]"
        if note:
            line += "\n" + escape_markup(note)
        self.status.text = line

    def _save(self, test=False):
        if not self.session.settings.save(self.key.text, self.base.text, self.model.text):
            self._refresh(t("写入失败，检查存储权限"))
            return
        self._refresh(t("已保存") if not test else t("已保存 · 正在测试"))
        if not test:
            return
        if not self.key.text.strip():
            self._refresh(t("key 为空，测试已跳过"))
            return

        def done(okay, text):
            Clock.schedule_once(lambda *_: self._refresh(
                (t("测试通过") + " · " + text[:32]) if okay
                else (t("测试失败") + " · " + text[:90])), 0)

        self.session.ask("Reply with exactly: OK", None, done)

    def _set_lang(self, code):
        self.session.set_language(code)
        if self._on_language:
            self._on_language(code)

    def _set_theme(self, name):
        if self._on_theme:
            self._on_theme(name)


def tf_(template, **kwargs):
    try:
        return t(template).format(**kwargs)
    except (KeyError, IndexError):
        return t(template)


# --------------------------------------------------------------------------
# toast
# --------------------------------------------------------------------------

class Toast(Label):
    """Transient notice, pinned just above the keypad."""

    def __init__(self, tk: dict, **kw):
        kw.setdefault("font_name", th.FONT_FAMILY)
        kw.setdefault("font_size", dp(13))
        kw.setdefault("color", rgba(tk["green"]))
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("opacity", 0)
        kw.setdefault("markup", True)
        super().__init__(**kw)
        self.tk = tk
        self._event = None

    def show(self, text: str, seconds: float = 2.2, colour=None) -> None:
        self.text = escape_markup(text)
        self.color = rgba(colour or self.tk["green"])
        self.opacity = 1
        self.texture_update()
        self.size = (min(self.texture_size[0] + dp(4), Window.width - dp(48)), dp(22))
        if self._event:
            self._event.cancel()
        self._event = Clock.schedule_once(self._hide, seconds)

    def _hide(self, _dt):
        self.opacity = 0
        self._event = None


# --------------------------------------------------------------------------
# root
# --------------------------------------------------------------------------

TOPBAR_H = 52
STAGE_H = 126


class NebulaRoot(FloatLayout):
    def __init__(self, session: Session | None = None, shown: int = 0, **kw):
        super().__init__(**kw)
        self.app = App.get_running_app()
        self.tk = th.theme()
        self.session = session or Session(self.app.user_data_dir, self.app.language)
        self._shown = shown
        self._blink = True
        self._last_expr = ""
        self._last_result = ""
        self._keypad_shown = True
        self._keypad_height = 0
        self._blink_clock = Clock.schedule_interval(self._tick_blink, 0.55)
        self._build_ui()

    # -- construction ------------------------------------------------------
    def _build_ui(self):
        self.clear_widgets()
        tk = self.tk

        backdrop = Backdrop(tk)
        self.add_widget(backdrop)

        self.column = BoxLayout(orientation="vertical", size_hint=(1, 1))
        self.add_widget(self.column)

        self.column.add_widget(self._build_topbar())
        self.column.add_widget(Hairline(tk["stroke"], 0.55))

        self.log = LogView(tk)
        self.column.add_widget(self.log)

        stage_wrap = BoxLayout(size_hint_y=None, height=dp(STAGE_H),
                               padding=[dp(12), dp(6), dp(12), dp(8)])
        self.stage = Stage(tk, on_focus=self._on_stage_focus,
                           on_change=self._on_stage_text, on_commit=self.submit)
        stage_wrap.add_widget(self.stage)
        self.column.add_widget(stage_wrap)

        self.keypad = GridLayout(cols=5, spacing=dp(tk["gap"]),
                                 padding=[dp(12), dp(4), dp(12), dp(20)],
                                 size_hint_y=None)
        self.column.add_widget(self.keypad)

        self.overlay = FloatLayout(size_hint=(1, 1))
        self.moss = MossOverlay(self.session, tk)
        self.settings = SettingsOverlay(self.session, on_language=self._on_language,
                                        on_theme=self.apply_theme, tk=tk)
        self.toast = Toast(tk, pos_hint={"center_x": 0.5, "y": 0.30})
        self.overlay.add_widget(self.moss)
        self.overlay.add_widget(self.settings)
        self.overlay.add_widget(self.toast)
        self.add_widget(self.overlay)

        self._keys = []
        self._build_keys()
        self._render_all()
        self.refresh_entry()
        self.bind(size=self._fit_keypad)
        self._fit_keypad()

    def _build_topbar(self):
        tk = self.tk
        bar = BoxLayout(size_hint_y=None, height=dp(TOPBAR_H),
                        padding=[dp(20), dp(10), dp(14), dp(8)], spacing=dp(8))
        self.title = Label(text="", markup=True, font_name=th.FONT_FAMILY_BOLD,
                           font_size=dp(20), halign="left", valign="middle",
                           size_hint_x=1, color=rgba(tk["text"]))
        self.title.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        self.title.text = escape_markup("NEBULA") + "  " + \
            f"[color={hex_of(tk['dim'])}]{escape_markup('CALC')}[/color]"

        # A bare lamp reads better than a glyph inside a keycap.
        self.dot = StatusDot(tk)
        self.dot.bind(on_release=lambda *_: self.open_settings())

        moss_btn = Key("550W", "moss", "toggle", tk=tk, size_hint=(None, 1), width=dp(62),
                       font_size=dp(12), color=rgba(tk["accent"]))
        moss_btn.bind(on_release=lambda *_: self.open_moss())

        bar.add_widget(self.title)
        bar.add_widget(self.dot)
        bar.add_widget(moss_btn)
        return bar

    def _build_keys(self):
        self.keypad.clear_widgets()
        self._keys = []
        for row in self.session.keypad.rows:
            for label, token in row:
                if token == ACTION_ANGLE:
                    label = self.session.state.angle
                key = Key(label, token, self._kind_of(label, token), tk=self.tk)
                key.bind(on_release=lambda w, tok=token: self.press(tok))
                self.keypad.add_widget(key)
                self._keys.append(key)
        self._fit_keypad()

    def _kind_of(self, label, token):
        if token == ACTION_EQUALS:
            return "eq"
        if token in (ACTION_CLEAR, ACTION_BACK):
            return "fn"
        if token == ACTION_PAGE:
            return "toggle"
        if label in ("sin", "cos", "tan", "asin", "acos", "atan", "ln", "log",
                     "exp", "abs", "√", "x²", "1/x", "n!", "%", "DEG", "RAD",
                     "M+", "MR", "MC"):
            return "fn"
        return "num"

    def _fit_keypad(self, *_):
        if not self._keys:
            return
        gap = dp(self.tk["gap"])
        pad_v = dp(4) + dp(20)
        chrome = dp(TOPBAR_H) + dp(STAGE_H) + dp(1)
        room = max(dp(220), self.height - chrome)
        # The keypad owns a bit under half the screen; the rest breathes.
        budget = room * 0.56
        key_h = (budget - 4 * gap - pad_v) / 5.0
        key_h = max(dp(46), min(dp(66), key_h))
        self._keypad_height = 5 * key_h + 4 * gap + pad_v
        self.keypad.height = self._keypad_height if self._keypad_shown else 0
        for key in self._keys:
            if key.kind == "eq":
                key.font_size = dp(26)
            elif key.kind == "num":
                key.font_size = max(dp(16), key_h * 0.36)
            else:
                key.font_size = max(dp(12), key_h * 0.27)

    # -- caret ------------------------------------------------------------
    def _tick_blink(self, _dt):
        self._blink = not self._blink

    def refresh_entry(self):
        self.stage.set_text(self.session.buffer, self.session.preview(),
                            self.session.state.angle)

    # -- entry line -------------------------------------------------------
    def _on_stage_focus(self, focused):
        """The system keyboard and the keypad answer the same question.

        Both at once leaves almost nothing for the log, so the keypad steps
        aside while the phone's keyboard is up and comes back on blur.
        """
        self._keypad_shown = not focused
        self.keypad.opacity = 0 if focused else 1
        self.keypad.disabled = bool(focused)
        self.keypad.height = 0 if focused else self._keypad_height

    def _on_stage_text(self, text):
        # Typing on the system keyboard is literal: no word-wise backspace.
        self.session.set_buffer(text)
        self.stage.set_result(self.session.preview(), bool(text))

    def on_touch_down(self, touch):
        # Tapping outside the panel drops focus, which brings the keypad back.
        field = getattr(self.stage, "field", None)
        if field is not None and field.focus:
            inside = self.stage.collide_point(
                *self.stage.parent.to_widget(*touch.pos))
            if not inside:
                field.focus = False
        return super().on_touch_down(touch)

    # -- greeting ---------------------------------------------------------
    def _greet(self):
        self.session.log("sys", f"NEBULA CALC v{VERSION} · {t('移动终端')}")
        self.session.log("info", t("说 550w 连接 550W；说 ?问题 直接问 MOSS。"))
        self.session.log("info", t("点输入行调出系统键盘；下方键盘也可直接按。"))

    def _render_all(self):
        self.log.clear()
        for line in self.session.lines[:self._shown]:
            self.log.add(line.style, line.text)

    def _on_language(self, code):
        self.app.set_language(code)
        self.session.set_language(code)
        self._build_keys()
        self.refresh_entry()
        self.settings.open()

    # -- theme ------------------------------------------------------------
    def apply_theme(self, name: str):
        if name == th.current_name():
            return
        th.set_theme(name)
        self.app.save_theme(name)
        self.tk = th.theme()
        Window.clearcolor = rgba(self.tk["bg"])
        self._blink_clock.cancel()
        self._blink_clock = Clock.schedule_interval(self._tick_blink, 0.55)
        self._build_ui()
        self.open_settings()

    # -- actions ----------------------------------------------------------
    def press(self, token):
        if token == ACTION_EQUALS:
            self.submit()
            return
        self.session.insert(token)
        if token == ACTION_PAGE:
            self._build_keys()
        self.refresh_entry()

    def submit(self):
        buffer_before = self.session.buffer
        outcome = self.session.submit()
        self._render_new()
        self.refresh_entry()
        if outcome.kind == "result":
            self._last_expr = buffer_before
            self._last_result = outcome.text or ""
        elif not self.session.buffer:
            self.stage.set_history(self._last_expr, self._last_result)
        if outcome.opens_moss:
            self.open_moss()
        elif outcome.opens_ai:
            self.open_moss()
            self.moss.ask_direct(outcome.raw)

    def _render_new(self):
        for line in self.session.lines[self._shown:]:
            self.log.add(line.style, line.text)
            if line.style == "expr":
                self._last_expr = line.text
            elif line.style == "result":
                self._last_result = line.text
        self._shown = len(self.session.lines)

    # -- overlays ---------------------------------------------------------
    def open_moss(self):
        self.moss.open()
        self.moss.run_script()

    def open_settings(self):
        self.settings.open()

    def notify(self, text, colour=None):
        self.toast.show(text, colour=colour)

    def on_enter(self):
        cfg = self.session.settings.load()
        self.dot.set_colour(self.tk["green"] if cfg.api_key else self.tk["amber"])
        self._greet()
        self._render_new()
        if not cfg.api_key:
            self.session.log("info", t("AI 通道未配置 · 点右上 ● 填入 key 后可用 MOSS 对话。"))
            self._render_new()


# --------------------------------------------------------------------------
# app
# --------------------------------------------------------------------------

class NebulaApp(App):
    language = StringProperty("zh")
    skin = StringProperty(th.DEFAULT_THEME)

    def build(self):
        self.title = "NEBULA CALC"
        th.register_font()
        if not ANDROID and os.environ.get("NEBULA_PREVIEW"):
            from kivy.metrics import Metrics
            Window.size = (int(412 * Metrics.density), int(860 * Metrics.density))
        self._load_prefs()
        th.set_theme(self.skin)
        Window.clearcolor = rgba(th.theme()["bg"])
        Window.softinput_mode = "resize"
        Window.bind(on_keyboard=self._on_key)
        return NebulaRoot()

    def on_start(self):
        self.root.on_enter()

    # -- prefs ------------------------------------------------------------
    @property
    def prefs_path(self):
        return os.path.join(self.user_data_dir, "prefs.json")

    def _read_prefs(self) -> dict:
        try:
            with open(self.prefs_path, "r", encoding="utf-8") as handle:
                return json.load(handle) or {}
        except (OSError, ValueError):
            return {}

    def _write_prefs(self, **changes) -> None:
        data = self._read_prefs()
        data.update(changes)
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self.prefs_path, "w", encoding="utf-8") as handle:
                json.dump(data, handle)
        except OSError:
            pass

    def _load_prefs(self):
        data = self._read_prefs()
        self.language = str(data.get("lang") or "zh")
        env_skin = os.environ.get("NEBULA_THEME")
        skin = env_skin or str(data.get("theme") or th.DEFAULT_THEME)
        self.skin = skin if skin in th.THEMES else th.DEFAULT_THEME

    def set_language(self, code):
        self.language = code
        self._write_prefs(lang=code)

    def save_theme(self, name):
        self.skin = name
        self._write_prefs(theme=name)

    # -- android back -----------------------------------------------------
    def _on_key(self, window, key, *args):
        if key == 27:
            root = self.root
            field = getattr(getattr(root, "stage", None), "field", None)
            if field is not None and field.focus:
                field.focus = False
                return True
            if getattr(root, "moss", None) and root.moss.visible:
                root.moss.dismiss()
                return True
            if getattr(root, "settings", None) and root.settings.visible:
                root.settings.dismiss()
                return True
        return False


if __name__ == "__main__":
    NebulaApp().run()
