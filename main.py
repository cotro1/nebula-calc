# -*- coding: utf-8 -*-
"""NEBULA CALC · Android / desktop touch build.

Same engine as ``calculator.py``, same palette, different body: a terminal that
fits in a pocket.  Run ``python main.py`` on a desktop for a 412x860 preview.
"""

from __future__ import annotations

import json
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle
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
from mobile_theme import C, LINE_STYLE, escape_markup, hex_of, line_markup, rgba

t = engine.t


def _is_android() -> bool:
    try:
        import android  # noqa: F401
        return True
    except Exception:
        return "ANDROID_ARGUMENT" in os.environ


ANDROID = _is_android()
MOSS_BG = (3, 13, 16)
MOSS_GREEN = (110, 255, 200)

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
# primitives
# --------------------------------------------------------------------------

class Key(ButtonBehavior, Label):
    """A terminal key: rounded plate, brightens while held."""

    PLATE = {
        "num": C["key"],
        "op": C["key_op"],
        "fn": C["key_fn"],
        "eq": C["key_eq"],
        "toggle": (46, 32, 68),
        "danger": (58, 26, 32),
    }

    def __init__(self, label: str, token: str, kind: str = "num", **kw):
        kw.setdefault("font_name", th.FONT_FAMILY)
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("markup", False)
        kw.setdefault("color", rgba(C["text"]))
        kw.setdefault("font_size", dp(20) if kind in ("num", "eq") else dp(15))
        kw.setdefault("size_hint", (1, 1))
        super().__init__(**kw)
        self.token = token
        self.text = label
        self.kind = kind
        self._base = self.PLATE.get(kind, C["key"])
        with self.canvas.before:
            self._plate_color = Color(*rgba(self._base))
            self._plate = RoundedRectangle(radius=[dp(11)])
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self._redraw()

    def _redraw(self, *_):
        base = self._base
        if self.state == "down":
            base = tuple(min(255, int(c * 1.5) + 14) for c in base)
        self._plate_color.rgba = rgba(base)
        self._plate.pos = self.pos
        self._plate.size = self.size
        self._plate.radius = [dp(11)]


class RowLabel(Label):
    """One scrollback row that grows to fit whatever the engine printed."""

    def __init__(self, style: str, text: str, **kw):
        _prefix, _colour, size = LINE_STYLE.get(style, ("", "text", 14))
        kw.setdefault("markup", True)
        kw.setdefault("size_hint_y", None)
        kw.setdefault("halign", "left")
        kw.setdefault("valign", "top")
        kw.setdefault("font_name", th.FONT_FAMILY)
        kw.setdefault("font_size", dp(size))
        kw.setdefault("padding", (dp(16), dp(2), dp(16), dp(2)))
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


class Hairline(Widget):
    def __init__(self, colour=C["border"], alpha=1.0, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(1))
        super().__init__(**kw)
        with self.canvas:
            self._colour = Color(*rgba(colour, alpha))
            self._rect = Rectangle()
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class Toast(Label):
    """Transient notice, pinned just above the keypad."""

    def __init__(self, **kw):
        kw.setdefault("font_name", th.FONT_FAMILY)
        kw.setdefault("font_size", dp(13))
        kw.setdefault("color", rgba(C["green"]))
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("opacity", 0)
        kw.setdefault("markup", True)
        super().__init__(**kw)
        self._event = None
        self.bind(texture_size=self._resize)

    def _resize(self, *_):
        self.size = (min(self.texture_size[0] + dp(2), Window.width - dp(48)), dp(22))

    def show(self, text: str, seconds: float = 2.2, colour=None) -> None:
        self.text = escape_markup(text)
        self.color = rgba(colour or C["green"])
        self.opacity = 1
        self.pos_hint = {"center_x": 0.5, "y": 0.5}
        if self._event:
            self._event.cancel()
        self._event = Clock.schedule_once(self._hide, seconds)

    def _hide(self, _dt):
        self.opacity = 0
        self._event = None


