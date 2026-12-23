"""Opening the app before it is installed must offer to install it, never crash. Run: python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import virtual_mouse as h


class NotInstalled(unittest.TestCase):
    def open_app(self, with_installer, answer):
        with tempfile.TemporaryDirectory() as folder:
            if with_installer:
                Path(folder, "install.bat").touch()
            with mock.patch.object(h, "HERE", folder), \
                    mock.patch.object(h, "MODEL_PATH", os.path.join(folder, "hand_landmarker.task")), \
                    mock.patch.object(h.win32api, "MessageBox", return_value=answer) as asked, \
                    mock.patch.object(h.os, "startfile") as started, mock.patch.object(h, "run") as run:
                h.main_app(0)
        run.assert_not_called()
        self.assertIn("isn't installed yet", asked.call_args[0][1])
        return started

    def test_yes_starts_the_installer(self):
        self.assertTrue(self.open_app(True, h.win32con.IDYES).call_args[0][0].endswith("install.bat"))

    def test_no_does_nothing(self):
        self.open_app(True, h.win32con.IDNO).assert_not_called()

    def test_installer_missing_explains_how_to_unzip(self):
        self.open_app(False, h.win32con.IDOK).assert_not_called()


if __name__ == "__main__":
    unittest.main()
