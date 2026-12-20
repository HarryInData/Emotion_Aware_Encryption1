"""Streamlit component events with isolated storage and controlled camera results."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.proto.WidgetStates_pb2 import WidgetStates
from streamlit.testing.v1 import AppTest

from vision import Report, ScanError
from vault_service import handle

APP = Path(__file__).resolve().parents[1] / "python" / "app.py"


class AppTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, VAULT_DB=str(Path(tmp.name) / "test.sqlite"), VAULT_BACKEND="sqlite")
        env.start()
        self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(APP), default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def send(self, event):
        # Streamlit's test API exposes v1 components only as UnknownElements.
        state = WidgetStates()
        state.widgets.add(id=self.app.get("component_instance")[0].proto.id,
                          json_value=json.dumps(event))
        self.app._run(widget_state=state)
        self.assertFalse(self.app.exception)
        return json.loads(self.app.get("component_instance")[0].proto.json_args)

    def test_save_unlock_and_clear(self):
        event = dict(action="save", id="save-test", name="Test name", message="Private content", role=1)
        result = self.send(event)
        self.assertEqual(len(result["data"]["records"]), 1)
        key = result["reply"]["key"]
        number = result["reply"]["number"]
        self.assertNotIn("Private content", str(result))
        self.assertNotIn(key, str(self.send(None)))
        self.assertEqual(len(self.send(event)["data"]["records"]), 1)
        with patch("vision.Scanner.scan", return_value=Report("happy", {"happy": .99}, 5, True)):
            event = dict(action="unlock", id="match", number=number, key=key, frames=["mock"]*5)
            reply = self.send(event)["reply"]
            self.assertEqual(reply["message"], "Private content")
            self.assertNotIn("Private content", str(self.send(None)))
            self.assertIn("error", self.send(dict(event, id="wrong-key", key="bad"))["reply"])
        with patch("vision.Scanner.scan", return_value=Report("sad", {"sad": .99}, 5, True)):
            self.assertNotIn("message", self.send(dict(event, id="mismatch"))["reply"])

    def test_reject_incomplete_scan(self):
        with patch("vision.Scanner.scan", side_effect=ScanError("No face found.")):
            result = self.send(dict(id="fail", action="practice", frames=[]))
            self.assertEqual(result["reply"]["error"], "No face found.")

    def test_validate_inputs(self):
        for request in [dict(action="save", name="", role=1, message="secret"),
                        dict(action="save", name="test", role=7, message="secret"),
                        dict(action="unlock", number="bad", key="test"),
                        dict(action="invalid")]:
            self.assertIn("error", handle(dict(request, id="mock"), None))
        self.assertEqual(self.send(dict(id="a", action="refresh"))["data"]["records"], [])