# --------------------------------------------------------------------------
# scrollback
# --------------------------------------------------------------------------

class LogView(BoxLayout):
    def __init__(self, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("size_hint_y", 1)
        super().__init__(**kw)
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(2),
                                 bar_color=rgba(C["border"]),
                                 bar_inactive_color=rgba(C["border"]))
        self.stack = BoxLayout(orientation="vertical", size_hint_y=None,
                               spacing=dp(1), padding=[0, dp(6), 0, dp(6)])
        self.stack.bind(minimum_height=self._sync_stack)
        self.scroll.add_widget(self.stack)
        self.add_widget(self.scroll)
        self._pin = None

    def _sync_stack(self, *_):
        self.stack.height = max(self.stack.minimum_height, dp(1))
        self._repin()

    def _repin(self, *_):
        if self._pin:
            return
        self._pin = Clock.schedule_once(self._pin_bottom, 0)

    def add(self, style: str, text: str) -> RowLabel:
        row = RowLabel(style, text)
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
        if self.stack.height <= self.scroll.height + dp(2):
            self.scroll.scroll_y = 1
        else:
            self.scroll.scroll_y = 0

    def clear(self):
        self.stack.clear_widgets()


# --------------------------------------------------------------------------
# entry bar
# --------------------------------------------------------------------------

class EntryBar(BoxLayout):
    def __init__(self, on_tap=None, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(78))
        super().__init__(**kw)
        self._on_tap = on_tap

        self.preview = self._line(dp(20), dp(14), C["dim"], "right")
        self.expr = self._line(dp(36), dp(22), C["text"], "right")
        self.add_widget(self.preview)
        self.add_widget(self.expr)
        self.preview.bind(width=self._sync_preview, height=self._sync_preview)
        self.expr.bind(width=self._sync_expr, height=self._sync_expr)

    def _line(self, height, size, colour, align):
        lbl = Label(text="", font_name=th.FONT_FAMILY, font_size=size,
                    color=rgba(colour), halign=align, valign="middle",
                    size_hint_y=None, height=height, markup=True,
                    padding=(dp(18), 0, dp(18), 0))
        lbl.shorten = True
        lbl.shorten_from = "left"
        return lbl

    def _sync_preview(self, w, *_):
        w.text_size = (max(dp(20), w.width - dp(36)), w.height)

    def _sync_expr(self, w, *_):
        w.text_size = (max(dp(20), w.width - dp(36)), w.height)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._on_tap:
            self._on_tap()
            return True
        return super().on_touch_down(touch)

    def set_text(self, buffer: str, preview: str, blink: bool = True, angle: str = "DEG"):
        caret = f"[color={hex_of(C['accent'])}]|[/color]" if blink else ""
        if buffer:
            self.expr.text = escape_markup(buffer) + caret
        else:
            self.expr.text = f"[color={hex_of(C['dim'])}]{escape_markup(t('输入表达式 · 点此打字'))}[/color]{caret}"
        if preview:
            self.preview.text = f"[color={hex_of(C['violet'])}]= {escape_markup(preview)}[/color]"
        elif not buffer:
            self.preview.text = f"[color={hex_of(C['dim'])}]{angle}[/color]"
        else:
            self.preview.text = ""


# --------------------------------------------------------------------------
# 550W overlay
# --------------------------------------------------------------------------

