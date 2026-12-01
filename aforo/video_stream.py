"""Lectura de video en segundo plano para no bloquear Tkinter."""

from dataclasses import dataclass
from queue import Empty, Full, Queue
from threading import Event, Thread
from pathlib import Path
from typing import Any

import cv2


@dataclass(frozen=True)
class VideoEvent:
    kind: str
    frame: Any | None = None
    fps: float | None = None
    error: str | None = None


class VideoStream:
    """Decodifica frames en un hilo y los entrega mediante una cola acotada."""

    def __init__(self, video_path: Path) -> None:
        self.video_path = video_path
        self.events: Queue[VideoEvent] = Queue(maxsize=2)
        self._stop_event = Event()
        self._thread = Thread(target=self._read_video, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def get_event(self) -> VideoEvent | None:
        try:
            return self.events.get_nowait()
        except Empty:
            return None

    def _publish(self, event: VideoEvent) -> bool:
        while not self._stop_event.is_set():
            try:
                self.events.put(event, timeout=0.1)
                return True
            except Full:
                continue
        return False

    def _read_video(self) -> None:
        capture: Any | None = None
        try:
            capture = cv2.VideoCapture(str(self.video_path))
            if not capture.isOpened():
                self._publish(
                    VideoEvent(
                        kind="error",
                        error=f"No se pudo abrir el video: {self.video_path.name}",
                    )
                )
                return

            fps = capture.get(cv2.CAP_PROP_FPS)
            if fps <= 0:
                fps = 25.0
            if not self._publish(VideoEvent(kind="ready", fps=fps)):
                return

            while not self._stop_event.is_set():
                success, frame = capture.read()
                if not success:
                    self._publish(VideoEvent(kind="end"))
                    return
                if not self._publish(VideoEvent(kind="frame", frame=frame)):
                    return
        except Exception as error:
            self._publish(VideoEvent(kind="error", error=str(error)))
        finally:
            if capture is not None:
                capture.release()
