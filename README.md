# ✋ Virtual Mouse

[![Tests](https://github.com/johanderick562008/Virtual-mouse/actions/workflows/tests.yml/badge.svg)](https://github.com/johanderick562008/Virtual-mouse/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)

**Control your Windows PC with hand gestures through your webcam, inspired by Apple Vision Pro.**

<!-- Add a short screen-recording here once you have one, for example:
![Demo](demo.gif)
Moving the cursor, pinch-to-click, dragging a window, and a two-handed resize work best in under 15 seconds. -->

Move the cursor with your open hand, pinch to click, pinch and move to drag windows, scroll with a thumbs up or a peace sign, swipe the peace sign to go back or forward, control music and volume with the 🤟 sign, make a fist to minimize, and pinch with both hands to resize a window. Works across all your monitors. No extra hardware is needed: any normal laptop webcam works.

- 🔒 **Private:** everything runs on your own PC. No internet connection, no account, no images saved. See [Privacy & security](#-privacy--security).
- ▶️ **Only when you want it:** hand control only works while the app is open. Close it, and the webcam turns off and nothing keeps running.
- 🖐️ **Tuned on real hands:** the gesture limits were tuned on recordings of real hands, including fast "tap" pinches, slow pinches, drags, and gestures with the palm or the back of the hand towards the camera.

---

## 📥 Install (one line, copy and paste)

**You need:** Windows 10 or 11 and a webcam. The installer gets everything else, including Python if you don't have it.

**1.** Press `Win`, type **cmd**, press Enter.

**2.** Paste this and press Enter:

```bat
powershell -c "irm https://raw.githubusercontent.com/johanderick562008/Virtual-mouse/main/get.ps1 | iex"
```

**3.** Open **Virtual Mouse** from the Start menu or the desktop icon.

There is nothing to fill in. **To update later**, close Virtual Mouse and run the same line again: your camera choice and hand setup are kept.

<details>
<summary>Prefer to do it by hand, or with git?</summary>

**By hand:** click the green **Code** button at the top of this page, then **Download ZIP**. Right-click the ZIP and choose **Extract All**, then double-click `install.bat` in the new folder. When it finishes, open **Virtual Mouse** from your desktop.

**git:**

```bat
git clone https://github.com/johanderick562008/Virtual-mouse.git && cd Virtual-mouse && install.bat
```
</details>

**What the installer does** (you can read it first: [`get.ps1`](get.ps1) downloads the app to `Virtual-mouse-main` in your user folder, then [`install.bat`](install.bat) runs [`install.ps1`](install.ps1)), for your user only, with no administrator rights:
1. **Python:** finds Python 3.9–3.12. If there is none, it installs **Python 3.12 for your user** (python.org's official package, through Windows' `winget`).
2. **Libraries:** installs the libraries in [`requirements.txt`](requirements.txt): MediaPipe, OpenCV and pywin32.
3. **Model:** downloads Google's MediaPipe hand-tracking model from Google's official server and **checks its SHA-256 fingerprint**. If the file doesn't match exactly, it refuses to use it.
4. **Shortcuts:** adds **Virtual Mouse** shortcuts to your Start menu and desktop.

`install.bat` runs the PowerShell installer with `-ExecutionPolicy Bypass` for that one run only. It doesn't change your PC's settings.

> 🍎🐧 **Mac or Linux?** Try the experimental [`mac-linux`](https://github.com/johanderick562008/Virtual-mouse/tree/mac-linux) branch.

---

## 🚀 Using it

1. Open **Virtual Mouse**. A small camera window appears and stays on top. The first time, it takes about 20 seconds to **fit the pinch to your hand**: follow the instructions in the window, or press **S** to skip.
2. Sit about an arm's length from the webcam, with **good light on your hand** and your **palm facing the camera**.
3. The grey box in the camera window is the area that maps to your screen. The yellow dot is the centre of your palm, and it moves the cursor.
4. The camera window shows which gesture it sees (for example **PINCH** or **SCROLL UP**) and what it did (for example **Left click**).

| Key (click the camera window first) | Action |
|---|---|
| **P** | Pause / resume. Your normal mouse works while paused |
| **C** | Switch to the next camera, for example your phone. Your choice is remembered |
| **H** | Fit the pinch to your hand again, for example if clicks are missed or happen by accident |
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

It acts on the window under the cursor, like the back / forward side buttons on a mouse.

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

### How accurate is it?

Measured by replaying one recording of one person's hand through the app (Windows 11, Intel Core Ultra 5 225H, laptop webcam read at 640x480). The pinch settings were **tuned on this same recording**, so expect somewhat lower numbers on a new hand. The first-start setup (or the **H** key) adjusts the pinch to yours. So far that setup has only been checked on simulated different hands.

| What was tested | Result |
|---|---|
| Timed pinches (quick taps, slow holds, drags), matched against a beep each one was supposed to hit | **160 / 184 caught (87%)** |
| Fast drags staying connected from start to finish | **12 / 12** |
| Slow pinches staying held for their full length | **9 / 10** |
| Double clicks: single pinches caught out of 14 pairs (included in the total above) | 20 / 28 |
| Extra presses during those timed pinches, beyond the ones asked for | 37 |
| Accidental presses in 75 seconds of moving and other gestures, without pinching | 4 |

Clicking, scrolling, the media sign, minimize and going back are also checked automatically with synthetic hand shapes on every change, so a future edit can't silently break them — see [`tests/`](tests). They can't stand in for a real hand and camera, which is what the table above is from.

---

## 🔒 Privacy & security

Virtual Mouse was checked for privacy and security before release. What it does and doesn't do:

| | |
|---|---|
| 📷 **Camera images stay on your PC** | Each frame is analysed in memory and shown only in the small camera window. **No photo or video is ever saved or sent anywhere.** |
| 🌐 **No internet use** | The app has no networking code. While it runs, it opens **zero network connections** (checked with Windows' `Get-NetTCPConnection` / `Get-NetUDPEndpoint` on the running app). Hand tracking runs offline on your CPU. The only download is the hand-tracking model during installation, from Google's official server, with its fingerprint verified. |
| 🖥️ **Several monitors** | The grey box in the camera window covers all your screens together, so you can reach every monitor. |
| ⏹️ **Runs only when you open it** | No background service, no auto-start with Windows, no tray program. Close the camera window (or press Q) and the app and camera stop completely. While the camera is on, Windows shows its usual camera-in-use indicator. |
| 🎙️ **No microphone** | The app never uses the microphone. MediaPipe installs an audio library (`sounddevice`), but this app never opens it. |
| 🧑‍💻 **No admin rights, no system changes** | It installs for your user only. The only changes it makes outside its folder are the two shortcuts, which `uninstall.ps1` removes. No registry edits, no drivers, no firewall changes. |
| 🖱️ **Only mouse actions you make** | It only moves the cursor, clicks, scrolls, and moves, resizes, minimizes or maximizes windows, in response to your gestures. The only keys it ever presses are the **media keys** (volume, play / pause, next / previous track) when you make the 🤟 media sign. It never types text, never reads your screen, and never opens other apps' files. The only thing it reads from other windows is the **title** of the window it acts on, to show it in the camera window's status line (e.g. "Minimized: Notepad"), and that's never stored. It also can't control programs running as administrator (Windows blocks that). |
| 🗂️ **What it writes to disk** | `camera.txt`, just the number of the camera you last picked with **C**, so it's remembered next time, and `hand.json`, two numbers from fitting the pinch to your hand. If it crashes, it writes the error details to `virtual_mouse.log`. The optional calibration recordings (below) save only **numbers**: 21 hand-joint positions per frame, no images, in a local file you control. None of these leave your PC, and none are in this repository. |
| 🔍 **Open and readable** | The whole app is one readable Python file, [`virtual_mouse.py`](virtual_mouse.py). Libraries are pinned to tested versions in [`requirements.txt`](requirements.txt). |
| 🛑 **Safe stop** | If the app closes for any reason while you're holding a pinch, it releases the mouse button, so the button never gets stuck. |

---

## 🗑️ Uninstall

Double-click `uninstall.bat` in the app folder (or run it from Command Prompt). It removes the shortcuts. Then delete the folder. To also remove the libraries: `python -m pip uninstall mediapipe opencv-contrib-python`.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| "Could not open camera" or "The camera isn't sending any picture" | Close other apps using the webcam (Teams, Zoom, Camera) and check the camera's privacy shutter or key. If you have more than one camera, press **C** in the camera window to switch |
| "Virtual Mouse isn't installed yet" or "Model file missing" | The app was opened from inside the ZIP, or `install.bat` wasn't run. Run the install line at the top of this page, then open **Virtual Mouse** from your desktop |
| Pinches are missed, or clicks happen by accident | Press **H** in the camera window to fit the pinch to your hand |
| A gesture isn't recognised | Watch the label in the camera window: it shows what the app sees. Check the light and keep your whole hand in view. Everyone's hands are a little different: see **Advanced: tune it to your own hand** below |
| "Virtual Mouse is already running" | Only one copy can run, because two would fight over the camera. Look for the camera window |
| Cursor shaky or slow | Add light on your hand. The fps counter in the camera window should show about 25–30 |
| A window can't be moved or clicked | It's running as administrator (for example Task Manager or an installer). Windows blocks normal programs from controlling it on purpose. Use your normal mouse for those. Running Virtual Mouse itself as administrator is not recommended |
| With several monitors the cursor feels too fast | The camera box is spread over all your screens. Move a little slower, or sit a bit further back so your hand covers more of the box |
| `mediapipe` fails to load (*"blocked by your organization"* / Smart App Control) | Use the pinned `mediapipe==0.10.32` from `requirements.txt`. Newer builds may be blocked by Windows Smart App Control |
| Python not found | The installer installs it with `winget`. If that isn't available on your PC, install Python 3.12 from [python.org](https://www.python.org/downloads/windows/) (tick *Add python.exe to PATH*), reopen Command Prompt and run the install line again |

Check camera and model speed without controlling anything: `python virtual_mouse.py --selftest`.

---

## 🎛️ Advanced: tune it to your own hand

All settings are at the top of [`virtual_mouse.py`](virtual_mouse.py), each with a comment. You can also record your own gestures and check how well they're recognised:

| Command | What it records (saved as numbers only, on your PC) |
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
| `virtual_mouse.py` | The app |
| `install.bat` / `uninstall.bat` (run `install.ps1` / `uninstall.ps1`) | Install (Python if needed, libraries, model, shortcuts) / remove the shortcuts |
| `get.ps1` | The one-line install: downloads or updates the app, then runs `install.bat` |
| `requirements.txt` | Python libraries, pinned to tested versions |
| `start.bat` | Run with a console window showing messages |
| `LICENSE` | MIT License |
| `virtual_mouse.ico`, `virtual_mouse.png`, `make_icon.py` | App icon and the script that draws it |
| [`tests/`](tests) | Automated tests, run on every push — see [CONTRIBUTING.md](CONTRIBUTING.md) |
| [`CHANGELOG.md`](CHANGELOG.md) | What's in each release |

Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md).

## 🙏 Built with
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) hand landmarker by Google (Apache 2.0)
- [OpenCV](https://opencv.org/) for the camera
- [pywin32](https://github.com/mhammond/pywin32) for mouse and window control

Made by **Johan Derick**. Released under the [MIT License](LICENSE): free to use, change and share, as long as the copyright notice is kept.
