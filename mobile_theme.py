# -*- coding: utf-8 -*-
"""NEBULA CALC · mobile palette and typography.

Kept separate from main.py so both the app and the tests can read the same
names without importing Kivy.
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------------
# colour
# --------------------------------------------------------------------------
# Same hues as the terminal build's C{} table, lifted a little for OLED black.

C = {
    "bg": (5, 7, 12),
    "panel": (10, 14, 22),
    "panel_hi": (16, 22, 34),
    "border": (36, 46, 64),
    "text": (226, 232, 240),
    "muted": (119, 137, 160),
    "dim": (74, 88, 106),
    "accent": (56, 189, 248),
    "violet": (167, 139, 250),
    "pink": (244, 114, 182),
    "green": (74, 222, 128),
    "amber": (251, 191, 36),
    "red": (248, 113, 113),
    "gold": (250, 204, 21),
    "key": (17, 23, 35),
    "key_op": (23, 34, 52),
    "key_fn": (26, 33, 46),
    "key_eq": (13, 92, 128),
}

GRAD_STOPS = [
    (56, 189, 248),
    (129, 140, 248),
    (192, 132, 252),
    (244, 114, 182),
]


def rgba(rgb, alpha: float = 1.0):
    """(r, g, b) 0-255 -> Kivy's 0-1 tuple."""
    return (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, alpha)


def hex_of(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(c) for c in rgb)


def sample_gradient(t: float):
    """Position 0..1 across GRAD_STOPS, wrapping."""
    t %= 1.0
    pos = t * (len(GRAD_STOPS) - 1)
    idx = int(pos)
    if idx >= len(GRAD_STOPS) - 1:
        return GRAD_STOPS[-1]
    frac = pos - idx
    a, b = GRAD_STOPS[idx], GRAD_STOPS[idx + 1]
    return tuple(round(a[i] + (b[i] - a[i]) * frac) for i in range(3))


def gradient_markup(text: str, phase: float = 0.0) -> str:
    """Per-character colour ramp, as a Kivy markup string."""
    if not text:
        return ""
    span = max(1, len(text) - 1)
    out = []
    for i, ch in enumerate(text):
        out.append(f"[color={hex_of(sample_gradient(i / span + phase))}]{ch}[/color]")
    return "".join(out)


# --------------------------------------------------------------------------
# log line styling
# --------------------------------------------------------------------------
# prefix + colour per log style; font size in dp is returned separately so the
# result line can sit visibly above the working lines.

LINE_STYLE = {
    "expr":    ("› ", "muted", 15),
    "result":  ("= ", "accent", 21),
    "error":   ("× ", "red", 14),
    "info":    ("· ", "dim", 13),
    "sys":     ("", "green", 13),
    "moss":    ("", "green", 14),
    "ai":      ("", "violet", 14),
    "quote":   ("", "muted", 13),
}


def escape_markup(text: str) -> str:
    """Kivy reads [b]...[/b]; user text must not smuggle tags in.

    ``&`` is replaced first, otherwise the entities introduced by the next two
    replacements would themselves be rewritten into ``&amp;bl;``.
    """
    return (text.replace("&", "&amp;").replace("[", "&bl;").replace("]", "&br;"))


def line_markup(style: str, text: str) -> str:
    prefix, colour, _size = LINE_STYLE.get(style, ("", "text", 14))
    body = escape_markup(text)
    ink = hex_of(C.get(colour, C["text"]))
    if prefix:
        return f"[color={ink}]{escape_markup(prefix)}{body}[/color]"
    return f"[color={ink}]{body}[/color]"


CV_HINT_IDLE = "550W · MOSS · ?问题 · AI 设置"


# --------------------------------------------------------------------------
# fonts
# --------------------------------------------------------------------------

FONT_FAMILY = "Nebula"


def font_path(base_dir: str | None = None) -> str:
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", "fonts", "NebulaSans.otf")


def register_font(base_dir: str | None = None) -> bool:
    """Register the bundled CJK face; False means the caller must fall back."""
    from kivy.core.text import LabelBase

    path = font_path(base_dir)
    if not os.path.exists(path):
        return False
    LabelBase.register(name=FONT_FAMILY, fn_regular=path, fn_bold=path)
    return True
