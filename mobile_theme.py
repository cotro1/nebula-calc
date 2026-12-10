# -*- coding: utf-8 -*-
"""NEBULA CALC · mobile theme system.

Four complete skins, switched at runtime from the settings sheet:

    nebula  modern minimal dark   — soft plates, one confident blue
    hud     sci-fi instrument     — grid, glow, hairline strokes
    frost   frosted glass         — translucent layers, big radii
    day     light minimal         — paper white, ink black

Everything the UI paints goes through a theme token, so a new skin is a dict,
not a fork.  This module stays free of Kivy imports: the tests read it and the
build pipeline must not need a display.
"""

from __future__ import annotations

import os

THEME_ORDER = ("nebula", "hud", "frost", "day")

DEFAULT_THEME = "nebula"

# --------------------------------------------------------------------------
# the four skins
# --------------------------------------------------------------------------
# Geometry keys:      radius / radius_card / gap
# Surface keys:       bg / bg2 / surface / surface_hi / stroke
# Ink keys:           text / muted / dim
# Accent keys:        accent / accent2 / on_accent
# Keycap keys:        key* / key_op* / key_fn* / key_eq*
# Signal keys:        green / amber / red / violet
# Flags:              dark / shadow / glow / grid / scan / glass

THEMES = {
    # ---------------------------------------------------------------- nebula
    "nebula": {
        "label": "NEBULA",
        "note": "现代极简",
        "dark": True,
        "bg": (9, 11, 17),
        "bg2": (19, 24, 36),
        "surface": (23, 28, 41),
        "surface_hi": (32, 39, 56),
        "stroke": (45, 55, 76),
        "text": (238, 242, 250),
        "muted": (146, 158, 180),
        "dim": (86, 97, 118),
        "accent": (94, 168, 255),
        "accent2": (168, 148, 255),
        "on_accent": (6, 16, 32),
        "key": (28, 34, 48),
        "key_text": (238, 243, 252),
        "key_op": (40, 50, 72),
        "key_op_text": (132, 200, 255),
        "key_fn": (22, 27, 39),
        "key_fn_text": (146, 160, 184),
        "key_eq": (94, 168, 255),
        "key_eq_text": (8, 20, 38),
        "green": (86, 220, 140),
        "amber": (250, 190, 70),
        "red": (250, 120, 126),
        "violet": (168, 148, 255),
        "radius": 18,
        "radius_card": 22,
        "gap": 9,
        "shadow": True,
        "glow": False,
        "grid": False,
        "scan": False,
        "glass": False,
    },
    # ------------------------------------------------------------------- hud
    "hud": {
        "label": "HUD",
        "note": "科幻仪表",
        "dark": True,
        "bg": (2, 7, 9),
        "bg2": (5, 20, 25),
        "surface": (6, 22, 27),
        "surface_hi": (9, 32, 38),
        "stroke": (0, 176, 158),
        "text": (198, 255, 240),
        "muted": (98, 198, 178),
        "dim": (52, 124, 114),
        "accent": (0, 255, 196),
        "accent2": (255, 178, 66),
        "on_accent": (0, 22, 18),
        "key": (7, 26, 31),
        "key_text": (184, 255, 240),
        "key_op": (14, 44, 46),
        "key_op_text": (0, 255, 196),
        "key_fn": (4, 18, 23),
        "key_fn_text": (104, 200, 182),
        "key_eq": (0, 214, 168),
        "key_eq_text": (0, 20, 16),
        "green": (0, 255, 176),
        "amber": (255, 196, 84),
        "red": (255, 96, 118),
        "violet": (150, 210, 255),
        "radius": 5,
        "radius_card": 6,
        "gap": 6,
        "shadow": False,
        "glow": True,
        "grid": True,
        "scan": True,
        "glass": False,
    },
    # ----------------------------------------------------------------- frost
    "frost": {
        "label": "FROST",
        "note": "毛玻璃",
        "dark": True,
        "bg": (30, 33, 54),
        "bg2": (58, 36, 78),
        "surface": (255, 255, 255, 0.085),
        "surface_hi": (255, 255, 255, 0.145),
        "stroke": (255, 255, 255, 0.20),
        "text": (246, 247, 253),
        "muted": (190, 192, 216),
        "dim": (132, 134, 164),
        "accent": (166, 176, 255),
        "accent2": (255, 160, 214),
        "on_accent": (18, 16, 36),
        "key": (255, 255, 255, 0.10),
        "key_text": (248, 249, 255),
        "key_op": (255, 255, 255, 0.175),
        "key_op_text": (198, 206, 255),
        "key_fn": (255, 255, 255, 0.065),
        "key_fn_text": (200, 202, 226),
        "key_eq": (166, 176, 255, 0.94),
        "key_eq_text": (16, 14, 32),
        "green": (126, 240, 178),
        "amber": (255, 206, 120),
        "red": (255, 138, 160),
        "violet": (206, 172, 255),
        "radius": 24,
        "radius_card": 28,
        "gap": 10,
        "shadow": True,
        "glow": False,
        "grid": False,
        "scan": False,
        "glass": True,
    },
    # ------------------------------------------------------------------- day
    "day": {
        "label": "DAY",
        "note": "亮色极简",
        "dark": False,
        "bg": (247, 248, 252),
        "bg2": (233, 237, 246),
        "surface": (255, 255, 255),
        "surface_hi": (247, 249, 253),
        "stroke": (222, 227, 237),
        "text": (24, 28, 38),
        "muted": (110, 119, 138),
        "dim": (156, 165, 180),
        "accent": (37, 99, 235),
        "accent2": (139, 92, 246),
        "on_accent": (255, 255, 255),
        "key": (255, 255, 255),
        "key_text": (26, 30, 40),
        "key_op": (229, 235, 247),
        "key_op_text": (37, 99, 235),
        "key_fn": (244, 247, 253),
        "key_fn_text": (104, 113, 132),
        "key_eq": (37, 99, 235),
        "key_eq_text": (255, 255, 255),
        "green": (21, 158, 74),
        "amber": (201, 112, 8),
        "red": (214, 38, 38),
        "violet": (118, 58, 232),
        "radius": 18,
        "radius_card": 22,
        "gap": 9,
        "shadow": True,
        "glow": False,
        "grid": False,
        "scan": False,
        "glass": False,
    },
}

