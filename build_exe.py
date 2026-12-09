"""Build the Windows executables that ship in GitHub Releases.

    python build_exe.py

Produces two self-contained binaries:

    dist/NEBULA_CALC.exe      Chinese UI by default
    dist/NEBULA_CALC_EN.exe   English UI by default

Both are the same program. The English build only sets NEBULA_LANG=en before
entering main(), so --lang still overrides it on the command line.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
ICON = ROOT / "icon.ico"

# Entry point for the English build. Kept as a stub so calculator.py stays a
# single source of truth and never grows a build-only branch.
EN_ENTRY = '''\
import os
import sys

os.environ.setdefault("NEBULA_LANG", "en")

import calculator

if __name__ == "__main__":
    sys.exit(calculator.main())
'''


def run(argv: list[str]) -> None:
    print(">>", subprocess.list2cmdline(argv), flush=True)
    subprocess.run(argv, check=True, cwd=ROOT)


def build(name: str, script: Path, work: Path) -> Path:
    argv = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--console",
        "--noconfirm",
        "--name",
        name,
        "--distpath",
        str(DIST),
        "--workpath",
        str(work),
        "--specpath",
        str(work),
        "--paths",
        str(ROOT),
        "--hidden-import",
        "calculator",
    ]
    if ICON.exists():
        argv += ["--icon", str(ICON)]
    argv.append(str(script))
    run(argv)
    target = DIST / f"{name}.exe"
    if not target.exists():
        raise SystemExit(f"build failed: {target} is missing")
    return target


def main() -> int:
    if shutil.which("python") is None and not sys.executable:
        raise SystemExit("no Python interpreter available")

    DIST.mkdir(exist_ok=True)
    (BUILD / "en").mkdir(parents=True, exist_ok=True)

    en_entry = BUILD / "en" / "_en_entry.py"
    en_entry.write_text(EN_ENTRY, encoding="utf-8")

    zh = build("NEBULA_CALC", ROOT / "calculator.py", BUILD / "zh")
    en = build("NEBULA_CALC_EN", en_entry, BUILD / "en")

    for path in (zh, en):
        print(f"   {path.name:22s} {path.stat().st_size / 1048576:6.2f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
