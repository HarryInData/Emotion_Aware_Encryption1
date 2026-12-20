"""Opt-in integration test with real weights and a public NASA test portrait."""
import base64
import hashlib
import os
import unittest
from pathlib import Path
from urllib.request import urlopen

import cv2
import numpy as np

from vision import Scanner, ScanError, FRAMES
from db_manager import DatabaseManager
import tempfile
from unittest.mock import patch


@unittest.skipUnless(os.getenv("VAULT_TEST_MODELS"), "Set VAULT_TEST_MODELS=1 for real inference")
class ModelTest(unittest.TestCase):
    def test_camera_sequence(self):
        path = os.getenv("VAULT_TEST_PORTRAIT")
        url = "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.23.2/skimage/data/astronaut.png"
        if path:
            data = Path(path).read_bytes()
        else:
            with urlopen(url, timeout=30) as response:
                data = response.read()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5")
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)[20:210, 130:310]
        face = cv2.resize(image, (360, 380))
        scanner = Scanner()
        frames = [base64.b64encode(cv2.imencode(".jpg", face, [cv2.IMWRITE_JPEG_QUALITY, 88+i])[1])
                  .decode() for i in range(FRAMES)]
        report = scanner.scan(frames)
        self.assertTrue(report.matches("happy"))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, VAULT_DB=str(Path(tmp) / "test.sqlite"), VAULT_BACKEND="sqlite"
        ):
            vault = DatabaseManager()
            number, key = vault.save("photo-test", "confirmed", 1)
            self.assertEqual(vault.unlock(number, key, report), "confirmed")
            number, key = vault.save("wrong-target", "private", 2)
            with self.assertRaises(PermissionError):
                vault.unlock(number, key, report)
        with self.assertRaisesRegex(ScanError, "More than one"):
            scanner.predict(np.hstack([face, face]))
        with self.assertRaisesRegex(ScanError, "No face"):
            scanner.predict(np.zeros_like(face))
