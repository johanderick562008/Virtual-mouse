#!/usr/bin/env bash
# Removes the Virtual Mouse launchers and its private library folder (.venv).
# The app folder itself is left alone: delete it yourself if you no longer want it.
# Run from this folder:  bash uninstall.sh
cd "$(dirname "$0")"
for f in "$HOME/Desktop/Virtual Mouse.command" "$HOME/.local/share/applications/virtual-mouse.desktop" \
         "$HOME/Desktop/virtual-mouse.desktop" "$(xdg-user-dir DESKTOP 2>/dev/null)/virtual-mouse.desktop" \
         "$HOME/Desktop/Hand Windows.command" "$HOME/.local/share/applications/hand-windows.desktop" \
         "$HOME/Desktop/hand-windows.desktop" "./hand-windows" "./virtual-mouse"; do
    [ -e "$f" ] && rm -f "$f" && echo "removed $f"
done
[ -d .venv ] && rm -rf .venv && echo "removed $(pwd)/.venv (the libraries)"
echo "Virtual Mouse launchers removed. You can now delete this folder: $(pwd)"
