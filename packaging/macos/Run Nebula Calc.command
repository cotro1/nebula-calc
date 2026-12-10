#!/bin/bash
# NEBULA CALC · macOS launcher (Chinese UI)
#
# Double-click this file to start the calculator in Terminal.
# If macOS refuses to open it, see "How to open.txt" next to this file.

cd "$(dirname "$0")" || exit 1

pick_binary() {
    local want="$1" candidate
    for candidate in "NEBULA_CALC-macos-$want" \
                     "NEBULA_CALC-macos-arm64" \
                     "NEBULA_CALC-macos-x86_64"; do
        if [ -f "$candidate" ]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

if ! bin=$(pick_binary "$(uname -m)"); then
    echo
    echo "找不到 NEBULA_CALC 可执行文件。"
    echo "请确认它和本启动器在同一个文件夹里（不要只把本文件拖出来）。"
    echo
    printf '按回车键关闭…'
    read -r _
    exit 1
fi

chmod +x "$bin" 2>/dev/null
xattr -d com.apple.quarantine "$bin" 2>/dev/null

exec "./$bin"