_current = DEFAULT_THEME


def theme_names() -> tuple:
    return THEME_ORDER


def current_name() -> str:
    return _current


def set_theme(name: str) -> bool:
    """Switch skins; unknown names are ignored so a bad prefs file cannot brick."""
    global _current
    if name in THEMES:
        _current = name
        return True
    return False


def theme(name: str | None = None) -> dict:
    return THEMES.get(name or _current, THEMES[DEFAULT_THEME])


# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------

def rgba(colour, alpha: float = 1.0):
    """(r, g, b) or (r, g, b, a) in 0-255 -> Kivy's 0-1 tuple.

    A 4-tuple already carries its own alpha; the argument multiplies it, which
    is how translucent skins stay one token instead of a special case.
    """
    r, g, b = colour[0], colour[1], colour[2]
    a = colour[3] if len(colour) > 3 else 1.0
    return (r / 255.0, g / 255.0, b / 255.0, a * alpha)


def hex_of(colour) -> str:
    return "#%02x%02x%02x" % (int(colour[0]), int(colour[1]), int(colour[2]))


def alpha_of(colour) -> float:
    return colour[3] if len(colour) > 3 else 1.0


def mix(a, b, t: float):
    """Linear blend, alpha included when either side has one."""
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    wide = max(len(a), len(b))
    out = []
    for i in range(3):
        av, bv = a[i], b[i]
        out.append(av + (bv - av) * t)
    if wide > 3:
        aa = a[3] if len(a) > 3 else 1.0
        ba = b[3] if len(b) > 3 else 1.0
        out.append(aa + (ba - aa) * t)
    return tuple(out)


