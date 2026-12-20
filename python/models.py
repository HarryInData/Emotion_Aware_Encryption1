"""Download the two OpenCV Zoo networks once, checking the upstream LFS hashes."""
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

DIRECTORY = Path(os.getenv("VAULT_MODEL_DIR", Path.home() / ".opticrypt" / "models"))
REVISION = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
DETECTOR = ("face_detection_yunet", "face_detection_yunet_2023mar.onnx", 232589,
            "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4")
CLASSIFIER = ("facial_expression_recognition", "facial_expression_recognition_mobilefacenet_2022july.onnx",
              4791892, "4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9")


def model_file(spec):
    repo, name, size, digest = spec
    target = DIRECTORY / name
    if target.is_file() and target.stat().st_size == size:
        if hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            return str(target)
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    sources = (
        f"https://media.githubusercontent.com/media/opencv/opencv_zoo/{REVISION}/models/{repo}/{name}",
        f"https://huggingface.co/opencv/{repo}/resolve/main/{name}",
    )
    for url in sources:
        try:
            with urlopen(url, timeout=20) as response:
                data = response.read(size + 1)
        except OSError:
            continue
        if len(data) == size and hashlib.sha256(data).hexdigest() == digest:
            with NamedTemporaryFile(dir=DIRECTORY, delete=False) as temp:
                temp.write(data)
            Path(temp.name).replace(target)
            return str(target)
    raise OSError(f"Cannot download or verify {name}. Check your connection and run python python/models.py.")


if __name__ == "__main__":
    for model in (DETECTOR, CLASSIFIER):
        print(model_file(model))
