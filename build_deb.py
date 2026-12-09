"""Package the frozen Linux binaries into a Debian ``.deb``.

    python build_deb.py            # uses dist/ from build_exe.py
    python build_deb.py --self-test

A ``.deb`` is an ``ar`` archive holding three members:

    debian-binary    the literal "2.0\\n"
    control.tar.gz   control metadata plus md5sums
    data.tar.gz      the files installed on disk

Everything is written by hand here (no ``dpkg-deb``), so the script runs on the
same Linux runner that just froze the binaries in CI, and the archive is
byte-for-byte reproducible apart from the embedded timestamp.

The payload carries both language builds: ``nebula-calc`` (Chinese) and
``nebula-calc-en`` (English), the same pair install.sh creates.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import os
import platform
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = Path(os.environ.get("NEBULA_DIST") or ROOT / "dist")
ICON = ROOT / "icon.png"

PACKAGE = "nebula-calc"
MAINTAINER = "cotro1 <cotro1@users.noreply.github.com>"
HOMEPAGE = "https://github.com/cotro1/nebula-calc"

# The frozen binary reports its own glibc floor (2.14 in practice); 2.17 keeps
# the dependency line meaningful for every supported distro.
GLIBC_FLOOR = "2.17"

ARCH = {
    "x86_64": "amd64",
    "amd64": "amd64",
    "aarch64": "arm64",
    "arm64": "arm64",
}

DESKTOP = """\
[Desktop Entry]
Type=Application
Version=1.0
Name=NEBULA CALC
Name[zh_CN]=NEBULA CALC
GenericName=Calculator
GenericName[zh_CN]=计算器
Comment=Terminal calculator with a live result line
Comment[zh_CN]=带实时结果行的终端计算器
Exec=nebula-calc
Icon=nebula-calc
Terminal=true
Categories=Utility;Calculator;
Keywords=calculator;math;terminal;tui;
Keywords[zh_CN]=计算器;数学;终端;
"""

COPYRIGHT = """\
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: nebula-calc
Source: {homepage}

Files: *
Copyright: 2026 cotro1
License: MIT

License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in all
 copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 SOFTWARE.
