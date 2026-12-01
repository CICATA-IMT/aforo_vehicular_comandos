import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

import cv2

from aforo.video_stream import VideoStream


class FakeFrame:
    shape = (2, 2, 3)


class FakeCapture:
    def __init__(self, opened: bool = True) -> None:
        self.opened = opened
        self.frames = [FakeFrame()]
        self.released = Event()

    def isOpened(self) -> bool:
        return self.opened

    def get(self, property_id: int) -> float:
        return 30.0 if property_id == cv2.CAP_PROP_FPS else 0.0

    def read(self) -> tuple[bool, FakeFrame | None]:
        if self.frames:
            return True, self.frames.pop()
        return False, None

    def release(self) -> None:
        self.released.set()


class VideoStreamTests(unittest.TestCase):
    def test_publishes_video_events_from_background_reader(self) -> None:
        capture = FakeCapture()
        stream = VideoStream(Path("sample.mp4"))

        with patch("aforo.video_stream.cv2.VideoCapture", return_value=capture):
            stream.start()
            events = [stream.events.get(timeout=1) for _ in range(3)]

        self.assertEqual([event.kind for event in events], ["ready", "frame", "end"])
        self.assertEqual(events[0].fps, 30.0)
        self.assertTrue(capture.released.wait(1))

    def test_reports_when_video_cannot_be_opened(self) -> None:
        capture = FakeCapture(opened=False)
        stream = VideoStream(Path("missing.mp4"))

        with patch("aforo.video_stream.cv2.VideoCapture", return_value=capture):
            stream.start()
            event = stream.events.get(timeout=1)

        self.assertEqual(event.kind, "error")
        self.assertIn("missing.mp4", event.error)
        self.assertTrue(capture.released.wait(1))

    def test_reports_when_video_capture_initialization_raises(self) -> None:
        stream = VideoStream(Path("broken.mp4"))

        with patch(
            "aforo.video_stream.cv2.VideoCapture",
            side_effect=RuntimeError("decoder initialization failed"),
        ):
            stream.start()
            event = stream.events.get(timeout=1)

        self.assertEqual(event.kind, "error")
        self.assertEqual(event.error, "decoder initialization failed")
