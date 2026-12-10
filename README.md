# ✦ NEBULA CALC

[简体中文](README.zh.md) · **English**

A terminal calculator that cares far too much about how it looks: a true-colour gradient banner, rounded panels, live results, history, memory keys, DEG/RAD switching, braille-dot function plots, clipboard support and cross-session history — all in one dependency-free Python file.

Windows · Linux · macOS · Android (Termux), no third-party dependencies.

```
                            ██████╗ █████╗ ██╗      ██████╗
                           ██╔════╝██╔══██╗██║     ██╔════╝
                           ██║     ███████║██║     ██║
                           ██║     ██╔══██║██║     ██║
                           ╚██████╗██║  ██║███████╗╚██████╗
                            ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝
                       p r e c i s i o n   ·   t e r m i n a l   ·   c a l c

╭───────────────────────────────────── EXPRESSION ─────────────────────────────────────╮
│                                                                       DEG · M 12.5   │
│  √(16)+sin(30)×2^3−1▏                                                                │
│                                                                                 = 7  │
│                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────╯

╭────────────────────────────────────── HISTORY ───────────────────────────────────────╮
│    1 1÷3                                                           = 0.333333333333  │
│    2 sin(π÷2)                                                                   = 1  │
│    3 2^10                                                                   = 1,024  │
│    4 (12+8)×3                                                                  = 60  │
│                                                                          4 entries   │
╰──────────────────────────────────────────────────────────────────────────────────────╯

                   Enter calc · ↑↓ history · Tab complete · ^V paste · Esc clear
         F1 help · F2 angle · F3 M+ · F4 M recall · F5 copy · F6 graph · ^L clear · ^C quit
```

> At runtime it is 24-bit colour: the title sweeps from cyan through violet to pink on entry, operators are tinted per token, and the cursor is a glowing block.

## Quick start

Requires Python 3.10+ (no third-party packages).

```bash
# launch the interactive UI
python calculator.py

# English UI
python calculator.py --lang en

# one-off calculation
python calculator.py "2*(3+4)"

# skip session persistence (for a throwaway sum)
python calculator.py --no-save
```

On Windows you can also double-click `run-calculator.bat` (Chinese UI) or `run-calculator-en.bat` (English UI).

On Linux and macOS, install it into your home directory — no sudo, no packages:

```bash
./install.sh              # copies to ~/.local/share/nebula-calc, adds launchers to ~/.local/bin
nebula-calc               # Chinese UI
nebula-calc-en            # English UI
./install.sh --uninstall  # remove everything it created
```

On Android, install it from Termux (launchers land in `$PREFIX/bin`):

```bash
pkg install python git && sh install-termux.sh
nebula-calc
```

Paste and copy keys need a clipboard tool; without one the calculator still works, only `^V` and F5 stay disabled. Use `xclip` or `xsel` on X11, `wl-clipboard` on Wayland, the built-in `pbcopy`/`pbpaste` on macOS, or `termux-api` on Android.

Other useful flags:

```bash
python calculator.py --rad "sin(pi/2)"   # radians
python calculator.py --demo              # print one static frame
python -m unittest -v                    # run the test suite
```

## Language

The UI ships in two languages and one code base:

```bash
python calculator.py --lang en           # English
NEBULA_LANG=en python calculator.py      # English, via environment variable
python calculator.py --lang zh           # back to Chinese (default)
```

Every user-visible string is written once, in Chinese, at its call site and passed through a translation table (`EN_TEXT` in `calculator.py`). That keeps the two languages structurally identical — layout, widths and behaviour can never drift apart — and adding a third language means adding one dictionary.

## Prebuilt binaries (Windows / Linux / macOS / Android)

