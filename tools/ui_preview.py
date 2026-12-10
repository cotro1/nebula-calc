"""Desktop preview harness: drives the app through a few screens and grabs PNGs.

The framebuffer is one frame behind a property change, so every screenshot is
scheduled ~120 ms after the state mutation.

    KIVY_METRICS_DENSITY=2 NEBULA_PREVIEW=1 python tools/ui_preview.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("NEBULA_PREVIEW", "1")

from kivy.clock import Clock
from kivy.core.window import Window

import main

SHOTS = []


def grab(name):
    def _do(_dt):
        path = Window.screenshot(f"{name}.png")
        print("SHOT", path, flush=True)
        SHOTS.append(path)
    Clock.schedule_once(_do, 0.14)


def build(app):
    root = app.root

    def step(delay, fn):
        Clock.schedule_once(fn, delay)

    def s1(_dt):
        root.session.set_buffer("sin(30)+sqrt(16)*2")
        root.refresh_entry()
        grab("ui_01_idle")

    def s2(_dt):
        root.press("\x01equals")
        grab("ui_02_result")

    def s3(_dt):
        for _ in range(3):
            root.press("1")
            root.press("+")
        root.session.set_buffer("2^10/7")
        root.refresh_entry()
        grab("ui_03_more_log")

    def s4(_dt):
        root.open_settings()
        grab("ui_04_settings")

    def s5(_dt):
        root.settings.dismiss()
        root.open_moss()
        grab("ui_05_moss_boot")

    def s6(_dt):
        grab("ui_06_moss_script")

    def s7(_dt):
        root.moss.dismiss()
        root.press("\x01page")
        root.session.set_buffer("asin(0.5)")
        root.refresh_entry()
        grab("ui_07_sci_page")

    def s8(_dt):
        root.press("\x01page")
        root.session.set_buffer("error_test")
        root.press("\x01equals")
        grab("ui_08_error")

    def s9(_dt):
        app.stop()

    step(0.9, s1)
    step(1.5, s2)
    step(2.2, s3)
    step(2.9, s4)
    step(3.7, s5)
    step(5.4, s6)
    step(6.2, s7)
    step(6.9, s8)
    step(7.8, s9)


app = main.NebulaApp()
Clock.schedule_once(lambda dt: build(app), 0)
app.run()
print("DONE", len(SHOTS))
