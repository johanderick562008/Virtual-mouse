# Contributing

Thanks for wanting to help. Here's how to work on this project.

## Setup

```powershell
git clone https://github.com/johanderick562008/Virtual-mouse.git
cd Virtual-mouse
pip install -r requirements.txt
```

If you already have Python 3.9-3.12, you don't need `install.bat` for development — it's for end
users (it also installs Python itself and makes shortcuts).

## Before you open a pull request

Run the tests:

```powershell
python -m unittest discover -s tests -v
```

They use synthetic hand shapes, so they need no camera and no recordings. If you're changing how a
gesture is recognised, please also try it with a real hand — the synthetic tests can't catch
everything a real camera and a real hand will throw at the detector.

Please **don't commit any `*_samples.json` file**. If you use `--record` to tune a gesture while
testing, that file contains your own hand's joint positions; it's in `.gitignore` for that reason and
should stay on your machine.

## Where things are

- `virtual_mouse.py` — the whole app: camera, hand tracking, gestures, and Windows control. One file
  on purpose, so it's easy to read start to finish.
- The [`mac-linux`](https://github.com/johanderick562008/Virtual-mouse/tree/mac-linux) branch has a
  version for macOS and Linux, with the OS-specific control split into separate files.
- `tests/` — the tests described above.

## Reporting a bug or requesting a feature

Please use the [issue templates](https://github.com/johanderick562008/Virtual-mouse/issues/new/choose) —
they ask for the details that make a bug quick to track down.
