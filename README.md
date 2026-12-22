# ✋ Virtual Mouse

**Control your computer with hand gestures through your webcam, inspired by Apple Vision Pro. Windows, Mac and Linux.**

> 🧪 **This is the `mac-linux` branch:** it adds **Mac and Linux** support (experimental) and one-line installs. The Windows app here is the same as on `main`. See [Which computers work](#-which-computers-work).

Move the cursor with your open hand, pinch to click, pinch and move to drag windows, scroll with a thumbs up or a peace sign, swipe the peace sign to go back or forward, control music and volume with the 🤟 sign, make a fist to minimize, and pinch with both hands to resize a window. Works across all your monitors. No extra hardware is needed: any normal laptop webcam works.

- 🔒 **Private:** everything runs on your own computer. No internet connection, no account, no images saved. See [Privacy & security](#-privacy--security).
- ▶️ **Only when you want it:** hand control only works while the app is open. Close it, and the webcam turns off and nothing keeps running.
- 🖐️ **Tuned on real hands:** the gesture limits were tuned on recordings of real hands, including fast "tap" pinches, slow pinches, drags, and gestures with the palm or the back of the hand towards the camera.

---

## 📥 Install (one line, copy and paste)

You need a **webcam**. The installer gets everything else (Python, libraries, the hand-tracking model).

### 🪟 Windows 10 / 11

Open **Command Prompt**: press `Win`, type **cmd**, press Enter. Paste this line and press Enter:

```bat
cd /d %USERPROFILE% && curl -L -o Virtual-mouse.zip https://github.com/johanderick562008/Virtual-mouse/archive/refs/heads/mac-linux.zip && tar -xf Virtual-mouse.zip && del Virtual-mouse.zip && cd Virtual-mouse-mac-linux && install.bat
```

Then open **Virtual Mouse** from the Start menu or the desktop icon.

### 🍎 Mac (Apple Silicon: M1, M2, M3, M4…)

Open **Terminal** (press `Cmd + Space`, type **Terminal**, press Enter). Paste this line and press Enter:

```bash
cd ~ && curl -L https://github.com/johanderick562008/Virtual-mouse/archive/refs/heads/mac-linux.tar.gz | tar -xz && cd Virtual-mouse-mac-linux && bash install.sh
```

Then double-click **Virtual Mouse** on your desktop. The first time, macOS asks to let **Terminal** use the **camera** and **control your computer** (Accessibility): allow both, then start it again.

### 🐧 Linux (Ubuntu, Debian, Fedora, Mint, Arch…, 64-bit)

Open a **terminal** (`Ctrl + Alt + T` on Ubuntu). Paste this line and press Enter. It asks for your password once, to install a few system packages:

```bash
cd ~ && curl -L https://github.com/johanderick562008/Virtual-mouse/archive/refs/heads/mac-linux.tar.gz | tar -xz && cd Virtual-mouse-mac-linux && bash install.sh
```

Then open **Virtual Mouse** from your app menu or desktop. **Ubuntu / Fedora users:** pick the **"Xorg"** session at the login screen (see [Which computers work](#-which-computers-work)).

<details>
<summary>What the installers do (read them first if you like)</summary>

**Windows** ([`install.bat`](install.bat) → [`install.ps1`](install.ps1)), for your user only, no administrator rights:
1. **Python:** finds Python 3.9–3.12. If there is none, installs **Python 3.12 for your user** (python.org's official package, through Windows' `winget`).
2. **Libraries:** installs the libraries in [`requirements.txt`](requirements.txt): MediaPipe, OpenCV and pywin32.
3. **Model:** downloads Google's hand-tracking model from Google's official server and **checks its SHA-256 fingerprint**. If it doesn't match exactly, it refuses to use it.
4. **Shortcuts:** adds **Virtual Mouse** to your Start menu and desktop.

`curl` and `tar` come with Windows 10 and 11. `-ExecutionPolicy Bypass` (inside `install.bat`) only applies to that one installer run and doesn't change your PC's settings.

**Mac / Linux** ([`install.sh`](install.sh)):
1. **Checks your computer:** Apple Silicon Mac or 64-bit Intel/AMD Linux.
2. **Linux only:** installs Python, `venv` and the OpenGL / GLib libraries OpenCV needs, with your package manager (`apt`, `dnf`, `pacman` or `zypper`). This is the only step that uses `sudo`.
3. **Python:** finds Python 3.9 or newer. On a Mac without it, installs Python 3.12 with Homebrew, or tells you where to get it.
4. **Libraries:** installs [`requirements.txt`](requirements.txt) into a private folder (`.venv`) inside the app folder, so nothing else on your computer changes.
5. **Model:** the same verified download as on Windows.
6. **Launcher:** Mac: **Virtual Mouse** on your desktop. Linux: **Virtual Mouse** in your app menu and on your desktop.

**With git:** `git clone -b mac-linux https://github.com/johanderick562008/Virtual-mouse.git`, then run `install.bat` (Windows) or `bash install.sh` (Mac / Linux) in that folder.
</details>

### 🖥️ Which computers work

| | Status | Notes |
|---|---|---|
| **Windows 10 / 11** | ✅ Tested | Everything works |
| **Mac, Apple Silicon** | 🧪 Experimental, not yet tested on a real Mac | Everything is written for it: cursor, clicks, drag, scroll, media keys, back / forward (`Cmd+[` / `Cmd+]`, goes to the active app), minimize / maximize / snap / resize through Accessibility. Needs the camera and Accessibility permissions for Terminal |
| **Mac, Intel** | ❌ | Google's hand-tracking library (MediaPipe) no longer supports Intel Macs |
| **Linux, Xorg / X11** | 🧪 Experimental | Tested on a virtual X11 desktop with a real window manager: cursor, clicks, drag, scroll, back / forward, media keys, move / resize / snap / maximize / minimize all pass. Not yet tested with a real webcam on a Linux PC |
| **Linux, Wayland** | ⚠️ Log in with Xorg | Wayland (the default on new Ubuntu and Fedora) doesn't let any app move the mouse or other windows. On the login screen click your name, then the ⚙️ gear, pick **"Ubuntu on Xorg"** (or "GNOME on Xorg" / "Plasma (X11)"), and log in |

Tried it on a Mac or Linux? Please [open an issue](https://github.com/johanderick562008/Virtual-mouse/issues) and say what worked and what didn't.

---

## 🚀 Using it

1. Open **Virtual Mouse**. A small camera window appears and stays on top (on some Linux desktops it may not stay on top).
2. Sit about an arm's length from the webcam, with **good light on your hand** and your **palm facing the camera**.
3. The grey box in the camera window is the area that maps to your screen. The yellow dot is the centre of your palm, and it moves the cursor.
4. The camera window shows which gesture it sees (for example **PINCH** or **SCROLL UP**) and what it did (for example **Left click**).

| Key (click the camera window first) | Action |
|---|---|
| **P** | Pause / resume. Your normal mouse works while paused |
| **C** | Switch to the next camera, for example your phone. Your choice is remembered |
| **Q** or **Esc** | Quit. Closing the camera window also quits |

---

## 🖐️ Gesture manual

### Pointing and clicking
| Gesture | Action |
|---|---|
| ✋ **Open hand** or ☝️ **point with your index finger** | Move the cursor. It follows the centre of your palm |
| 🤏 **Quick pinch**: tap your thumb and index fingertips together | **Left click** |
| 🤏🤏 **Two quick pinches** | **Double click** |
| 🖖 **Three fingers up** (index, middle and ring straight, pinky down) | **Double click** |
| 🤘 **Rock sign**: index and pinky up | **Right click** |

### Dragging (like holding the mouse button)
| Gesture | Action |
|---|---|
| 🤏 **Pinch and hold** (about half a second) | Presses and **holds the left mouse button** where you pinched |
| 🤏➡️ **Pinch, then move your hand** | **Drags**: move windows by their title bar, files, text selections, sliders |
| 🖐️ **Open your fingers** | Lets go (drop) |

The cursor stays exactly where you pinched until your hand clearly moves. So a slow pinch that you release without moving is still a normal click, for example on taskbar icons.

### Windows
| Gesture | Action |
|---|---|
| ✊ **Fist** (all 5 fingers closed, thumb over the fingers), hold about 0.4 s | **Minimize** the window under the cursor |
| 🤙 **Thumb and pinky out**, other three fingers closed, hold about 0.3 s | **Maximize** the window under the cursor. Works with the palm *or* the back of your hand towards the camera |
| ✋⬅️ / ✋➡️ **Open palm, quick swipe left / right** | **Snap** the window to the left or right half of the screen |
| ✋⬆️ **Open palm, quick swipe up** | **Maximize** the window |

### Resizing with both hands
| Gesture | Action |
|---|---|
| 🤏 🤏 **Pinch with both hands** over a window, **pull them apart** | Make the window **bigger** |
| 🤏 🤏 Pinch with both hands, **push them together** | Make the window **smaller** |
| Squeeze it small, then **let go** | **Minimize** (the camera window shows "Release to MINIMIZE") |
| Stretch it to full screen, then **let go** | **Maximize** (shows "Release to MAXIMIZE") |

### Scrolling
| Gesture | Action |
|---|---|
| 👍 **Thumbs up** (other fingers folded) | **Scroll up** the window under the cursor. Hold to scroll faster |
| ✌️ **Peace sign** (index and middle up, the rest closed) | **Scroll down**. Hold to scroll faster. Works with the palm or the back of your hand towards the camera |

### Back / forward
| Gesture | Action |
|---|---|
| ✌️⬅️ **Peace sign, quick swipe left** | **Back** (browser, File Explorer, Settings…) |
| ✌️➡️ **Peace sign, quick swipe right** | **Forward** |

It acts on the window under the cursor, like the back / forward side buttons on a mouse. On a Mac it presses `Cmd+[` / `Cmd+]` in the active app.

### Music and volume
Make the 🤟 **media sign**: **thumb, index and pinky out**, middle and ring folded. Then:

| While showing the 🤟 sign | Action |
|---|---|
| Hold still about 0.3 s, then **let go** | **Play / pause** |
| Move your hand **up / down** | **Volume up / down** (one 2% step for every small move; keep going for more) |
| Move your hand **left / right** | **Previous / next track** |

These press your keyboard's media keys, so they work with any player: Spotify, YouTube in a browser, VLC, Media Player… One action per sign: after changing the volume or the track, letting go doesn't also play / pause.

### Tips for best accuracy
- **Light:** light on your hand matters most. Avoid a bright window behind you.
- **Gesture shapes:** a thumbs up or a pinch never counts as a fist, so neither can minimize a window by accident.
- **Peace sign vs three fingers:** the difference is the **ring finger**. Keep it folded for the peace sign (scroll down) and straight for three fingers (double click).
- **Repeating a shape:** finger-shape gestures (three fingers, rock sign, maximize sign) act **once**. Show any other gesture (open hand, point, fist…) before repeating one.
- **Where gestures act:** gestures act where you were pointing *just before* your fingers moved, so small hand shifts while forming a gesture don't matter.
- **Rock sign vs media sign:** the difference is the **thumb**. Keep it tucked in for the rock sign (right click) and stick it out for the 🤟 media sign.
- **Maximize sign:** keep your index finger down, otherwise it's the rock sign (right click). Your thumb must stick out: the pinky alone does nothing.
- **Learning the gestures:** watch the label in the camera window while you practise. It shows the gesture the app sees before it acts.

---

## 🔒 Privacy & security

Virtual Mouse was checked for privacy and security before release. What it does and doesn't do:

| | |
|---|---|
| 📷 **Camera images stay on your computer** | Each frame is analysed in memory and shown only in the small camera window. **No photo or video is ever saved or sent anywhere.** |
| 🌐 **No internet use** | The app has no networking code. While it runs, it opens **zero network connections** (checked with Windows' `Get-NetTCPConnection` / `Get-NetUDPEndpoint` on the running app). Hand tracking runs offline on your CPU. The only download is the hand-tracking model during installation, from Google's official server, with its fingerprint verified. |
| 🖥️ **Several monitors** | The grey box in the camera window covers all your screens together, so you can reach every monitor. |
| ⏹️ **Runs only when you open it** | No background service, no auto-start with Windows, no tray program. Close the camera window (or press Q) and the app and camera stop completely. While the camera is on, Windows shows its usual camera-in-use indicator. |
| 🎙️ **No microphone** | The app never uses the microphone. MediaPipe installs an audio library (`sounddevice`), but this app never opens it. |
| 🧑‍💻 **No admin rights, no system changes** | It installs for your user only. The only changes it makes outside its folder are the shortcuts / launchers, which the uninstaller removes. No registry edits, no drivers, no firewall changes. On Linux the installer uses `sudo` once, only to install Python and the graphics libraries with your package manager; the app itself never runs as administrator. |
| 🍎 **Mac permissions** | macOS asks you to allow **Camera** and **Accessibility** (to move the mouse and windows) for Terminal. You can turn them off any time in System Settings > Privacy & Security. |
| 🖱️ **Only mouse actions you make** | It only moves the cursor, clicks, scrolls, and moves, resizes, minimizes or maximizes windows, in response to your gestures. The only keys it ever presses are the **media keys** (volume, play / pause, next / previous track) when you make the 🤟 media sign. It never types text, never reads your screen, and never opens other apps' files. The only thing it reads from other windows is the **title** of the window it acts on, to show it in the camera window's status line (e.g. "Minimized: Notepad"), and that's never stored. It also can't control programs running as administrator (Windows blocks that). |
| 🗂️ **What it writes to disk** | Nothing during normal use. If it crashes, it writes the error details to `virtual_mouse.log` in its folder. The optional calibration recordings (below) save only **numbers**: 21 hand-joint positions per frame, no images, in a local file you control. They're excluded from this repository. |
| 🔍 **Open and readable** | The whole app is one readable Python file, [`virtual_mouse.py`](virtual_mouse.py). Libraries are pinned to tested versions in [`requirements.txt`](requirements.txt). |
| 🛑 **Safe stop** | If the app closes for any reason while you're holding a pinch, it releases the mouse button, so the button never gets stuck. |

---

## 🗑️ Uninstall

**Windows:** double-click `uninstall.bat` in the app folder (or run it from Command Prompt). It removes the shortcuts; then delete the folder. To also remove the libraries: `python -m pip uninstall mediapipe opencv-contrib-python`.

**Mac / Linux:** in the app folder run `bash uninstall.sh`. It removes the launchers and the private `.venv` library folder; then delete the folder.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| "Could not open camera" or "The camera isn't sending any picture" | Close other apps using the webcam (Teams, Zoom, Camera) and check the camera's privacy shutter or key. If you have more than one camera, press **C** in the camera window to switch |
| A gesture isn't recognised | Watch the label in the camera window: it shows what the app sees. Check the light and keep your whole hand in view. Everyone's hands are a little different: see **Advanced: tune it to your own hand** below |
| "Virtual Mouse is already running" | Only one copy can run, because two would fight over the camera. Look for the camera window |
| Cursor shaky or slow | Add light on your hand. The fps counter in the camera window should show about 25–30 |
| A window can't be moved or clicked | It's running as administrator (for example Task Manager or an installer). Windows blocks normal programs from controlling it on purpose. Use your normal mouse for those. Running Virtual Mouse itself as administrator is not recommended |
| With several monitors the cursor feels too fast | The camera box is spread over all your screens. Move a little slower, or sit a bit further back so your hand covers more of the box |
| `mediapipe` fails to load (*"blocked by your organization"* / Smart App Control) | Use the pinned `mediapipe==0.10.32` from `requirements.txt`. Newer builds may be blocked by Windows Smart App Control |
| Python not found (Windows) | The installer installs it with `winget`. If that's not available, install Python 3.12 from python.org (tick *Add python.exe to PATH*), reopen Command Prompt and run the install line again |
| Mac: nothing moves, or "needs your permission" | System Settings > Privacy & Security > **Accessibility**: turn on **Terminal**. For the camera: Privacy & Security > **Camera** > Terminal. Then start Virtual Mouse again |
| Linux: "Your desktop is running Wayland" | Log out, choose the **Xorg** session on the login screen (gear icon), log in again |
| Linux: no camera found | Check it works in another app (e.g. Cheese). If you have more than one camera, press **C** in the camera window, or try `./virtual-mouse --camera 1` |

Check camera and model speed without controlling anything: `python virtual_mouse.py --selftest` (Mac / Linux: `./virtual-mouse --selftest` in the app folder).

---

## 🎛️ Advanced: tune it to your own hand

All settings are at the top of [`virtual_mouse.py`](virtual_mouse.py), each with a comment. You can also record your own gestures and check how well they're recognised:

| Command | What it records (saved as numbers only, on your computer) |
|---|---|
| `python virtual_mouse.py --record` | Each gesture for 3 s; prints the recognition rate per gesture (`--check` re-runs the report) |
| `python virtual_mouse.py --record-taps` | Quick pinches, no pinching, quick pinches while moving |
| `python virtual_mouse.py --record-all` | About 3 min: pinches low/high, slow pinches, drags, fist, thumbs, reaching the screen edges |
| `python virtual_mouse.py --record-max` | About 1.5 min: maximize sign and rock sign (palm and back of hand), drags |
| `python virtual_mouse.py --record-peace` | About 1.5 min: peace sign (palm and back of hand, from open hand and from pointing), three fingers |
| `python virtual_mouse.py --record-media` | About 1.5 min: media sign (still, up/down, left/right), rock sign, peace-sign swipes |

Main settings:
- **Screen area:** `BOX_X`, `BOX_Y`, the part of the camera image mapped to the screen.
- **Cursor smoothness:** `FILTER_MIN_CUTOFF`, `FILTER_BETA`.
- **Pinch and click:** `PINCH_ON` (how close your fingertips must get), `PINCH_OPEN_*` (how far they open to let go) and `TAP_MAX_S` (longer = press and hold).
- **Dragging:** `DRAG_START` (how far you must move before a pinch drags) and `DRAG_CATCHUP_S`.
- **Gesture limits:** `FIST_*`, `THUMB_DIR_MIN`, `PINKY_THUMB_MIN`, `MEDIA_THUMB_MIN`.
- **Media sign:** `MEDIA_DEADZONE` and `MEDIA_VOL_STEP` (how far to move per volume step), `MEDIA_TRACK_DIST`.

---

## 📁 Files

| File | Purpose |
|---|---|
| `virtual_mouse.py` | The app: camera, hand tracking and all gestures (the same on every system) |
| `control_windows.py`, `control_mac.py`, `control_linux.py` | Mouse, keys and window control for each system |
| `install.bat` / `uninstall.bat` (+ `.ps1`) | Windows: install (Python if needed, libraries, model, shortcuts) / remove the shortcuts |
| `install.sh` / `uninstall.sh` | Mac and Linux: install / remove |
| `requirements.txt` | Python libraries, pinned to tested versions |
| `start.bat` | Run with a console window showing messages |
| `LICENSE` | MIT License |
| `virtual_mouse.ico`, `virtual_mouse.png`, `make_icon.py` | App icon and the script that draws it |

## 🙏 Built with
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) hand landmarker by Google (Apache 2.0)
- [OpenCV](https://opencv.org/) for the camera
- [pywin32](https://github.com/mhammond/pywin32) (Windows), [PyObjC](https://github.com/ronaldoussoren/pyobjc) (Mac) and [python-xlib](https://github.com/python-xlib/python-xlib) (Linux) for mouse and window control

Made by **Johan Derick**. Released under the [MIT License](LICENSE): free to use, change and share, as long as the copyright notice is kept.