class MossOverlay(FloatLayout):
    """The 550W uplink retold for touch: same script, typewriter reveal."""

    def __init__(self, session: Session, content_factory=None, **kw):
        kw.setdefault("opacity", 0)
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("pos_hint", {"x": 0, "y": 0})
        super().__init__(**kw)
        self.session = session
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
        self.bind(pos=self._paint, size=self._paint)

        column = BoxLayout(orientation="vertical",
                           padding=[dp(16), dp(6), dp(16), dp(10)], spacing=dp(6))

        head = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        self.title = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                           font_size=dp(17), halign="left", valign="middle", size_hint_x=1)
        self.title.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        close = Key("×", "close", "danger", size_hint=(None, 1), width=dp(38),
                    font_size=dp(15), color=rgba(C["red"]))
        close.bind(on_release=lambda *_: self.dismiss())
        head.add_widget(self.title)
        head.add_widget(close)
        column.add_widget(head)
        column.add_widget(Hairline(MOSS_GREEN, 0.22))

        self.scroll = ScrollView(do_scroll_x=False)
        self.body = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                          font_size=dp(14), color=rgba(MOSS_GREEN),
                          halign="left", valign="top", size_hint_y=None, height=dp(12),
                          padding=(dp(2), dp(6), dp(2), dp(6)))
        self.body.bind(width=self._fit_body, texture_size=self._stretch)
        self.scroll.add_widget(self.body)
        column.add_widget(self.scroll)

        self.foot = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                          font_size=dp(12), color=rgba(C["dim"]),
                          halign="left", valign="bottom", size_hint_y=None, height=dp(20))
        self.foot.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        column.add_widget(self.foot)

        self.composer = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8),
                                  opacity=0, disabled=True)
        self.field = TextInput(text="", multiline=False, font_name=th.FONT_FAMILY,
                               font_size=dp(15), write_tab=False,
                               background_color=rgba(C["panel_hi"]),
                               foreground_color=rgba(C["text"]),
                               cursor_color=rgba(MOSS_GREEN),
                               hint_text=t("向 MOSS 提问…"),
                               padding=[dp(10), dp(10)])
        self.field.bind(on_text_validate=lambda *_: self._send())
        send = Key(t("发送"), "send", "eq", size_hint=(None, 1), width=dp(64),
                   font_size=dp(13), color=rgba(C["text"]))
        send.bind(on_release=lambda *_: self._send())
        self.composer.add_widget(self.field)
        self.composer.add_widget(send)
        column.add_widget(self.composer)

        self.add_widget(column)

        if content_factory:
            content_factory(self)

    # -- paint / layout ---------------------------------------------------
    def _paint(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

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
        self.title.text = th.gradient_markup("MOSS // 550W")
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

    def _render(self):
        rows = []
        for colour, text in self._committed:
            rows.append(f"[color={hex_of(C.get(colour, C['text']))}]{escape_markup(text)}[/color]")
        if self._current:
            colour, text, shown = self._current
            rows.append(f"[color={hex_of(C.get(colour, C['text']))}]"
                        f"{escape_markup(text[:shown])}[/color]")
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
            self.foot.text = escape_markup(t("轻触 ✕ 退出 · 说 550w 可再次连接"))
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

class SettingsOverlay(FloatLayout):
    def __init__(self, session: Session, on_language=None, **kw):
        kw.setdefault("opacity", 0)
        kw.setdefault("size_hint", (1, 1))
        kw.setdefault("pos_hint", {"x": 0, "y": 0})
        super().__init__(**kw)
        self.session = session
        self._on_language = on_language
        self.visible = False

        with self.canvas.before:
            self._bgc = Color(*rgba(C["bg"]))
            self._bg = Rectangle()
        self.bind(pos=self._paint, size=self._paint)

        box = BoxLayout(orientation="vertical", padding=dp(18), spacing=dp(9))

        head = BoxLayout(size_hint_y=None, height=dp(34))
        cap = Label(text="", markup=True, font_name=th.FONT_FAMILY, font_size=dp(19),
                    halign="left", valign="middle", size_hint_x=1)
        cap.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        cap.text = f"[color={hex_of(C['accent'])}]{escape_markup('AI 通道 · MOSS UPLINK')}[/color]"
        close = Key("×", "close", "danger", size_hint=(None, 1), width=dp(38),
                    font_size=dp(15), color=rgba(C["red"]))
        close.bind(on_release=lambda *_: self.dismiss())
        head.add_widget(cap)
        head.add_widget(close)
        box.add_widget(head)
        box.add_widget(Hairline())

        self.status = Label(text="", markup=True, font_name=th.FONT_FAMILY, font_size=dp(12),
                            color=rgba(C["muted"]), halign="left", valign="top",
                            size_hint_y=None, height=dp(34))
        self.status.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))

        self.base = self._field("https://api.deepseek.com/v1")
        self.model = self._field("deepseek-chat")
        self.key = self._field("sk-...", password=True)

        for label, widget in (("base · 端点", self.base),
                              ("model · 模型", self.model),
                              ("api key", self.key)):
            box.add_widget(self._caption(label))
            box.add_widget(widget)

        box.add_widget(self.status)

        buttons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        save = Key(t("保存并测试"), "save", "eq", font_size=dp(13))
        save.bind(on_release=lambda *_: self._save(test=True))
        only = Key(t("仅保存"), "save2", "fn", font_size=dp(13))
        only.bind(on_release=lambda *_: self._save(test=False))
        buttons.add_widget(save)
        buttons.add_widget(only)
        box.add_widget(buttons)

        lang = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self._lang_buttons = {}
        for code, label in (("zh", "中文"), ("en", "English")):
            btn = Key(label, code, "toggle", font_size=dp(13))
            btn.bind(on_release=lambda _w, c=code: self._set_lang(c))
            lang.add_widget(btn)
            self._lang_buttons[code] = btn
        box.add_widget(lang)

        self.hint = Label(text="", markup=True, font_name=th.FONT_FAMILY, font_size=dp(11),
                          color=rgba(C["dim"]), halign="left", valign="top",
                          size_hint_y=None, height=dp(48), padding=(0, dp(10), 0, 0))
        self.hint.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        self.hint.text = escape_markup(
            t("key 只保存在本机应用私有目录，不进任何日志。\n"
              "任意 OpenAI 兼容端点均可：改 base 与 model 即可。"))
        box.add_widget(self.hint)
        box.add_widget(Widget())
        self.add_widget(box)

    def _paint(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _caption(self, text):
        lbl = Label(text=escape_markup(text), font_name=th.FONT_FAMILY, font_size=dp(11),
                    color=rgba(C["muted"]), halign="left", valign="middle",
                    size_hint_y=None, height=dp(16), markup=True)
        lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        return lbl

    def _field(self, hint, password=False):
        return TextInput(text="", hint_text=hint, multiline=False, password=password,
                         font_name=th.FONT_FAMILY, font_size=dp(14), write_tab=False,
                         background_color=rgba(C["panel_hi"]),
                         foreground_color=rgba(C["text"]),
                         hint_text_color=rgba(C["dim"]),
                         cursor_color=rgba(C["accent"]),
                         size_hint_y=None, height=dp(40),
                         padding=[dp(10), dp(9)])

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
            btn.color = rgba(C["accent"] if on else C["muted"])
            btn._base = (54, 40, 82) if on else (46, 32, 68)
            btn._redraw()

    def dismiss(self):
        self.visible = False
        self.opacity = 0
        self.disabled = True

    def _refresh(self, note=None):
        cfg = self.session.settings.load()
        if cfg.api_key:
            head = tf_("已连接 · key {mask}", mask=engine.mask_key(cfg.api_key))
            ink = hex_of(C["green"])
        else:
            head = t("未配置 · 填入 key 后 550W 才能应答")
            ink = hex_of(C["amber"])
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
        self.open()


def tf_(template, **kwargs):
    try:
        return t(template).format(**kwargs)
    except (KeyError, IndexError):
        return t(template)


# --------------------------------------------------------------------------
# text dialog
# --------------------------------------------------------------------------

class TextDialog(FloatLayout):
    """Free-form typing surface; disappears once committed."""

    def __init__(self, root, **kw):
        super().__init__(**kw)
        self.root = root
        with self.canvas.before:
            self._scrim = Color(*rgba((0, 0, 0), 0.74))
            self._rect = Rectangle()
        self.bind(pos=self._paint, size=self._paint)

        card = BoxLayout(orientation="vertical", size_hint=(0.92, None), height=dp(146),
                         pos_hint={"center_x": 0.5, "center_y": 0.52},
                         padding=dp(14), spacing=dp(10))
        with card.canvas.before:
            self._card_color = Color(*rgba(C["panel"]))
            self._card = RoundedRectangle(radius=[dp(14)])
        card.bind(pos=self._paint_card, size=self._paint_card)

        self.field = TextInput(text=root.session.buffer, multiline=False,
                               font_name=th.FONT_FAMILY, font_size=dp(17),
                               background_color=rgba(C["panel_hi"]),
                               foreground_color=rgba(C["text"]),
                               cursor_color=rgba(C["accent"]),
                               size_hint_y=None, height=dp(46),
                               padding=[dp(10), dp(12)])
        self.field.bind(on_text_validate=lambda *_: self._commit())
        card.add_widget(self.field)

        row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        cancel = Key(t("取消"), "cancel", "fn", font_size=dp(13))
        cancel.bind(on_release=lambda *_: self.dismiss())
        ok = Key(t("确定"), "ok", "eq", font_size=dp(13))
        ok.bind(on_release=lambda *_: self._commit())
        row.add_widget(cancel)
        row.add_widget(ok)
        card.add_widget(row)

        self.card = card
        self.add_widget(card)

    def _paint(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def _paint_card(self, w, *_):
        self._card.pos = w.pos
        self._card.size = w.size

    def on_touch_down(self, touch):
        super().on_touch_down(touch)
        return True

    def open(self):
        Clock.schedule_once(lambda *_: setattr(self.field, "focus", True), 0.1)

    def _commit(self):
        self.root.session.set_buffer(self.field.text)
        self.root.refresh_entry()
        self.dismiss()

    def dismiss(self):
        if self.parent:
            self.parent.remove_widget(self)


# --------------------------------------------------------------------------
# root
# --------------------------------------------------------------------------

class NebulaRoot(FloatLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.app = App.get_running_app()
        self.session = Session(self.app.user_data_dir, self.app.language)
        self._shown = 0
        self._blink = True

        self.column = BoxLayout(orientation="vertical", size_hint=(1, 1))
        self.add_widget(self.column)

        self.topbar = self._build_topbar()
        self.column.add_widget(self.topbar)
        self.column.add_widget(Hairline())

        self.log = LogView()
        self.column.add_widget(self.log)

        self.column.add_widget(Hairline(C["border"], 0.7))
        self.entry = EntryBar(on_tap=self.open_text_dialog)
        self.column.add_widget(self.entry)

        self.keypad = GridLayout(cols=5, spacing=dp(6),
                                 padding=[dp(8), dp(8), dp(8), dp(10)],
                                 size_hint_y=None)
        self.column.add_widget(self.keypad)

        self.overlay = FloatLayout(size_hint=(1, 1))
        self.moss = MossOverlay(self.session)
        self.settings = SettingsOverlay(self.session, on_language=self._on_language)
        self.toast = Toast(pos_hint={"center_x": 0.5, "y": 0.42})
        self.overlay.add_widget(self.moss)
        self.overlay.add_widget(self.settings)
        self.overlay.add_widget(self.toast)
        self.add_widget(self.overlay)

        self._keys = []
        self._build_keys()
        self._greet()
        self.refresh_entry()
        self.bind(size=self._fit_keypad)
        Clock.schedule_interval(self._tick_blink, 0.55)
        self._fit_keypad()

    # -- chrome -----------------------------------------------------------
    def _build_topbar(self):
        bar = BoxLayout(size_hint_y=None, height=dp(50),
                        padding=[dp(14), dp(6), dp(10), dp(6)], spacing=dp(6))
        self.title = Label(text="", markup=True, font_name=th.FONT_FAMILY,
                           font_size=dp(19), halign="left", valign="middle", size_hint_x=1)
        self.title.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        self.title.text = th.gradient_markup("NEBULA CALC")

        self.dot = Key("●", "settings", "fn", size_hint=(None, 1), width=dp(34),
                       font_size=dp(15), color=rgba(C["dim"]))
        self.dot.bind(on_release=lambda *_: self.open_settings())

        moss_btn = Key("550W", "moss", "toggle", size_hint=(None, 1), width=dp(58),
                       font_size=dp(12), color=rgba(MOSS_GREEN))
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
                key = Key(label, token, self._kind_of(label, token))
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
        chrome = dp(50) + dp(78) + dp(20)
        avail = max(dp(200), self.height - chrome)
        key_h = max(dp(38), min(dp(62), avail / 5.0 - dp(6)))
        self.keypad.height = 5 * key_h + 4 * dp(6) + dp(18)
        for key in self._keys:
            key.font_size = min(dp(20), key_h * 0.42)

    # -- caret ------------------------------------------------------------
    def _tick_blink(self, _dt):
        self._blink = not self._blink
        if not self.session.buffer:
            self.refresh_entry()

    def refresh_entry(self):
        self.entry.set_text(self.session.buffer, self.session.preview(),
                            self._blink, self.session.state.angle)

    # -- greeting ---------------------------------------------------------
    def _greet(self):
        self.session.log("sys", f"NEBULA CALC v{VERSION} · {t('移动终端')}")
        self.session.log("info", t("说 550w 连接 550W；说 ?问题 直接问 MOSS。"))
        self.session.log("info", t("点输入行可以用系统键盘打字。"))
        self._render_new()

    def _on_language(self, code):
        self.app.set_language(code)
        self.session.set_language(code)
        self._build_keys()
        self.refresh_entry()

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
        outcome = self.session.submit()
        self._render_new()
        self.refresh_entry()
        if outcome.opens_moss:
            self.open_moss()
        elif outcome.opens_ai:
            self.open_moss()
            self.moss.ask_direct(outcome.raw)

    def _render_new(self):
        for line in self.session.lines[self._shown:]:
            self.log.add(line.style, line.text)
        self._shown = len(self.session.lines)

    # -- overlays ---------------------------------------------------------
    def open_moss(self):
        self.moss.open()
        self.moss.run_script()

    def open_settings(self):
        self.settings.open()

    def open_text_dialog(self):
        dialog = TextDialog(self)
        self.overlay.add_widget(dialog)
        dialog.open()

    def notify(self, text, colour=None):
        self.toast.show(text, colour=colour)

    def on_enter(self):
        cfg = self.session.settings.load()
        self.dot.color = rgba(C["green"] if cfg.api_key else C["amber"])
        if not cfg.api_key:
            self.session.log("info", t("AI 通道未配置 · 点右上 ● 填入 key 后可用 MOSS 对话。"))
            self._render_new()


# --------------------------------------------------------------------------
# app
# --------------------------------------------------------------------------

class NebulaApp(App):
    language = StringProperty("zh")

    def build(self):
        self.title = "NEBULA CALC"
        th.register_font()
        if not ANDROID and os.environ.get("NEBULA_PREVIEW"):
            from kivy.metrics import Metrics
            Window.size = (int(412 * Metrics.density), int(860 * Metrics.density))
        Window.clearcolor = rgba(C["bg"])
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_key)
        self._load_prefs()
        return NebulaRoot()

    def on_start(self):
        self.root.on_enter()

    # -- prefs ------------------------------------------------------------
    @property
    def prefs_path(self):
        return os.path.join(self.user_data_dir, "prefs.json")

    def _load_prefs(self):
        try:
            with open(self.prefs_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            self.language = str(data.get("lang") or "zh")
        except (OSError, ValueError):
            self.language = "zh"

    def set_language(self, code):
        self.language = code
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self.prefs_path, "w", encoding="utf-8") as handle:
                json.dump({"lang": code}, handle)
        except OSError:
            pass

    # -- android back -----------------------------------------------------
    def _on_key(self, window, key, *args):
        if key == 27:
            root = self.root
            if getattr(root, "moss", None) and root.moss.visible:
                root.moss.dismiss()
                return True
            if getattr(root, "settings", None) and root.settings.visible:
                root.settings.dismiss()
                return True
        return False


if __name__ == "__main__":
    NebulaApp().run()