def lighten(colour, amount: float = 0.18):
    """Lift toward white — used for key presses on dark skins."""
    return mix(colour, (255, 255, 255, alpha_of(colour)), amount)


def darken(colour, amount: float = 0.14):
    return mix(colour, (0, 0, 0, alpha_of(colour)), amount)


def pressed(colour, is_dark: bool = True):
    """The held-down variant of a keycap."""
    return lighten(colour, 0.16) if is_dark else darken(colour, 0.07)


GRAD_STOPS = [
    (56, 189, 248),
    (129, 140, 248),
    (192, 132, 252),
    (244, 114, 182),
]


def sample_gradient(t: float):
    """Position 0..1 across GRAD_STOPS, wrapping. Used by the wordmark."""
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


def accent_markup(text: str) -> str:
    """Two-tone ramp between the current skin's two accents."""
    if not text:
        return ""
    t = theme()
    span = max(1, len(text) - 1)
    out = []
    for i, ch in enumerate(text):
        out.append(f"[color={hex_of(mix(t['accent'], t['accent2'], i / span))}]"
                   f"{ch}[/color]")
    return "".join(out)


# --------------------------------------------------------------------------
# log line styling
# --------------------------------------------------------------------------
# prefix + colour token per log style; the size is returned separately so the
# result line can sit visibly above the working lines.

LINE_STYLE = {
    "expr":    ("› ", "muted", 15),
    "result":  ("= ", "accent", 22),
    "error":   ("× ", "red", 14),
    "info":    ("· ", "dim", 13),
    "sys":     ("", "green", 13),
    "moss":    ("", "green", 14),
    "ai":      ("", "violet", 14),
    "quote":   ("", "muted", 13),
}

# styles that deserve the bold face
LINE_BOLD = {"result"}


def escape_markup(text: str) -> str:
    """Kivy reads [b]...[/b]; user text must not smuggle tags in.

    ``&`` is replaced first, otherwise the entities introduced by the next two
    replacements would themselves be rewritten into ``&amp;bl;``.
    """
    return (text.replace("&", "&amp;").replace("[", "&bl;").replace("]", "&br;"))


def line_markup(style: str, text: str) -> str:
    prefix, colour, _size = LINE_STYLE.get(style, ("", "text", 14))
    body = escape_markup(text)
    ink = hex_of(theme().get(colour, theme()["text"]))
    if prefix:
        return f"[color={ink}]{escape_markup(prefix)}{body}[/color]"
    return f"[color={ink}]{body}[/color]"


# --------------------------------------------------------------------------
# fonts
# --------------------------------------------------------------------------

FONT_FAMILY = "Nebula"
FONT_FAMILY_BOLD = "NebulaBold"


def font_path(base_dir: str | None = None) -> str:
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", "fonts", "NebulaSans.otf")


def font_path_bold(base_dir: str | None = None) -> str:
    base = base_dir or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", "fonts", "NebulaSans-Bold.otf")


def register_font(base_dir: str | None = None) -> bool:
    """Register the bundled CJK faces; False means the caller must fall back.

    The bold face is optional at runtime: a build that somehow lost it still
    renders, just without weight contrast, instead of crashing at import.
    """
    from kivy.core.text import LabelBase

    regular = font_path(base_dir)
    if not os.path.exists(regular):
        return False
    bold = font_path_bold(base_dir)
    have_bold = os.path.exists(bold)
    LabelBase.register(name=FONT_FAMILY,
                       fn_regular=regular,
                       fn_bold=bold if have_bold else regular)
    LabelBase.register(name=FONT_FAMILY_BOLD,
                       fn_regular=bold if have_bold else regular,
                       fn_bold=bold if have_bold else regular)
    return True


CV_HINT_IDLE = "550W · MOSS · ?问题 · AI 设置"
