#!/usr/bin/env bash
# Virtual Mouse installer for Mac and Linux (current user only).
#   1. checks your computer (Apple Silicon Mac, or 64-bit Intel/AMD Linux)
#   2. Linux: installs the few system packages it needs (asks for your password once)
#   3. finds Python 3.9 or newer (Mac: installs Python 3.12 with Homebrew if you have it)
#   4. installs the Python libraries in requirements.txt into a private folder (.venv) here
#   5. downloads the MediaPipe hand-tracking model from Google and verifies its SHA-256 fingerprint
#   6. adds a "Virtual Mouse" launcher (Linux: app menu + desktop, Mac: desktop)
# Run from this folder:  bash install.sh
set -euo pipefail
cd "$(dirname "$0")"
DIR="$(pwd)"
MODEL_URL="https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_SHA256="fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"

step() { printf '\n\033[1;36m== %s\033[0m\n' "$1"; }
fail() { printf '\n\033[1;31m%s\033[0m\n' "$1"; exit 1; }

OS="$(uname -s)"; ARCH="$(uname -m)"

# ---- 1. computer --------------------------------------------------------------
step "Checking your computer"
if [ "$OS" = "Darwin" ]; then
    [ "$ARCH" = "arm64" ] || fail "Sorry: Google's hand-tracking library (MediaPipe) only runs on Apple Silicon Macs (M1 or newer), not on Intel Macs."
    echo "Mac with Apple Silicon: OK"
elif [ "$OS" = "Linux" ]; then
    [ "$ARCH" = "x86_64" ] || fail "Sorry: Google's hand-tracking library (MediaPipe) only runs on 64-bit Intel/AMD (x86_64) Linux."
    echo "Linux x86_64: OK"
else
    fail "This installer is for Mac and Linux. On Windows, use install.bat."
fi

# ---- 2. Linux system packages ---------------------------------------------------
if [ "$OS" = "Linux" ]; then
    step "Installing system packages (Python, camera and graphics libraries)"
    SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
    if command -v apt-get >/dev/null; then
        echo "Running: apt-get install python3 python3-venv libgl1 libglib2.0-0 libegl1 (asks for your password)"
        $SUDO apt-get update -qq
        $SUDO apt-get install -y -qq python3 python3-venv libgl1 libglib2.0-0 libegl1
    elif command -v dnf >/dev/null; then
        echo "Running: dnf install python3 mesa-libGL mesa-libEGL glib2 (asks for your password)"
        $SUDO dnf install -y -q python3 mesa-libGL mesa-libEGL glib2
    elif command -v pacman >/dev/null; then
        echo "Running: pacman -S python mesa glib2 (asks for your password)"
        $SUDO pacman -S --needed --noconfirm python mesa glib2
    elif command -v zypper >/dev/null; then
        echo "Running: zypper install python3 Mesa-libGL1 Mesa-libEGL1 glib2 (asks for your password)"
        $SUDO zypper --non-interactive install python3 Mesa-libGL1 Mesa-libEGL1 glib2
    else
        echo "Unknown package manager: make sure Python 3 (with venv) and the OpenGL libraries are installed."
    fi
fi

# ---- 3. Python ------------------------------------------------------------------
step "Looking for Python 3.9 or newer"
ok_python() { "$1" -c 'import sys, venv; sys.exit(0 if (3, 9) <= sys.version_info[:2] else 1)' >/dev/null 2>&1; }
PY=""
for cand in python3.12 python3.11 python3.13 python3.10 python3.14 python3; do
    for p in "$(command -v "$cand" 2>/dev/null)" "/opt/homebrew/bin/$cand"; do
        if [ -n "$p" ] && [ -x "$p" ] && ok_python "$p"; then PY="$p"; break 2; fi
    done
done
if [ -z "$PY" ] && [ "$OS" = "Darwin" ]; then
    if command -v brew >/dev/null || [ -x /opt/homebrew/bin/brew ]; then
        BREW="$(command -v brew || echo /opt/homebrew/bin/brew)"
        echo "Installing Python 3.12 with Homebrew..."
        "$BREW" install python@3.12
        PY="$("$BREW" --prefix)/bin/python3.12"
    else
        fail "Python 3.9 or newer was not found. Install Python 3.12 from https://www.python.org/downloads/macos/ (the 'macOS 64-bit universal2 installer'), then run this command again."
    fi
