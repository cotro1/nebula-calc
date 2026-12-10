"""Desktop preview harness: walks the four skins and grabs PNGs.

The framebuffer is one frame behind a property change, so every screenshot is
scheduled a beat after the state mutation.

    KIVY_METRICS_DENSITY=2 NEBULA_PREVIEW=1 python tools/ui_preview.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("NEBULA_PREVIEW", "1")
os.environ["NEBULA_THEME"] = "nebula"

from kivy.clock import Clock
from kivy.core.window import Window

import main

SHOTS = []


def grab(name, delay=0.85):
    def _do(_dt):
        path = Window.screenshot(f"{name}.png")
        print("SHOT", path, flush=True)
        SHOTS.append(path)
    Clock.schedule_once(_do, delay)


def build(app):
    root = app.root

    def seed():
        for expr in ("sin(30)+sqrt(16)*2", "2^10/7", "12*(3+4)"):
            root.session.set_buffer(expr)
            root.press("\x01equals")
        root.session.set_buffer("sqrt(144)+sin(30)")
        root.refresh_entry()

    def shot_skin(name, skin):
        def _do(_dt):
            root.apply_theme(skin)
            root.settings.dismiss()
            root.session.set_buffer("sqrt(144)+sin(30)")
            root.refresh_entry()
            grab(f"ui_{name}", 0.85)
        return _do

    def open_settings(_dt):
        root.open_settings()
        grab("ui_settings", 0.34)

    def close_and_moss(_dt):
        root.settings.dismiss()
        root.open_moss()
        grab("ui_moss", 11.0)

    def sci_page(_dt):
        root.settings.dismiss()
        root.press("\x01page")
        root.session.set_buffer("asin(0.5)")
        root.refresh_entry()
        grab("ui_sci", 1.10)

    def finish(_dt):
        app.stop()

    steps = [
        (0.85, lambda _dt: (seed(), shot_skin("1_nebula", "nebula")(_dt))),
        (2.30, shot_skin("2_hud", "hud")),
        (3.75, shot_skin("3_frost", "frost")),
        (5.20, shot_skin("4_day", "day")),
        (6.65, lambda _dt: (root.apply_theme("nebula"), root.settings.dismiss())),
        (7.20, open_settings),
        (8.10, sci_page),
        (9.30, close_and_moss),
        (20.60, finish),
    ]
    for delay, fn in steps:
        Clock.schedule_once(fn, delay)


app = main.NebulaApp()
Clock.schedule_once(lambda dt: build(app), 0)
app.run()
print("DONE", len(SHOTS))