"""


def version() -> str:
    import calculator

    return calculator.VERSION


def stamp() -> int:
    """Build timestamp, clamped by SOURCE_DATE_EPOCH for reproducible builds."""
    raw = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if raw.isdigit():
        return int(raw)
    return int(time.time())


def host_arch() -> str:
    machine = platform.machine().lower()
    if machine in ARCH:
        return ARCH[machine]
    raise SystemExit(f"unsupported architecture: {machine}")


def changelog(version: str, when: int) -> bytes:
    names = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    tm = time.gmtime(when)
    date = f"{names[tm.tm_wday]}, {tm.tm_mday:02d} {months[tm.tm_mon - 1]} {tm.tm_year} {tm.tm_hour:02d}:{tm.tm_min:02d}:{tm.tm_sec:02d} +0000"
    body = (
        f"{PACKAGE} ({version}) unstable; urgency=medium\n"
        "\n"
        "  * Terminal calculator with a live result line, braille plots, unit\n"
        "    conversion and the 550W / NASA / stock easter eggs.\n"
        "\n"
        f" -- {MAINTAINER}  {date}\n"
    )
    return body.encode("utf-8")


def control_text(version: str, arch: str, size_kib: int) -> str:
    return (
        f"Package: {PACKAGE}\n"
        f"Version: {version}\n"
        f"Architecture: {arch}\n"
        f"Maintainer: {MAINTAINER}\n"
        f"Installed-Size: {size_kib}\n"
        "Section: utils\n"
        "Priority: optional\n"
        f"Depends: libc6 (>= {GLIBC_FLOOR})\n"
        f"Homepage: {HOMEPAGE}\n"
        "Description: full-screen terminal calculator with easter eggs\n"
        " A single-file calculator drawn as a terminal application: gradient\n"
        " banner, rounded panels, a live result line, cross-session history,\n"
        " braille dot-matrix function plots, unit conversion, fractions and\n"
        " memory keys.\n"
        " .\n"
        " It also hides a 550W terminal (with an optional OpenAI-compatible AI\n"
        " channel), a NASA near-Earth-orbit dashboard and a simulated A-share\n"
        " terminal. Both a Chinese and an English binary are installed.\n"
    )


# --------------------------------------------------------------------------
# tar / ar writers
# --------------------------------------------------------------------------


def _info(name: str, size: int, mode: int, when: int) -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.size = size
    info.mode = mode
    info.mtime = when
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    return info


def _add_bytes(tar: tarfile.TarFile, name: str, data: bytes, mode: int, when: int) -> None:
    tar.addfile(_info(name, len(data), mode, when), io.BytesIO(data))


def _add_file(tar: tarfile.TarFile, name: str, path: Path, mode: int, when: int) -> None:
    with path.open("rb") as handle:
        tar.addfile(_info(name, path.stat().st_size, mode, when), handle)


def _tar_gz(entries: list) -> bytes:
    """entries: (name, payload) where payload is bytes or a Path."""
    # Directory members come first, the way dpkg-deb lays an archive out.
    dirs = set()
    for name, _payload, _mode, _when in entries:
        parent = name.rsplit("/", 1)[0]
        while parent not in ("", ".", "./"):
            dirs.add(parent)
            parent = parent.rsplit("/", 1)[0]
    ordered = [(path, b"", 0o755, entries[0][3]) for path in sorted(dirs)]
    ordered += sorted(entries, key=lambda item: item[0])

    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.GNU_FORMAT) as tar:
        for name, payload, mode, when in ordered:
            if name in dirs:
                info = _info(name, 0, 0o755, when)
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif isinstance(payload, Path):
                _add_file(tar, name, payload, mode, when)
            else:
                _add_bytes(tar, name, payload, mode, when)
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:
        gz.write(raw.getvalue())
    return out.getvalue()


def _ar(members: list, when: int) -> bytes:
    """members: (name, payload) in the order Debian expects."""
    out = bytearray(b"!<arch>\n")
    for name, payload in members:
        if len(payload) % 2:
            payload += b"\n"
        header = (
            f"{name + '/':<16}"
            f"{when:<12}"
            f"{0:<6}"
            f"{0:<6}"
            f"{'100644':<8}"
            f"{len(payload):<10}"
            "`\n"
        )
        out += header.encode("ascii")
        out += payload
    return bytes(out)


# --------------------------------------------------------------------------
# packaging
# --------------------------------------------------------------------------


def binaries(dist: Path, arch: str) -> tuple[Path, Path]:
    suffix = "-linux-" + ("x86_64" if arch == "amd64" else "aarch64")
    zh = dist / ("NEBULA_CALC" + suffix)
    en = dist / ("NEBULA_CALC_EN" + suffix)
    for path in (zh, en):
        if not path.exists():
            raise SystemExit(f"missing frozen binary: {path}\nrun build_exe.py on Linux first")
    return zh, en


def build(version: str, dist: Path, arch: str, when: int) -> Path:
    zh, en = binaries(dist, arch)

    files: list = [
        ("./usr/bin/nebula-calc", zh, 0o755, when),
        ("./usr/bin/nebula-calc-en", en, 0o755, when),
        ("./usr/share/applications/nebula-calc.desktop", DESKTOP.encode("utf-8"), 0o644, when),
        ("./usr/share/doc/nebula-calc/copyright", COPYRIGHT.format(homepage=HOMEPAGE).encode("utf-8"), 0o644, when),
        ("./usr/share/doc/nebula-calc/changelog.Debian.gz", gzip.compress(changelog(version, when), mtime=0), 0o644, when),
    ]
    if ICON.exists():
        files.append(("./usr/share/icons/hicolor/256x256/apps/nebula-calc.png", ICON, 0o644, when))

    total = sum(
        (item[1].stat().st_size if isinstance(item[1], Path) else len(item[1])) for item in files
    )

    sums = []
    for name, payload, _mode, _when in files:
        if isinstance(payload, Path):
            digest = hashlib.md5(payload.read_bytes()).hexdigest()
        else:
            digest = hashlib.md5(payload).hexdigest()
        sums.append(f"{digest}  {name.lstrip('./')}")
    md5sums = ("\n".join(sums) + "\n").encode("utf-8")

    control = control_text(version, arch, max(1, total // 1024)).encode("utf-8")
    control_tar = _tar_gz(
        [
            ("./control", control, 0o644, when),
            ("./md5sums", md5sums, 0o644, when),
        ]
    )
    data_tar = _tar_gz(files)

    deb = _ar(
        [
            ("debian-binary", b"2.0\n"),
            ("control.tar.gz", control_tar),
            ("data.tar.gz", data_tar),
        ],
        when,
    )

    target = dist / f"{PACKAGE}_{version}_{arch}.deb"
    target.write_bytes(deb)
    return target


# --------------------------------------------------------------------------
# verification (also used by --self-test)
# --------------------------------------------------------------------------


def read_ar(blob: bytes) -> list:
    if not blob.startswith(b"!<arch>\n"):
        raise SystemExit("not an ar archive")
    pos = 8
    members = []
    while pos < len(blob):
        header = blob[pos : pos + 60]
        if len(header) < 60 or header[58:60] != b"`\n":
            raise SystemExit("broken ar member header")
        name = header[0:16].decode("ascii").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip())
        body = blob[pos + 60 : pos + 60 + size]
        members.append((name, body))
        pos += 60 + size + (size % 2)
    return members


def read_tar_gz(blob: bytes) -> dict:
    out = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for member in tar.getmembers():
            if member.isfile():
                handle = tar.extractfile(member)
                out[member.name] = (handle.read() if handle else b"", member.mode)
    return out


def inspect(path: Path) -> dict:
    members = read_ar(path.read_bytes())
    names = [name for name, _ in members]
    if names != ["debian-binary", "control.tar.gz", "data.tar.gz"]:
        raise SystemExit(f"unexpected member order: {names}")
    payload = dict(members)
    if payload["debian-binary"] != b"2.0\n":
        raise SystemExit("debian-binary is not 2.0")
    control = read_tar_gz(payload["control.tar.gz"])
    data = read_tar_gz(payload["data.tar.gz"])
    for required in ("Package", "Version", "Architecture", "Maintainer", "Description"):
        if required.encode() + b":" not in control["./control"][0]:
            raise SystemExit(f"control is missing {required}")
    if "./md5sums" not in control:
        raise SystemExit("control.tar.gz is missing md5sums")
    for line in control["./md5sums"][0].decode().splitlines():
        digest, name = line.split("  ", 1)
        entry = data.get("./" + name)
        if entry is None:
            raise SystemExit(f"md5sums lists a missing file: {name}")
        if hashlib.md5(entry[0]).hexdigest() != digest:
            raise SystemExit(f"md5 mismatch for {name}")
    if "./usr/bin/nebula-calc" not in data or "./usr/bin/nebula-calc-en" not in data:
        raise SystemExit("data.tar.gz is missing the binaries")
    return {
        "members": names,
        "control": control["./control"][0].decode(),
        "files": sorted(data),
        "size": path.stat().st_size,
    }


def self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        dist = Path(tmp)
        arch = host_arch()
        suffix = "-linux-" + ("x86_64" if arch == "amd64" else "aarch64")
        for base in ("NEBULA_CALC", "NEBULA_CALC_EN"):
            # A stand-in with the ELF magic so the layout is realistic.
            (dist / (base + suffix)).write_bytes(b"\x7fELF" + bytes(range(256)) * 64)
        target = build(version(), dist, arch, 1765330000)
        info = inspect(target)
        print("members :", ", ".join(info["members"]))
        print("files   :")
        for name in info["files"]:
            print("   ", name)
        print("size    :", info["size"], "bytes")
        print(info["control"])
        return 0


def main(argv: list) -> int:
    if "--self-test" in argv:
        return self_test()
    if os.name == "nt":
        raise SystemExit("a .deb needs ELF payloads: run this on Linux (CI does)")
    when = stamp()
    version_string = version()
    arch = host_arch()
    target = build(version_string, DIST, arch, when)
    info = inspect(target)
    print(f"{target.name}  {info['size'] / 1048576:.2f} MiB  {len(info['files'])} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
