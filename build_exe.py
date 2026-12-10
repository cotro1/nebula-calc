"""Build the self-contained binaries that ship in GitHub Releases.

    python build_exe.py

Produces two single-file binaries for the host platform:

    Windows:  dist/NEBULA_CALC.exe       dist/NEBULA_CALC_EN.exe
    Linux:    dist/NEBULA_CALC-linux-x86_64
              dist/NEBULA_CALC_EN-linux-x86_64
    macOS:    dist/NEBULA_CALC-macos-arm64
              dist/NEBULA_CALC_EN-macos-arm64   (x86_64 hosts: ...-x86_64)

Both are the same program. The English build only sets NEBULA_LANG=en before
entering main(), so --lang still overrides it on the command line.

PyInstaller cannot cross-compile, so run this on the OS you want to target.
The release workflow does exactly that, once per platform.
"""

from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# NEBULA_DIST lets CI or a local build point at a clean directory when the
# default one holds binaries that are still locked.
DIST = Path(os.environ.get("NEBULA_DIST") or ROOT / "dist")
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

_ARCH = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "aarch64": "aarch64",
    "arm64": "aarch64",
}

# Apple spells its architectures differently from the ELF world, and the
# downloaded file has to say "arm64" to match what `uname -m` prints there.
_MAC_ARCH = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "aarch64": "arm64",
    "arm64": "arm64",
}


def artifact_suffix() -> str:
    """Suffix that makes a downloaded binary self-explanatory."""
    if os.name == "nt":
        return ".exe"
    machine = platform.machine().lower()
    if sys.platform == "darwin":
        return "-macos-" + _MAC_ARCH.get(machine, machine or "unknown")
    return "-linux-" + _ARCH.get(machine, machine or "unknown")


def run(argv: list[str]) -> None:
    print(">>", shlex.join(argv), flush=True)
    subprocess.run(argv, check=True, cwd=ROOT)


def build(base: str, script: Path, work: Path) -> Path:
    name = base + artifact_suffix()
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
    # .ico icons are a Windows resource; embedding one in a Linux build does
    # nothing, so only pass it where the OS can actually use it.
    if ICON.exists() and os.name == "nt":
        argv += ["--icon", str(ICON)]
    argv.append(str(script))
    run(argv)
    target = DIST / name
    if not target.exists():
        raise SystemExit(f"build failed: {target} is missing")
    if os.name != "nt":
        target.chmod(0o755)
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
        print(f"   {path.name:34s} {path.stat().st_size / 1048576:6.2f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
