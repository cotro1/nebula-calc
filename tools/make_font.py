#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Android font subset.

The mobile build ships one CJK typeface so Chinese never renders as tofu.
The source is Noto Sans SC (SIL Open Font License); we cut it down to the
characters this app can actually display and keep GB2312 as a safety net, so
an unexpected character out of an AI reply still has a glyph.

    python tools/make_font.py --source "C:/Windows/Fonts/Noto Sans SC (TrueType).otf"

Only the fontTools package is required (``pip install fonttools``).
"""

from __future__ import annotations

import argparse
import os
import sys


def gb2312_chars() -> list[str]:
    """Every character the GB2312 code page can address (6763 hanzi + signs)."""
    out = []
    for high in range(0xA1, 0xFE):
        for low in range(0xA1, 0xFF):
            try:
                out.append(bytes((high, low)).decode("gb2312"))
            except UnicodeDecodeError:
                continue
    return out


def charset() -> set[str]:
    chars = set(chr(c) for c in range(0x20, 0x7F))          # ASCII printable
    chars |= set(chr(c) for c in range(0xA0, 0x180))        # Latin-1 supplement
    chars |= set(chr(c) for c in range(0x2000, 0x2070))     # general punctuation
    chars |= set(chr(c) for c in range(0x2070, 0x20D0))     # super/subscripts
    chars |= set(chr(c) for c in range(0x2190, 0x2200))     # arrows
    chars |= set(chr(c) for c in range(0x2200, 0x2300))     # maths operators
    chars |= set(chr(c) for c in range(0x2500, 0x2580))     # box drawing
    chars |= set(chr(c) for c in range(0x25A0, 0x2600))     # geometric shapes
    chars |= set(chr(c) for c in range(0x3000, 0x3040))     # CJK punctuation
    chars |= set(chr(c) for c in range(0xFF00, 0xFFF0))     # full-width forms
    chars |= set(chr(c) for c in range(0x0370, 0x0400))     # Greek (π, Ω)
    chars |= set(chr(c) for c in range(0x2300, 0x2400))     # misc technical (⌫, ⏎)
    chars |= set(chr(c) for c in range(0x2600, 0x2700))     # misc symbols
    chars |= set(gb2312_chars())
    # glyphs this UI uses that live outside the ranges above
    chars |= set("π√∛∞°±×÷−·—…‰′″⁻¹²³ⁿƒ†‡§¶▲▼◀▶●○◐◑■□")
    # U+0020 and U+00A0 must survive: a subset without the space glyph renders
    # every space as a tofu box, so filter only real control characters.
    return set(c for c in chars if ord(c) >= 0x20)


OUTPUTS = {
    "regular": os.path.join("assets", "fonts", "NebulaSans.otf"),
    "bold": os.path.join("assets", "fonts", "NebulaSans-Bold.otf"),
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Subset a CJK font for the APK")
    ap.add_argument("--source", required=True, help="input .otf/.ttf")
    ap.add_argument("--style", choices=sorted(OUTPUTS), default="regular",
                    help="which weight to emit")
    ap.add_argument("--output", default=None, help="override the output path")
    args = ap.parse_args(argv)
    if args.output is None:
        args.output = OUTPUTS[args.style]

    try:
        from fontTools import subset
    except ImportError:
        print("install fonttools first: pip install fonttools", file=sys.stderr)
        return 2

    if not os.path.exists(args.source):
        print(f"missing source font: {args.source}", file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    unicodes = sorted({ord(c) for c in charset()})
    print(f"keeping {len(unicodes)} code points")

    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_legacy = True
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.recalc_bounds = True
    options.drop_tables += ["DSIG"]
    options.desubroutinize = True

    font = subset.load_font(args.source, options)
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=unicodes)
    subsetter.subset(font)
    subset.save_font(font, args.output, options)
    font.close()

    size = os.path.getsize(args.output)
    print(f"wrote {args.output} — {size / 1024 / 1024:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
