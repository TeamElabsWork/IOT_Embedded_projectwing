"""Opt-in Pi Camera recognition with Haar detection + OpenCV LBPH.

Only normalized grayscale face crops from consenting enrollment are saved.
Recognition frames and trained models stay in memory.
"""
from collections import Counter
import time
from database import SAMPLES_PER_PROFILE

FACE_SIZE = (160, 160)
MATCH_FRAMES = 5
MIN_MATCHES = 4
CAPTURE_TIMEOUT = 25


def stable_match(labels, minimum=MIN_MATCHES):
    counts = Counter(label for label in labels if label is not None and label >= 0)
    if not counts:
        return None
    label, count = counts.most_common(1)[0]
    return int(label) if count >= minimum else None


class PiVision:
    def __init__(self, threshold):
        try:
            import cv2
            import numpy as np
            from picamera2 import Picamera2
        except ImportError as exc:
            raise RuntimeError("Install Picamera2, NumPy and OpenCV on Raspberry Pi OS.") from exc
        if not hasattr(cv2, "face") or not hasattr(cv2.face, "LBPHFaceRecognizer_create"):
            raise RuntimeError("OpenCV must include the contrib face module (opencv_face).")
        self.cv2, self.np, self.camera_class = cv2, np, Picamera2
        self.threshold = threshold
        from pathlib import Path
        candidates = []
        if hasattr(cv2, "data"):
            candidates.append(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        candidates.append(Path("/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml"))
        for path in candidates:
            if path.is_file():
                self.detector = cv2.CascadeClassifier(str(path))
                if not self.detector.empty():
                    break
        else:
            raise RuntimeError("Haar face cascade missing. Install opencv-data.")

    def _collect(self, count, cancel, report):
        cv2 = self.cv2
        cam = self.camera_class()
        started = False
        frames = []
        try:
            cam.configure(cam.create_preview_configuration(
                main={"size": (640, 480), "format": "RGB888"}))
            cam.start()
            started = True
            if cancel.wait(0.7):
                raise InterruptedError("Camera operation cancelled.")
            deadline = time.monotonic() + CAPTURE_TIMEOUT
            while len(frames) < count and time.monotonic() < deadline:
                if cancel.is_set():
                    raise InterruptedError("Camera operation cancelled.")
                # Picamera2 RGB888 arrays are in B,G,R byte order.
                gray = cv2.cvtColor(cam.capture_array("main"), cv2.COLOR_BGR2GRAY)
                faces = self.detector.detectMultiScale(gray, 1.15, 5, minSize=(100, 100))
                if len(faces) != 1:
                    report("Look at the camera; only one face should be visible.")
                    if cancel.wait(0.15):
                        raise InterruptedError("Camera operation cancelled.")
                    continue
                x, y, w, h = faces[0]
                crop = cv2.resize(gray[y:y+h, x:x+w], FACE_SIZE,
                                  interpolation=cv2.INTER_AREA)
                frames.append(cv2.equalizeHist(crop))
                report(f"Captured {len(frames)} / {count}. Keep facing the camera.")
                if cancel.wait(0.3):
                    raise InterruptedError("Camera operation cancelled.")
        finally:
            try:
                if started:
                    cam.stop()
            finally:
                cam.close()
        if len(frames) != count:
            raise TimeoutError("Could not capture enough single-face images. Try again or order as guest.")
        return frames

    def enroll(self, database, cancel, report):
        images = self._collect(SAMPLES_PER_PROFILE, cancel, report)
        samples = []
        for image in images:
            ok, encoded = self.cv2.imencode(".png", image)
            if not ok:
                raise RuntimeError("Failed to encode a face sample.")
            samples.append(encoded.tobytes())
        if cancel.is_set():
            raise InterruptedError("Enrollment cancelled.")
        return database.create_profile(samples)

    def recognize(self, database, cancel, report):
        training_images, labels = [], []
        for label, blob in database.samples():
            image = self.cv2.imdecode(self.np.frombuffer(blob, dtype=self.np.uint8),
                                     self.cv2.IMREAD_GRAYSCALE)
            if image is not None and image.shape == FACE_SIZE:
                training_images.append(image)
                labels.append(label)
        if not training_images:
            return None
        model = self.cv2.face.LBPHFaceRecognizer_create()
        model.train(training_images, self.np.array(labels, dtype=self.np.int32))
        frames = self._collect(MATCH_FRAMES, cancel, report)
        guesses = []
        for image in frames:
            label, distance = model.predict(image)
            guesses.append(label if label >= 0 and distance <= self.threshold else None)
        return stable_match(guesses)


class DemoVision:
    """Deterministic camera substitute; does not perform facial recognition."""
    def enroll(self, database, cancel, report):
        report("Simulating enrollment (no camera used).")
        if cancel.wait(0.5):
            raise InterruptedError("Enrollment cancelled.")
        return database.create_profile([b"synthetic-demo-sample"] * SAMPLES_PER_PROFILE)

    def recognize(self, database, cancel, report):
        report("Simulating recognition of the latest demo profile.")
        if cancel.wait(0.5):
            raise InterruptedError("Recognition cancelled.")
        profiles = database.profiles()
        return profiles[-1][0] if profiles else None
