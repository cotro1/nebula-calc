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


def grab(name, delay=0.30):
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
            grab(f"ui_{name}", 0.32)
        return _do

    def open_settings(_dt):
        root.open_settings()
        grab("ui_settings", 0.34)

    def close_and_moss(_dt):
        root.settings.dismiss()
        root.open_moss()
        grab("ui_moss", 4.60)

    def sci_page(_dt):
        root.moss.dismiss()
        root.press("\x01page")
        root.session.set_buffer("asin(0.5)")
        root.refresh_entry()
        grab("ui_sci", 0.30)

    def finish(_dt):
        app.stop()

    steps = [
        (0.85, lambda _dt: (seed(), shot_skin("1_nebula", "nebula")(_dt))),
        (1.75, shot_skin("2_hud", "hud")),
        (2.65, shot_skin("3_frost", "frost")),
        (3.55, shot_skin("4_day", "day")),
        (4.45, lambda _dt: (root.apply_theme("nebula"), root.settings.dismiss())),
        (4.95, open_settings),
        (5.70, close_and_moss),
        (10.55, sci_page),
        (11.35, finish),
    ]
    for delay, fn in steps:
        Clock.schedule_once(fn, delay)


app = main.NebulaApp()
Clock.schedule_once(lambda dt: build(app), 0)
app.run()
print("DONE", len(SHOTS))
