[app]

title = NEBULA CALC
package.name = nebulacalc
package.domain = cn.nebula

# The Kivy entry point (main.py) sits at the repo root so it can import the very
# same calculator.py the desktop build ships.
source.dir = .
source.include_exts = py,png,jpg,otf,ttf,json
source.exclude_dirs = build,dist,dist_v111,__pycache__,.git,.github,tools,.buildozer,bin
source.exclude_patterns = test_*.py,ui_*.png,_probe*.png,*.pyc

version = 1.17

# certifi matters: python-for-android ships no system CA store, and main.py
# points SSL_CERT_FILE at it before the first HTTPS call to the model endpoint.
requirements = python3,kivy==2.3.1,certifi

icon.filename = %(source.dir)s/assets/icon_512.png
orientation = portrait
fullscreen = 1

android.permissions = INTERNET
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

# buildozer's build-tools probe takes the highest version listed by sdkmanager,
# which in 2026 is a release candidate (38.0.0rc1) that the stable channel
# refuses to install — leaving aidl missing and the build dead.  CI provisions a
# pinned SDK instead, so every automatic update is turned off here.
android.skip_update = True

# Release builds are signed with the project keystore supplied by CI through
# P4A_RELEASE_KEYSTORE / _PASSWD / KEYALIAS(_PASSWD).  That signature is stable
# across builds, which is what lets app stores (Komi Store, F-Droid style
# storefronts) push an update in place instead of asking for a reinstall.
android.release_artifact = apk

p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