Every [release](https://github.com/cotro1/nebula-calc/releases) carries eight single-file binaries plus a Debian package, a signed Android APK and a macOS disk image per architecture:

| File | Platform | Default UI |
| --- | --- | --- |
| `NEBULA_CALC.exe` | Windows x64 | Chinese |
| `NEBULA_CALC_EN.exe` | Windows x64 | English |
| `NEBULA_CALC-linux-x86_64` | Linux x86_64 | Chinese |
| `NEBULA_CALC_EN-linux-x86_64` | Linux x86_64 | English |
| `NEBULA_CALC-macos-arm64` | macOS Apple Silicon | Chinese |
| `NEBULA_CALC_EN-macos-arm64` | macOS Apple Silicon | English |
| `NEBULA_CALC-macos-x86_64` | macOS Intel | Chinese |
| `NEBULA_CALC_EN-macos-x86_64` | macOS Intel | English |
| `nebula-calc_1.17_amd64.deb` | Debian / Ubuntu x86_64 | both |
| `nebula-calc-1.17-arm64-v8a.apk` | Android 5.0+ arm64 | switchable in-app |
| `NEBULA_CALC-1.17-macos-arm64.dmg` | macOS Apple Silicon | both, with launchers |
| `NEBULA_CALC-1.17-macos-x86_64.dmg` | macOS Intel | both, with launchers |

Same program, different default language — `--lang zh` / `--lang en` still overrides any of them, and no Python installation is needed. The Windows binaries are unsigned, so SmartScreen may ask once: *More info → Run anyway*. The Linux and macOS binaries need the executable bit set after download:

```bash
chmod +x NEBULA_CALC-macos-arm64
./NEBULA_CALC-macos-arm64
```

macOS also quarantines anything downloaded, and these binaries are not notarised:

```bash
xattr -d com.apple.quarantine NEBULA_CALC-macos-arm64
```

The `.dmg` is the easier route on a Mac: open it and double-click `Run Nebula Calc.command` — it picks the binary that matches your Mac, clears the quarantine flag and starts Terminal for you. The first launch may still be blocked once (*right-click → Open*); `How to open.txt` inside the image walks through it in both languages.

Use the `-x86_64` pair on Intel Macs and the `-arm64` pair on Apple Silicon — the wrong one dies with `bad CPU type in executable`.

### Debian / Ubuntu: install the package

```bash
sudo dpkg -i nebula-calc_1.17_amd64.deb
nebula-calc          # Chinese UI
nebula-calc-en       # English UI
sudo dpkg -r nebula-calc   # uninstall
```

It installs `/usr/bin/nebula-calc` and `/usr/bin/nebula-calc-en`, a desktop entry (search *NEBULA CALC* in the application menu — it opens a terminal) and a 256×256 icon. The only dependency is `libc6 (>= 2.17)`; Python is not required.

The binaries inside are frozen by PyInstaller on the CI ubuntu runner, and the `.deb` itself is assembled by `build_deb.py` in plain Python (ar + tar, no `dpkg-deb` needed), so the build host needs no Debian packaging tools. CI checks the structure with `dpkg-deb --info` / `--contents`, then really installs it, runs `--version` and `--demo`, and removes it again.

### macOS: why there is no `.app`

The `.dmg` holds the two frozen binaries and a `.command` launcher per language, not an `.app` bundle: the program *is* a terminal UI, so a bundle only adds a window shell, a second copy of the binary and another signature to break. From source it is shorter still:

```bash
git clone https://github.com/cotro1/nebula-calc.git
cd nebula-calc
./install.sh          # installs to ~/.local/share/nebula-calc, launchers into ~/.local/bin
```

On Darwin the installer skips the Linux `.desktop` entry and suggests a shell alias instead. Note that the `python3` shipped with the Command Line Tools is 3.9, while the program needs 3.10+ — `brew install python@3.12` is the quick fix. `pbcopy` / `pbpaste` come with the system, so `^V` paste and `F5` copy work out of the box; `⌘V` (the terminal's own paste) types into the prompt as well.

### Android: install the APK

The release's `nebula-calc-<version>-arm64-v8a.apk` is a real Android app (Kivy on python-for-android) with a touch-first UI. The engine is still the same `calculator.py` — `mobile_core.py` only wraps it, so precedence, implicit multiplication, unit conversion, `ANS` and the angle mode match the desktop build exactly.

```bash
adb install -r nebula-calc-1.17-arm64-v8a.apk
```

Without adb: copy the APK to the phone, tap it, and allow *install unknown apps* when prompted. It is signed with the project's own release key (kept in CI secrets, not a throwaway debug key), so the next version installs straight over the old one and store frontends like Komi Store can push updates in place. Needs Android 5.0+ on arm64.

The screen is a dark terminal: title bar with the AI status dot, a scrollback pane, and a two-page keypad — `ƒx` flips to the scientific page (sin/cos/tan, ln/log/exp, `x²`, `n!`, `M+`/`MR`/`MC`).

The line above the result panel **is an input field**: tap it and the phone's own keyboard comes up — your IME, your layout, your suggestions — and every character lands in the same session buffer, with the live result updating underneath. While the system keyboard is up the in-app keypad steps aside and the log gets the full height; tapping elsewhere brings it back. The keycaps stay as a faster path for arithmetic, and both write the same buffer.

Pick one of four skins at the top of the settings sheet, applied the moment you tap:

| Skin | Look |
| --- | --- |
| `NEBULA` | modern minimal dark, one accent colour |
| `HUD` | sci-fi instrument panel: grid, scanlines, glowing edges |
| `FROST` | frosted glass: background bokeh, translucent layers, big radii |
| `DAY` | light minimal, white keys and soft shadows |

The choice is written to `prefs.json` and survives a restart.

The easter eggs and the AI channel survive, in a new body:

- **`550w`** — not on the keypad, so type it via the entry line, or just tap the `550W` button in the title bar. Same handshake script (ROUTE → QL-7 → ID → ACL → LINK), same 20% chance of an ACL refusal. Once linked, the box at the bottom talks to MOSS directly.
- **`?question`** — input starting with a question mark goes to the AI channel, e.g. `?how many days are left this month`.
- **AI settings** — tap the dot (amber when unconfigured, green when set), fill `base` / `model` / `api key`, and use *save and test* to make one real request. The key lives in the app's private directory (`.../files/ai.json`) and never touches logs or the repo.

Two things are missing compared with the terminal build: function plots (drawn as ASCII) and the NASA / A-share eggs. Both are character-grid performances that would not survive the port, so only 550W was rebuilt.

### Android: Termux

If the device cannot install the APK (old architecture, or you just want a shell), Termux runs the same `calculator.py`:

```bash
pkg update && pkg install python git termux-api   # termux-api provides the clipboard, optional
git clone https://github.com/cotro1/nebula-calc.git
cd nebula-calc
sh install-termux.sh
nebula-calc          # Chinese UI
nebula-calc-en       # English UI
```

`install-termux.sh` copies `calculator.py` to `~/.local/share/nebula-calc` and writes both launchers into `$PREFIX/bin`, which Termux already has on `PATH`; `sh install-termux.sh --uninstall` removes everything. Run it outside Termux and it refuses on purpose rather than scattering files into a desktop system.

Two phone-specific things, both printed by the installer:

- **There are no physical F1–F12 keys.** Add `F1`…`F6` to the extra-keys row in `~/.termux/termux.properties` and run `termux-reload-settings` — then F2 flips DEG/RAD, F5 copies, F6 opens the plot.
- **Termux's default font has no CJK glyphs**, so the Chinese UI shows boxes: install a Chinese monospace font (Termux:Styling) or start with `nebula-calc-en`.

Clipboard access goes through `termux-clipboard-get` / `termux-clipboard-set` (Termux:API); without it, `^V` and `F5` quietly report that copy/paste is unavailable instead of failing.

To rebuild from source (PyInstaller cannot cross-compile — run this on the OS you want to target, which is what the release workflow does per platform):

```bash
python -m pip install pyinstaller
python build_exe.py      # dist/NEBULA_CALC* — -linux-<arch> or -macos-<arch>
python build_deb.py      # Linux only: dist/nebula-calc_<version>_<arch>.deb
```

That writes `dist/NEBULA_CALC.exe` / `dist/NEBULA_CALC_EN.exe` on Windows, `dist/NEBULA_CALC-linux-x86_64` on Linux, or `dist/NEBULA_CALC-macos-arm64` on Apple Silicon. The English build is only an entry stub that sets `NEBULA_LANG=en` before calling `main()`, so `calculator.py` stays a single source of truth.

## Keys

| Key | Action |
| --- | --- |
| `Enter` | Evaluate and append to history |
| `↑` / `↓` | Walk through previous expressions |
| `Tab` | Complete a function / constant |
| `F1` | Help panel |
| `F2` | Toggle DEG / RAD |
| `F3` / `F4` | Memory store / memory recall |
| `F5` | Copy the current result (or `f(x)`) to the clipboard |
| `F6` | Toggle calculator ↔ function plot |
| `PgUp` / `PgDn` | Shrink / grow the plotted x range |
| `Ctrl+V` | Paste an expression |
| `←` `→` `Home` `End` | Move the caret |
| `^A` `^E` `^U` `^K` `^W` | Line start / line end / delete to start / delete to end / delete word |
| `^L` | Clear history |
| `Esc` | Clear the input / close help |
| `^C` | Quit |

## Function plots

Press `F6` to enter graph mode. The expression in the input box is plotted live as `f(x)`; `Enter` locks it in and clears the input, `Esc` discards the one being edited, `F6` returns to the calculator.

```text
╭─────────────────────────────── GRAPH · f(x) ───────────────────────────────╮
│       ⣀⡠⠤⠤⠤⢄⣀                        ⡇     ⣀⡠⠤⠤⠤⣀⡀                         │
│    ⢀⠔⠊      ⠈⠑⠤⡀                     ⡇  ⡠⠔⠊      ⠈⠒⢤                       │
│  ⡠⠒⠁           ⠈⠢⡄                   ⡇⡠⠊⠁           ⠑⠢⡀                    │
│ ⠒⠓⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠚⠲⣒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⡲⡟⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠛⠲⡒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⠒⢒⠖ │
│                    ⠈⠢⢄           ⢀⡠⠊ ⡇                  ⠘⠢⡀           ⢀⠤⠊  │
│                       ⠓⠤⡀      ⡠⠔⠊   ⡇                    ⠈⠒⢄⡀      ⡠⠔⠁    │
│ x −360 … 360    y −1.16 … 1.16                                             │
╰────────────────────────────────────────────────────────────────────────────╯
```

- Curves are drawn with braille dots — 2×4 dots per character cell — so even a plain terminal gets smooth lines.
- The x range is chosen automatically: `[-10, 10]` for ordinary functions, `[-360, 360]` for trig in DEG mode, `[-2π, 2π]` in RAD mode.
- The y axis auto-scales from the samples, clipping the outer 2% / 98% so poles in `1/x` or `tan(x)` cannot flatten the plot.
- `PgUp` / `PgDn` zoom around the view centre; commands give you exact ranges.
- Undefined points break the curve; syntax errors and unknown functions are reported inside the plot panel itself.
- `x` only exists in graph mode — typing it in the calculator raises an unknown-name error. The angle mode also applies to `sin/cos/tan`.

Graph commands:

```text
:plot sin(x)     switch to graph mode and plot f(x)
:range -5 5      fix the x range (disables auto-range)
:resetgraph      restore auto-range
:calc            back to the normal calculator
```

## What you can type

- Arithmetic: `+ - * / // % **`, and the glyphs `× ÷ − ^ ⋅ ·`
- Implicit multiplication: `2(3+4)`, `2pi`, `2pi2`, `(1+2)(3+4)`, `sin(30)cos(60)`
- Scientific notation: `1e3`, `2.5E-4`
- Factorial: `5!` (non-negative integers)
- Roots: `√(16)`, `∛(27)`, `root(16,4)`
- Constants: `pi` `e` `tau` `phi` `ans` `m` `inf`, plus `x` in graph mode
- Functions: `sqrt cbrt root abs sign ln log log2 log10 log1p exp expm1 sin cos tan sec csc cot asin acos atan atan2 sinh cosh tanh asinh acosh atanh floor ceil trunc round fact ncr comb npr perm gcd lcm hypot mod clamp lerp degrees radians gamma lgamma erf erfc min max`
- `log(x)` is base 10; `log(x, b)` sets the base. `ncr/npr` are combinations / permutations.
- Angle mode defaults to **DEG** (`sin(30) = 0.5`); `F2` switches to RAD. `degrees/radians` always do a pure unit conversion and ignore the mode.
- Names ending in digits — `log2(8)`, `log10(1000)`, `atan2(1,1)` — are no longer split by implicit multiplication.
- Missing closing brackets are filled in; surplus ones produce a syntax hint.

Commands:

```
:deg  :rad       switch the angle unit
:clear           clear history
:mc  :m+  :m-    memory clear / add / subtract
:plot [f(x)]     enter graph mode, optionally with a function
:range MIN MAX   fix the plot x range
:resetgraph      restore auto-range
:calc            back to calculator mode
:help            open the help panel
:quit            quit
```

## Conversions

Three commands cover what a calculator usually makes you do by hand:

```text
:unit 10 km mi      → 10 km = 6.21371192237 mi
:unit 100 c f       → 100 c = 212 f
:unit 10 公里 英里   → 10 公里 = 6.21371192237 英里
:frac 0.75          → 0.75 = 3/4
:frac 22/7          → 3.14285714286 = 22/7 = 3 1/7
:sci 123456         → 123,456 = 1.23456 × 10^5
:sci 0.00042        → 0.00042 = 4.2 × 10^-4
```

- **`:unit`** takes a value, a source unit and a target unit. `:unit 10km mi`, `:unit 10 km to mi` and `:unit 10 km -> mi` all work, and the value can be any expression (`:unit 2*5 km mi`). Chinese unit names are first-class: 公里, 英里, 摄氏度, 亩, 大卡, 马力 …
- **Families**: length, mass, time, area, volume, speed, data, angle, pressure, energy, power, temperature. Temperature is offset-based (C/F/K) while everything else is a multiple of a base unit, so mixing families is rejected with a clear message rather than a nonsense number.
- **`:frac`** gives the best rational approximation with a denominator up to 10⁶, plus a mixed number when it is readable. It prints `≈` when the value genuinely is irrational — `π` never pretends to be `3126535/995207`.
- **`:sci`** normalises to `m × 10^n`. Integers keep every digit (no float round-trip), so `10^30` stays `1 × 10^30` and a 30-digit number keeps all 30 digits.
- A converted value becomes `ans` and goes into history, so `:unit 10 km mi` then `ans*2` works.

## Hidden easter eggs

Type `+-*/` and press `Enter`:

- three completely different sigils are drawn one after another, with no caption of any kind;
- then a red hexagram appears and a Baphomet goat descends into its centre, scaled to the terminal;
- once the seal closes, red static and `ERROR` fill the screen and a huge all-seeing eye opens in the noise;
- the title becomes `A L L - S E E I N G   E Y E` and every character on screen starts flickering in random shades of red.

Then, while the egg is active, type `666` and press `Enter`:

- nine layers of *The Inferno* are revealed line by line over a deep-red backdrop;
- any key skips ahead; the poem ends on a full-screen Baphomet.

Neither state is written to the session file: quit and restart and you get plain NEBULA CALC back. Any key skips the sigil and poem animations.

### The golden cross

Type `god` (any case) and press `Enter`:

- a Latin cross built from two extruded prisms rotates into view over a near-black gold backdrop;
- it is actually 3D — surface point cloud, z-buffer, headlight plus key light, a bevelled rim and a soft halo — so the shaft, the arms, the side faces and the top surfaces each read as their own plane;
- `--lang en` swaps the caption for `K I N G D O M   C O M E`;
- any key returns to the calculator, and nothing is written to the session.

### 550W · MOSS terminal

Type `550w` (any case) and press `Enter`:

- a fake uplink plays in four acts — access warning (flashing red), boot sequence (typewriter), handshake progress (with the occasional stall), authorisation (flashing green);
- the title is replaced by a `550W` ASCII banner, the expression box becomes `TERMINAL · MOSS 550W`, and the history panel disappears;
- the terminal emits MOSS quotes at random, e.g. “Hope is the one thing as precious as diamond.”;
- without escalation you can simply type at MOSS: once an API key is configured (`ai key ...`), free text goes to any OpenAI-compatible endpoint and the answer appears line by line; with no key it only tells you how to configure one — no more "insufficient privileges";
- the state never touches the session file: `^C` and a restart bring back the normal calculator.

Commands inside the terminal:

| Command | Effect |
| --- | --- |
| any text | Talk to MOSS (needs an API key first) |
| `ai` | Show channel status (endpoint, model, masked key, config path) |
| `ai key <key>` | Save the API key; bare `ai key` opens a masked prompt and accepts `^V` |
| `ai base <url>` | Set an OpenAI-compatible endpoint (default `https://api.deepseek.com/v1`) |
| `ai model <name>` | Set the model name (default `deepseek-chat`) |
| `ai test` | Send one probe to verify the channel |
| `ai reset` | Erase the stored AI configuration |
| `sudo` | Request superuser privileges (password: `550w`) |
| `help` / `?` | Show command help |
| `clear` / `cls` | Clear the screen |
| `exit` / `quit` | Leave and return to the calculator |
| anything else | Run through the local PowerShell once escalated, echoed line by line |

#### The AI channel in ordinary mode

```
MOSS://550W > ai key sk-xxxxxxxxxxxxxxxx
[SYS] API key saved · sk-xx****xxxx
[SYS] channel ready · just type a question to talk to MOSS
MOSS://550W > what is 100000 at 15% for 3 years
[SYS] MOSS is reasoning...
MOSS > Compounded: 100000 × (1 + 0.15)³ ≈ 152087.5, so about 52087.5 in interest.
```

- Requests run on a background thread, so the UI never freezes; answers are revealed row by row and `^C` always works.
- Configure it inside the terminal: type `ai key sk-xxx` and press Enter, or type `ai key` alone, press Enter and paste the key with `^V`. `ai` prints the current state.
- Any OpenAI-compatible service works — DeepSeek, Moonshot, Zhipu, Qwen, OpenAI, or a local Ollama / vLLM. Change `ai base` and `ai model`.
- **Precedence**: `NEBULA_AI_KEY` / `NEBULA_AI_BASE` / `NEBULA_AI_MODEL` > config file > built-in defaults.
- The key lives in `~/.nebula-calc/ai.json` (mode `600` on POSIX). It is **never** written to the session file and never enters git; set `NEBULA_AI_CONFIG` to relocate it.
- The terminal only ever prints a mask such as `sk-ab****cdef`, and the key is not part of the message history sent to the endpoint.
- Context keeps the last four turns so long chats stay cheap; `ai reset` clears both the key and the history.
- Without a key, free text only prints `[SYS] no AI channel yet · type ai key, then ^V to paste the key` — the old `[DENY]` refusal is gone.

- A wrong password prints `ACCESS DENIED / IP ADDRESS LOGGED / ADDED TO ANOMALY BLACKLIST` in red, holds for about three seconds, kicks you back to the calculator and locks the 550W link for the rest of the process (memory only — a restart clears it).
- ⚠️ **Security note**: once escalated, the terminal really executes your input with the local PowerShell — it is a local shell. Run it only on your own machine and never hand it to someone you do not trust.

### NASA · orbital access portal

Type `nasa` (any case) and press `Enter`:

- a NASA access portal opens over a twinkling star field, with the block wordmark, a mission-operator card and a masked access-code field; the access code is `nasa`;
- a wrong code shows `ACCESS DENIED · CODE NOT RECOGNIZED` and keeps the portal open; `Esc` returns to the calculator and `^C` exits;
- a short grant transition leads into a near-visual `LEO MISSION CONTROL`: an animated orbit viewport (Earth, several nested orbital tracks, spacecraft drifting slowly along them, stars) plus live altitude, velocity, signal, pass-progress, inclination and solar-current gauges, an S-band signal waterfall, ground-station / AOS–LOS data and one status line;
- the state is memory-only: `^C` and a restart bring back the normal calculator.

### A-share market terminal

Type `stock` (also `a股` / `股市`, any case) and press `Enter`:

- a four-index strip on top (SSE / SZSE / ChiNext / Hang Seng) with numbers that drift each frame; narrow terminals fold it into two rows of two;
- a watchlist of code, name, last price, change, delta, volume and an intraday sparkline, with the **A-share convention: red means up, green means down**, plus `▲▼` arrows and a highlighted selected row;
- below that: a rolling news line, a leek index (greed / neutral / panic), sector heat in two columns, and a breadth bar of advancers / flat / decliners;
- `↑↓` selects, `←→` pages, `Enter` opens the detail view, `Esc` steps back and then exits;
- the detail view is an area-chart intraday curve, a five-level order book with depth bars, day high/low, amplitude, volume, turnover rate and P/E;
- every quote is **simulated** — the header says `SIMULATED QUOTES · NOT LIVE DATA`, and nothing hits the network or the disk.

## Implementation notes

- **Safe evaluation**: no `eval`. An `ast` whitelist allows numbers, constants, function calls and basic operators only.
- **Forgiving parser**: implicit multiplication never splits `log2/log10/atan2`, `1e3` is not read as multiplication, and type errors become friendly `CalcError`s instead of tracebacks.
- **Plots**: each AST is parsed once and reused across hundreds of samples; the braille canvas composites curve, axes and gaps into 2×4 dot cells, and auto-scaling uses quantiles to dodge poles.
- **Live plotting**: redraws as you type, one key (`F6`) to switch modes; plot state and range persist alongside the calculator state, and everything reflows on resize.
- **Full-bleed deep-sea canvas**: a 24-bit background covers the whole terminal regardless of theme — no white gaps on large windows.
- **East-Asian width aware**: every centring and padding decision uses display width, so mixed CJK/Latin text never skews the borders.
- **Adaptive layout**: short windows collapse to a compact title, fewer history rows and merged hint bars; the help panel truncates by width. The whole UI is centred both ways, with parity corrections for odd/even columns.
- **Panel titles**: `EXPRESSION` / `HISTORY` / `HELP` sit exactly in the middle of their border with symmetric rules; angle and memory state move into the display box, and the entry count sits at the bottom of the history panel.
- **ANSI-safe alignment**: widths are measured before styling, so escape sequences can never push a border out of place.
- **Friendly errors**: `division by zero`, `math domain error`, `syntax error — check brackets and operators` and friends appear right in the result row.
- **Live results**: a preview is computed as you type; incomplete expressions show `…` and only complain on `Enter`.
- **Cross-session memory**: history, memory, angle, `ans`, plot function and zoom range are written atomically to a JSON session file; a corrupt or missing file falls back silently.
- **Clipboard**: `Ctrl+V` pastes (newlines and control characters are stripped), `F5` copies the current result; Win32 API on Windows, `pbcopy` / `wl-copy` / `xclip` / `xsel` / `termux-clipboard-*` on POSIX and Android, whichever is installed first.
- **ASCII art scaling**: the goat, the eye, the 550W banner and the NASA wordmark are downsampled to the terminal; at the default 110×34 window the 550W banner is shown at full width.
- **The cross is a renderer, not a sprite**: two prisms are sampled into a point cloud, rotated, projected with perspective and resolved through a z-buffer; brightness comes from a headlight plus a key light and a specular term, the silhouette is chamfered for a metal rim, and the halo is a cheap bloom pass.
- **550W is memory-only**: `save_session()` ignores the MOSS state entirely, and the connection animation, terminal layout and quote picker all have dedicated tests.
- **NASA is memory-only too**: the access gate, access code, LEO pass, orbit viewport and telemetry never enter the session file; the password flow, grant animation, visual dashboard and English rendering are covered by tests.
- **The A-share terminal is a pure renderer**: the same state and tick always produce the same frame, quotes are simulated in memory, and nothing touches the network or the session file.
- **Test coverage**: 138 tests over parsing, evaluation, formatting, unit conversion, fractions, scientific notation, interaction, plotting, persistence, easter eggs, the AI channel config, both languages, many terminal sizes, the bytes actually written to the terminal (replayed through a tiny VT emulator), the .deb writer and the macOS/Termux seams (artifact naming, clipboard backends) — run on Ubuntu, Windows, macOS arm64 and macOS Intel in CI.

## Files

```
cui-calculator/
├─ calculator.py        # everything, UI included (zh + en)
├─ test_calculator.py   # unittest suite, standard library only
├─ main.py              # Android / touch entry point (Kivy)
├─ mobile_core.py       # touch core: session, keypad, AI settings (no Kivy)
├─ mobile_theme.py      # touch palette and typography
├─ test_mobile.py       # touch-core test suite
├─ buildozer.spec       # python-for-android packaging config
├─ build_exe.py         # builds both release binaries for the host OS
├─ build_deb.py         # packs the Linux binaries into a Debian .deb
├─ install.sh           # Linux / macOS per-user installer / uninstaller
├─ install-termux.sh    # Android (Termux) installer / uninstaller
├─ assets/              # launcher icon + subset CJK font (OFL)
├─ tools/               # font subsetting, icon rendering, desktop preview
├─ run-calculator.bat   # Windows launcher, Chinese UI
├─ run-calculator-en.bat# Windows launcher, English UI
├─ .github/workflows/build.yml # CI: tests, APK build, release on tag
├─ LICENSE              # MIT
├─ README.md            # English
└─ README.zh.md         # 简体中文
```

## License

[MIT License](LICENSE) © 2026 cotro1

## Changelog

### 1.17

- **macOS disk images**: releases now carry `NEBULA_CALC-<version>-macos-<arch>.dmg` next to the bare binaries — both language builds, a `.command` launcher for each, a bilingual `How to open.txt` and the app icon. Double-click the launcher: it picks the binary that matches the host, clears the quarantine flag and opens Terminal. No `.app` bundle — the program *is* a terminal UI, and a bundle would only add a window shell and a second signature to break. CI mounts each image and re-lists its contents, so a truncated dmg cannot reach a release.
- **Signed release APKs**: the Android build is a real `release` build signed with the project keystore (kept in CI secrets) instead of `buildozer android debug`. One stable signing identity across versions means an update installs over the previous build, and store frontends that verify signing keys (Komi Store and friends) can offer in-place updates instead of asking for a reinstall. The asset ships as `nebula-calc-<version>-arm64-v8a.apk`, and CI checks it with `apksigner --print-certs` before uploading.
- Desktop binaries, the `.deb` and the app itself are unchanged apart from the version bump.

### 1.16

- **The entry line now uses the system keyboard**: that row above the result panel used to be plain text with no tap target at all. It is a real `TextInput` now — one tap brings up the phone's keyboard, with your IME, your layout and your suggestions; every character it produces goes straight into the session buffer and the preview result follows. The drawn keypad still works and writes the same buffer. While the system keyboard is up the keypad collapses and the log takes the whole screen; blur restores it.
- **Four skins**: `NEBULA` (modern minimal dark), `HUD` (grid, scanlines, glowing edges), `FROST` (background bokeh, translucent layers) and `DAY` (light minimal). The swatches at the top of the settings sheet rebuild the UI on tap and the choice persists in `prefs.json`.
- **A real bold face**: the bundled subset went from one weight to two (Regular / Bold); titles and results use 700, body copy 400, so hierarchy no longer relies on font size alone. `tools/make_font.py` takes `--style regular|bold`.
- **Three keycap tiers**: number, operator and function keys now differ in both fill and ink; the equals key gets its own 26sp size; the result sits in its own card instead of floating on the backdrop.
- **22 missing English strings** for the mobile shell, plus a scan test: every `t("中文")` literal in `main.py` must exist in `EN_TEXT`, so an English build cannot leak Chinese.
- Test count grew from 184 to 189.

### 1.15

- **Android APK**: `main.py` + `mobile_core.py` + `mobile_theme.py` form a Kivy app that `buildozer.spec` turns into an `arm64-v8a` APK via python-for-android. A new `android` CI job ships it alongside the desktop binaries.
- **One engine, two bodies**: `mobile_core.py` imports `calculator` and calls the same `calc()` / `normalize()` / `fmt_number()`. There is no second parser; `test_calculator` and `test_mobile` both run in CI so the two builds cannot drift.
- **Touch-first UI**: dark terminal styling, a scrollback pane and a two-page keypad (basic / scientific). The entry line opens the system keyboard for long expressions. `ANS`, `±`, angle mode and `M+`/`MR`/`MC` all have keys.
- **550W rebuilt for touch**: same handshake script and refusal odds, revealed with a typewriter; once linked the composer talks to MOSS over the same AI channel.
- **Mobile AI settings**: `base` / `model` / `api key` with a *save and test* button that makes one real request. The key is stored in the app's private directory, never in logs.
- **Font subsetting**: Noto Sans SC (OFL) cut down to GB2312 + maths symbols + icon ranges, 8.1 MB → 1.98 MB. Reproducible with `tools/make_font.py`; dropping `U+0020` while subsetting turns every space into a tofu box, which is noted in the script.
- CI test count grew from 138 to 184.

### 1.14

- **macOS support**: `build_exe.py` emits `NEBULA_CALC-macos-arm64` / `-macos-x86_64` (plus the English pair) on Darwin; `install.sh` skips the Linux `.desktop` entry there and suggests a shell alias instead. Clipboard uses the built-in `pbcopy` / `pbpaste`.
- **Android (Termux) support**: `install-termux.sh` installs the source into `$HOME/.local/share/nebula-calc` and writes launchers into `$PREFIX/bin`, with a guard that refuses to run on a desktop. The clipboard is wired to `termux-clipboard-get` / `termux-clipboard-set` and degrades quietly when Termux:API is missing.
- CI grew from two platforms to four: `ubuntu-latest`, `windows-latest`, `macos-15` (Apple Silicon) and `macos-15-intel` (GitHub retired `macos-13`). A release now ships six binaries plus the deb.
- macOS keeps the whole feature set — true colour, the `?1049h` alternate screen, raw keys, plots, easter eggs, the AI channel — with `/bin/sh` instead of the Windows shell as the escalation target.

### 1.13

- **Fixes the flicker and the shifted picture on big-screen panels** (HiteVision and similar). Every frame used to be "cursor home + rewrite the whole screen", three to six times a second, and relied on the terminal treating a bare LF as CRLF — true in the Windows console, not in an Android/embedded terminal, where LF moves down without returning to column 1. The result was a picture that drifted sideways and scrolled itself upward.
- Each row is now written at an **absolute cursor position** (`CSI row;1H`), clipped to `cols - 1` cells and finished with `EL`, so the terminal can never auto-wrap — and therefore can never push the frame up by a line.
- **Only changed rows are repainted.** An idle calculator writes nothing at all; the MOSS spinner or the NASA orbits touch just the rows that really moved, instead of flashing the whole screen.
- A window smaller than 40×16 is **clipped to its real size** instead of being drawn on a 40×16 canvas that overflows the screen.
- Dropped the `DECAWM` disable sequence, which some embedded terminals mis-parse.
- Eight new tests (132 in total), including a tiny VT100 emulator that replays the actual bytes and asserts zero wraps, zero scrolling, an exact line-by-line picture, and no repaint for unchanged rows.

### 1.12

- The 550W terminal in ordinary (unescalated) mode now doubles as an AI channel: with an API key configured, plain text is a question for MOSS, answers appear line by line, requests run on a background thread and the UI stays responsive. Without a key it just hints how to configure one — the "insufficient privileges" refusal is gone.
- New `ai` command family: `ai` reports status, `ai key` stores a key (masked prompt, accepts `^V`), `ai base` / `ai model` switch endpoint and model, `ai test` probes the channel, `ai reset` wipes it.
- Free text without a key no longer answers `[DENY] insufficient privileges`; it simply says how to configure the channel, and `ai` repeats the hint next to `API KEY · not set`.
- Status now states `API KEY · not set` plus how to fix it, and the endpoint line shows the base you configured instead of the derived `/chat/completions` URL.
- Works with any OpenAI-compatible endpoint (DeepSeek, Moonshot, Zhipu, OpenAI, local Ollama); defaults to `https://api.deepseek.com/v1` + `deepseek-chat`. `NEBULA_AI_KEY`, `NEBULA_AI_BASE` and `NEBULA_AI_MODEL` override the config file.
- The key is stored in `~/.nebula-calc/ai.json` (mode `600` on POSIX), only ever printed masked, and never written to the session file or the message history.
- `build_deb.py` packs the Linux binaries into `nebula-calc_1.12_amd64.deb`: one install gives you both `nebula-calc` / `nebula-calc-en`, a desktop entry and an icon, with `libc6` as the only dependency. CI installs the package, runs `--version` / `--demo` and removes it again.
- Both language builds stay in sync; 27 new tests (124 in total) cover config precedence, masking, request shape, HTTP/transport failures, row-by-row reveal, the busy animation, frame-width fitting, the unconfigured-status hint, plus the .deb member order, control fields, md5sums and install paths.

### 1.11

- New `stock` easter egg (also `a股` / `股市`): an A-share market terminal with the red-up / green-down convention, an index strip, a watchlist, intraday sparklines, rolling news, a leek index, sector heat and a breadth bar.
- `Enter` opens a per-stock detail view: an area-chart intraday curve, a five-level order book with depth bars, day high/low, amplitude, volume, turnover rate and P/E.
- Keys: `↑↓` select, `←→` page, `Enter` detail, `Esc` steps back; the state is memory-only and a restart brings back the calculator.
- The layout adapts to the terminal: narrow windows fold the index strip into two rows and show fewer names, wide ones lengthen the sparklines; numeric columns are right-aligned, the header gets a bright colour and a rule, rows are zebra-striped, and overall contrast was raised.
- Six new tests (97 in total) cover triggers, multi-size rendering, the up/down colour values, the detail view and a Chinese-free English UI.

### 1.10

- **Linux support**: Windows and Linux run identical features from the same `calculator.py`, with no platform branches leaking into the UI layer.
- The input layer takes the POSIX path on Linux/macOS: `termios` raw mode plus `select`, so arrows, `Home`/`End`/`PgUp`/`PgDn`, `Delete`, `F1`–`F8` and `^A`–`^W` all work. Multi-byte UTF-8 (Chinese, box drawing, braille plots) is assembled on byte boundaries and never split mid-character.
- Mouse clicks (selecting a satellite in the NASA console) use standard SGR reports (`ESC [ < b ; x ; y M`); reporting is switched off and the terminal restored on exit.
- Clipboard falls back through `wl-copy` → `xclip` → `xsel` → `pbcopy`; when none is installed the calculator degrades silently and only `^V` / F5 do nothing.
- Session file lives in `%APPDATA%\NebulaCalc` on Windows and `$XDG_STATE_HOME/nebula-calc` (falling back to `~/.local/state`) on Linux.
- New `install.sh`: copies to `~/.local/share/nebula-calc`, drops `nebula-calc` (Chinese) and `nebula-calc-en` (English) launchers into `~/.local/bin`, adds a desktop entry, and removes everything with `--uninstall` — no sudo at any point.
- `build_exe.py` now builds for the host OS: `.exe` on Windows, `NEBULA_CALC-linux-x86_64` on Linux with the executable bit set. PyInstaller does not cross-compile.
- New GitHub Actions workflow: the same 91 tests run on both `ubuntu` and `windows`, and a `v*` tag makes each platform build its own binary before they are published as one release.
- The 550W `sudo` escalation runs `sh -c` on Linux, with the prompt switching from `PS >` to `$ `.

### 1.9

- New easter egg: type `nasa` for a near-Earth-orbit access portal, then step into a fake mission console.
- The portal has a NASA block wordmark, a mission-operator card and a masked access code (`nasa`); wrong codes are rejected in place, `Esc` returns and `^C` exits.
- A short `ACCESS GRANTED` transition leads into `LEO MISSION CONTROL`: an animated orbit viewport (Earth, three nested orbital tracks, seven spacecraft drifting slowly along separate lanes, stars), live altitude/velocity/signal/pass/inclination/solar gauges, an S-band signal waterfall, ground-station AOS/LOS data and a command terminal.
- Satellites can be clicked for per-spacecraft details; markers never overlap.
- NASA gate and console state remain memory-only and never enter the session file; restarting restores the calculator.
- New app icon (four-point sparkle) wired into both Windows builds.
- Thirteen new tests (91 in total).

### 1.7

- **Unit conversion**: `:unit 10 km mi` across twelve families — length, mass, time, area, volume, speed, data, angle, pressure, energy, power and temperature. `10km mi`, `10 km to mi` and Chinese unit names (`公里`, `摄氏度`) all work; temperature handles the C/F/K offsets.
- **Decimal to fraction**: `:frac 0.75` → `3/4`, with a mixed number when readable and an honest `≈` for irrationals.
- **Scientific notation**: `:sci 1.23e10` → `1.23 × 10^10`; big integers keep every digit instead of round-tripping through a float.
- Conversions land in `ans` and history, so the result can be reused by the next expression.
- Ten new tests (78 in total).

### 1.6

- New easter egg: type `god` to summon a rotating 3D golden cross, rendered for real — point cloud, z-buffer, per-face shading, bevelled rim, soft halo — captioned in both languages and skippable with any key.
- Six new tests: trigger routing, silhouette shape, tiny terminals, rotation shading, English caption and backdrop restoration (68 in total).

### 1.5

- **Bilingual UI**: `--lang en` / `NEBULA_LANG=en` switches the entire interface, both easter eggs, MOSS quotes and *The Inferno* to English; Chinese remains the default and its strings are unchanged.
- Translation is a table lookup (`EN_TEXT`) over strings that stay written in Chinese at their call sites, so both languages share one layout engine.
- Added `README.en.md` and `run-calculator-en.bat`.
- Help output (`--help`) now follows the selected language and documents `--lang`.

### 1.4

- `550w` became a four-act sequence: access warning → boot sequence → handshake progress → authorisation, complete with the occasional stall.
- `sudo` superuser mode in the MOSS terminal (password `550w`); a wrong password flashes `ACCESS DENIED / IP ADDRESS LOGGED / ADDED TO ANOMALY BLACKLIST`, kicks you back and locks the link for the session.
- The MOSS terminal is wired to the real local PowerShell: escalated commands run and echo line by line, with `help` / `clear` / `exit` built in.
- Fixed typed characters not being echoed in the terminal.
- Added an MIT licence; tests grew to 55.

### 1.3

- Added the `550w` / MOSS egg: fake uplink progress, the 550W banner and the terminal panel.
- MOSS mode hides the history and expression panels, prints one random quote, and drops the `BaiduBaidu` watermark.
- The egg lives only in the current process and is never written to the session file.
- Tests grew to 51.

### 1.2

- Added graph mode: `F6` toggles it, type any expression in `x` to plot live.
- Braille rendering, automatic x range and y scaling that survives `1/x` and `tan(x)` poles.
- `PgUp/PgDn` zoom plus `:plot`, `:range`, `:resetgraph` and `:calc`.
- Plot function, range and mode persist with the session; `F5` copies `f(x)` in graph mode.
- Plot errors (unknown function, syntax, undefined points) are reported in the panel.
- Tests grew to 43.

### 1.1

- Fixed `log2()` / `log10()` / `atan2()` being split by implicit multiplication.
- Fixed `√(16)+∛(27)+…` swallowing following terms through doubled brackets.
- All arithmetic and type errors are converted to friendly messages — no tracebacks can escape the UI.
- Added `root ncr npr comb perm mod clamp lerp sec csc cot asinh acosh atanh log1p expm1 gamma erf erfc degrees radians` and the constant `phi`.
- Added cross-session persistence for history / memory / angle / `ans`, plus `--no-save`.
- Added `Ctrl+V` paste and `F5` copy.
- Shorter windows drop history rows and merge hints; borders still fit at 40 columns.
- The UI reflows on terminal resize without needing a keypress.
- Added `test_calculator.py` with 36 tests.
