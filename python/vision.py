"""Single-face expression matching. No identification, emotion inference or liveness claim."""
import base64
from io import BytesIO
from dataclasses import dataclass
from threading import Lock

import cv2
import numpy as np
from PIL import Image

from models import CLASSIFIER, DETECTOR, model_file

LABELS = ("angry", "disgust", "fear", "happy", "neutral", "sad", "surprise")
FRAMES = 5
MIN_SCORE = 0.60
MIN_MARGIN = 0.20
MIN_VOTES = 4
# OpenCV Zoo Progressive Teacher's 112px alignment template, in YuNet order.
TEMPLATE = np.float32([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                       [41.5493, 92.3655], [70.7299, 92.2041]])


class ScanError(ValueError):
    """A recoverable capture issue, safe to display."""


@dataclass(frozen=True)
class Report:
    label: str
    scores: dict[str, float]
    votes: int
    stable: bool

    def matches(self, expected):
        return self.stable and self.label == expected


def summarize(predictions):
    scores = np.asarray(predictions, dtype=float)
    if (scores.shape != (FRAMES, len(LABELS)) or not np.isfinite(scores).all()
            or (scores < 0).any() or not np.allclose(scores.sum(axis=1), 1)):
        raise ScanError("Invalid model output. Retry the scan.")
    mean = scores.mean(axis=0)
    runner, top = mean.argsort()[-2:]
    votes = int(np.sum((scores.argmax(axis=1) == top) & (scores[:, top] >= MIN_SCORE)))
    stable = bool(votes >= MIN_VOTES and mean[top] >= MIN_SCORE
                  and mean[top] - mean[runner] >= MIN_MARGIN)
    return Report(LABELS[top], dict(zip(LABELS, mean.tolist())), votes, stable)


def decode_frame(encoded):
    if not isinstance(encoded, str) or len(encoded) > 800_000:
        raise ScanError("Invalid camera frame. Start the camera again.")
    try:
        raw = base64.b64decode(encoded, validate=True)
        if not raw.startswith(b"\xff\xd8"):
            raise ValueError
        # Check dimensions before OpenCV allocates a decoded image.
        with Image.open(BytesIO(raw), formats=["JPEG"]) as header:
            if min(header.size) < 120 or max(header.size) > 960:
                raise ValueError
        frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except (ValueError, OSError, Image.DecompressionBombError, cv2.error):
        frame = None
    if frame is None:
        raise ScanError("Unreadable camera frame. Try another camera resolution.")
    return frame


def align_face(frame, faces):
    if faces is None or len(faces) == 0:
        raise ScanError("No face found. Look into the camera with light in front of you.")
    if len(faces) != 1:
        raise ScanError("More than one face detected. Only one person can be in view.")
    face = faces[0]
    x, y, w, h = face[:4]
    height, width = frame.shape[:2]
    if face[-1] < 0.85 or min(w, h) < 80:
        raise ScanError("Move closer and keep your face clearly visible.")
    if x < 0 or y < 0 or x + w > width or y + h > height:
        raise ScanError("Move back slightly so your whole face is visible.")
    points = face[4:14].reshape(5, 2)
    left, right, nose = points[:3]
    span = right[0] - left[0]
    if (span < 0.28 * w or abs(left[1] - right[1]) > 0.35 * span
            or abs(nose[0] - (left[0] + right[0]) / 2) > 0.32 * span):
        raise ScanError("Face the camera directly and keep your head level.")
    transform, _ = cv2.estimateAffinePartial2D(points, TEMPLATE, method=cv2.LMEDS)
    if transform is None or not np.isfinite(transform).all():
        raise ScanError("Keep both eyes, nose and mouth visible.")
    aligned = cv2.warpAffine(frame, transform, (112, 112))
    gray = cv2.cvtColor(aligned[18:104, 16:96], cv2.COLOR_BGR2GRAY)
    if gray.mean() < 35 or gray.mean() > 225:
        raise ScanError("Adjust the lighting. Avoid strong shadows or glare.")
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 30:
        raise ScanError("The face is blurry. Hold still and let the camera focus.")
    return aligned


class Scanner:
    def __init__(self):
        self.detector = cv2.FaceDetectorYN.create(model_file(DETECTOR), "", (320, 320), 0.70)
        self.net = cv2.dnn.readNetFromONNX(model_file(CLASSIFIER))
        self.lock = Lock()  # OpenCV's input size and DNN input are mutable across sessions.

    def predict(self, frame):
        self.detector.setInputSize((frame.shape[1], frame.shape[0]))
        _, faces = self.detector.detect(frame)
        crop = align_face(frame, faces)
        blob = cv2.dnn.blobFromImage(crop, 1 / 127.5, (112, 112), (127.5,) * 3, swapRB=True)
        self.net.setInput(blob)
        logits = self.net.forward().flatten()
        if logits.shape != (len(LABELS),) or not np.isfinite(logits).all():
            raise ScanError("Unexpected model response. Reload the app.")
        # Accept both scores and logits in case an export includes its own softmax.
        if np.all(logits >= 0) and np.isclose(logits.sum(), 1):
            return logits
        weights = np.exp(logits - logits.max())
        return weights / weights.sum()

    def scan(self, frames):
        if not isinstance(frames, list) or len(frames) != FRAMES:
            raise ScanError("Incomplete scan. Capture all five frames again.")
        if not all(isinstance(item, str) for item in frames) or len(set(frames)) != FRAMES:
            raise ScanError("Camera appears frozen. Restart it and try again.")
        with self.lock:
            return summarize([self.predict(decode_frame(item)) for item in frames])
