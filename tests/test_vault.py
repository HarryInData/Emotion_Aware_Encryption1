import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from cryptography.fernet import Fernet

import models
from db_manager import DatabaseManager, EXPRESSIONS, StorageError
from vision import FRAMES, LABELS, ScanError, Scanner, align_face, decode_frame, summarize


def prediction(label, score=0.92):
    row = np.full(len(LABELS), (1-score)/(len(LABELS)-1))
    row[LABELS.index(label)] = score
    return row


def report(label):
    return summarize([prediction(label)] * FRAMES)


class VisionTests(unittest.TestCase):
    def test_uncertain_or_changing(self):
        for samples in ([prediction("happy", .55)] * 5,
                        [prediction("happy")] * 3 + [prediction("sad")] * 2,
                        [prediction("happy", .62)] * 4 + [prediction("sad")]):
            self.assertFalse(summarize(samples).matches("happy"))

    def test_one_outlier(self):
        self.assertTrue(summarize([prediction("sad")] * 4 + [prediction("neutral")]).matches("sad"))

    def test_bad_outputs(self):
        for values in ([], [[np.nan]*7]*5, [[0]*7]*5, [[1]*8]*5):
            with self.assertRaises(ScanError):
                summarize(values)

    def test_bad_frames(self):
        for raw in (None, "not-a-frame", "!!!!", "", base64.b64encode(b"\xff\xd8abcd").decode()):
            with self.assertRaises(ScanError):
                decode_frame(raw)
        scanner = Scanner.__new__(Scanner)
        for frames in (None, [], ["x"] * 5, [None] * 5):
            with self.assertRaises(ScanError):
                scanner.scan(frames)

    def test_face_quality(self):
        image = np.zeros((300, 300, 3), np.uint8)
        face = np.float32([75, 45, 150, 180, 115, 110, 185, 109, 148, 140, 122, 180, 177, 181, .99])
        for faces in (None, [], [face, face], [face], [face * .3]):
            with self.assertRaises(ScanError):
                align_face(image, faces)
        with self.assertRaisesRegex(ScanError, "blurry"):
            align_face(image + 127, [face])
        face[8] = 182
        with self.assertRaisesRegex(ScanError, "directly"):
            align_face(image, [face])

    def test_untrusted_download_rejected(self):
        with tempfile.TemporaryDirectory() as root, patch.object(models, "DIRECTORY", Path(root)), \
                patch.object(models, "urlopen") as download:
            download.return_value.__enter__.return_value.read.return_value = b"fake"
            with self.assertRaises(OSError):
                models.model_file(("test", "test.onnx", 4, "incorrect"))
            self.assertEqual(list(Path(root).iterdir()), [])


class VaultTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "db.sqlite"
        env = patch.dict(os.environ, VAULT_DB=str(self.path), VAULT_BACKEND="sqlite")
        env.start()
        self.addCleanup(env.stop)
        self.db = DatabaseManager()
        self.text = "private test content · मेरी चाबी"
        self.number, self.key = self.db.save("sample", self.text, 1)

    def test_round_trip(self):
        reopened = DatabaseManager()
        self.assertEqual(reopened.files(), [(self.number, "sample", 1)])
        self.assertEqual(reopened.unlock(self.number, self.key, report("happy")), self.text)
        for value in (self.key, self.text):
            self.assertNotIn(value.encode(), self.path.read_bytes())

    def test_all_targets(self):
        for role, target in EXPRESSIONS.items():
            number, key = self.db.save("name ' quoted", "hello", role)
            self.assertEqual(self.db.unlock(number, key, report(target)), "hello")

    def test_unmatched_or_unstable(self):
        weak = summarize([prediction("happy", .4)] * FRAMES)
        for scan in (weak, report("neutral")):
            with self.assertRaises(PermissionError):
                self.db.unlock(self.number, self.key, scan)

    def test_wrong_key_and_damaged_data(self):
        for key in ("", "bad", "invalid!", Fernet.generate_key().decode()):
            with self.assertRaises(ValueError):
                self.db.unlock(self.number, key, report("happy"))
        self.db._query("UPDATE encrypted_files SET ciphertext = 'bad'")
        with self.assertRaises(ValueError):
            self.db.unlock(self.number, self.key, report("happy"))

    def test_stale_or_unknown_record(self):
        with self.assertRaises(StorageError):
            self.db.unlock(-1, self.key, report("happy"))
        self.db._query("UPDATE encrypted_files SET required_role_id = 33")
        with self.assertRaises(PermissionError):
            self.db.unlock(self.number, self.key, report("happy"))

    def test_no_blank_messages(self):
        for args in ((" ", "body", 1), ("name", " ", 1), ("name", "body", 999)):
            with self.assertRaises(ValueError):
                self.db.save(*args)

    def test_save_rejects_malformed_direct_inputs(self):
        invalid = (
            (None, "body", 1),
            ("name", None, 1),
            (42, "body", 1),
            ("name", 42, 1),
            ("name", "body", True),
            ("name", "body", 1.0),
            ("name", "body", "1"),
        )
        before = self.db.files()
        for args in invalid:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    self.db.save(*args)
        self.assertEqual(self.db.files(), before)

    def test_unlock_rejects_malformed_direct_inputs(self):
        before = self.db.files()
        for key in (None, 42, "", "x" * 101):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    self.db.unlock(self.number, key, report("happy"))
        for scan in (None, object()):
            with self.subTest(scan=scan):
                with self.assertRaises(ValueError):
                    self.db.unlock(self.number, self.key, scan)
        self.assertEqual(self.db.files(), before)
