"""Run the Streamlit flow with real storage and a simulated camera result."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vision import Report

APP = Path(__file__).resolve().parents[1] / "python" / "app.py"


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class AppTestCase(unittest.TestCase):
    def test_encrypt_unlock_and_hide(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, VAULT_DB=str(Path(tmp) / "test.sqlite"), VAULT_BACKEND="sqlite"
        ), patch("vision.Scanner") as scanner, patch("streamlit.components.v1.declare_component") as component:
            component.return_value.return_value = None
            scanner.return_value.scan.return_value = Report("happy", {"happy": .99}, 5, True)
            app = AppTest.from_file(str(APP), default_timeout=15).run()
            self.assertFalse(app.exception)
            app.text_input[0].input("Test")
            app.text_area[0].input("Test content")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            key = app.code[0].value
            app.radio[0].set_value("Unlock").run()
            self.assertFalse(app.code)
            app.text_input[0].input(key)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.code)
            component.return_value.return_value = ["frame"] * 5
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(app.code[0].value, "Test content")
            app.run()
            self.assertFalse(app.code)
