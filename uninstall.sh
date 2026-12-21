#!/usr/bin/env bash
# Removes the Hand Windows launchers and its private library folder (.venv).
# The app folder itself is left alone: delete it yourself if you no longer want it.
# Run from this folder:  bash uninstall.sh
cd "$(dirname "$0")"
for f in "$HOME/Desktop/Hand Windows.command" "$HOME/.local/share/applications/hand-windows.desktop" \
         "$HOME/Desktop/hand-windows.desktop" "$(xdg-user-dir DESKTOP 2>/dev/null)/hand-windows.desktop" \
         "./hand-windows"; do
    [ -e "$f" ] && rm -f "$f" && echo "removed $f"
done
[ -d .venv ] && rm -rf .venv && echo "removed $(pwd)/.venv (the libraries)"
echo "Hand Windows launchers removed. You can now delete this folder: $(pwd)"
