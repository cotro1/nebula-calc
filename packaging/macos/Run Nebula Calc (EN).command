#!/bin/bash
# NEBULA CALC · macOS launcher (English UI)
#
# Double-click this file to start the calculator in Terminal.
# If macOS refuses to open it, see "How to open.txt" next to this file.

cd "$(dirname "$0")" || exit 1

pick_binary() {
    local want="$1" candidate
    for candidate in "NEBULA_CALC_EN-macos-$want" \
                     "NEBULA_CALC_EN-macos-arm64" \
                     "NEBULA_CALC_EN-macos-x86_64"; do
        if [ -f "$candidate" ]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

if ! bin=$(pick_binary "$(uname -m)"); then
    echo
    echo "NEBULA_CALC_EN binary not found."
    echo "Keep this launcher in the same folder as the binaries."
    echo
    printf 'Press Return to close…'
    read -r _
    exit 1
fi

chmod +x "$bin" 2>/dev/null
xattr -d com.apple.quarantine "$bin" 2>/dev/null

exec "./$bin"
