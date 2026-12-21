"""Webcam access with OpenCV. Frames stay in memory only; nothing is written to disk."""
import sys

import cv2


def _backend():
    return cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY


class Camera:
    def __init__(self, index: int = 0, width: int = 640, height: int = 480):
        self.index, self.width, self.height = index, width, height
        self._cap = None

    def open(self) -> bool:
        cap = cv2.VideoCapture(self.index, _backend())
        if not cap.isOpened():
            cap.release()
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self._cap = cap
        return True

    def read(self):
        """Return a BGR frame or None."""
        if self._cap is None:
            return None
        ok, frame = self._cap.read()
        return frame if ok else None

    def release(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None


def list_cameras(max_index: int = 5) -> list:
    """Probe the first few camera indexes. Slow, so only call it on a button click."""
    found = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i, _backend())
        if cap.isOpened():
            found.append(i)
        cap.release()
    return found