fi
[ -n "$PY" ] || fail "Python 3.9 or newer was not found. Install python3 with your package manager, then run this command again."
echo "Using $PY ($("$PY" --version))"

# ---- 4. libraries ---------------------------------------------------------------
step "Installing libraries (mediapipe, opencv...) into $DIR/.venv"
[ -x "$DIR/.venv/bin/python" ] || "$PY" -m venv "$DIR/.venv"
"$DIR/.venv/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade pip
"$DIR/.venv/bin/python" -m pip install --disable-pip-version-check -r "$DIR/requirements.txt" \
    || fail "Installing the libraries failed (see the messages above)."

# ---- 5. hand-tracking model -----------------------------------------------------
step "Getting the hand-tracking model"
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
MODEL="$DIR/hand_landmarker.task"
if [ ! -f "$MODEL" ] || [ "$(sha "$MODEL")" != "$MODEL_SHA256" ]; then
    echo "Downloading from Google: $MODEL_URL"
    curl -fL --progress-bar -o "$MODEL.download" "$MODEL_URL" || fail "Download failed. Check your internet connection and try again."
    if [ "$(sha "$MODEL.download")" != "$MODEL_SHA256" ]; then
        rm -f "$MODEL.download"
        fail "The downloaded model's fingerprint does not match. Not using it."
    fi
    mv "$MODEL.download" "$MODEL"
fi
echo "Model OK (SHA-256 verified)"

# ---- 6. launcher ----------------------------------------------------------------
step "Adding the Virtual Mouse launcher"
# the app's old name was Hand Windows: remove its launchers
rm -f "$HOME/Desktop/Hand Windows.command" "$HOME/Desktop/hand-windows.desktop" \
      "$HOME/.local/share/applications/hand-windows.desktop" "$DIR/hand-windows"
cat > "$DIR/virtual-mouse" <<EOF
#!/bin/sh
# Starts Virtual Mouse (made by install.sh)
cd "$DIR" && exec "$DIR/.venv/bin/python" "$DIR/virtual_mouse.py" "\$@"
EOF
chmod +x "$DIR/virtual-mouse"
if [ "$OS" = "Darwin" ]; then
    LAUNCHER="$HOME/Desktop/Virtual Mouse.command"
    printf '#!/bin/sh\n"%s/virtual-mouse"\n' "$DIR" > "$LAUNCHER"
    chmod +x "$LAUNCHER"
    echo "  $LAUNCHER"
else
    APPS="$HOME/.local/share/applications"; mkdir -p "$APPS"
    cat > "$APPS/virtual-mouse.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Virtual Mouse
Comment=Control your computer with hand gestures through the webcam
Exec="$DIR/virtual-mouse"
Icon=$DIR/virtual_mouse.png
Terminal=false
Categories=Utility;
EOF
    echo "  $APPS/virtual-mouse.desktop (app menu)"
    DESK="$(command -v xdg-user-dir >/dev/null && xdg-user-dir DESKTOP || echo "$HOME/Desktop")"
    if [ -d "$DESK" ]; then
        cp "$APPS/virtual-mouse.desktop" "$DESK/virtual-mouse.desktop"
        chmod +x "$DESK/virtual-mouse.desktop"
        command -v gio >/dev/null && gio set "$DESK/virtual-mouse.desktop" metadata::trusted true 2>/dev/null || true
        echo "  $DESK/virtual-mouse.desktop (desktop)"
    fi
fi

printf '\n\033[1;32mDone!\033[0m '
if [ "$OS" = "Darwin" ]; then
    echo "Double-click 'Virtual Mouse' on your desktop, or run: $DIR/virtual-mouse"
    echo "The first time, macOS asks to allow Terminal to use the camera and to control your computer"
    echo "(System Settings > Privacy & Security > Camera / Accessibility). Allow both, then start it again."
else
    echo "Open 'Virtual Mouse' from your app menu or desktop, or run: $DIR/virtual-mouse"
    if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then
        echo ""
        echo "Note: you are on a Wayland session, which doesn't let apps move the mouse or windows."
        echo "Log out, pick 'Ubuntu on Xorg' (gear icon on the login screen), log in, then start Virtual Mouse."
    fi
fi
echo "Hand control only works while its camera window is open. Press Q in that window to close it."
