import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from aforo.counter import VehicleCounter
from aforo.gui import AforoApp


class GuiActionTests(unittest.TestCase):
    def test_playback_speed_sets_frame_interval(self) -> None:
        app = AforoApp.__new__(AforoApp)
        app.video_fps = 25.0

        for speed, expected_delay in (
            (1.0, 40),
            (1.5, 27),
            (2.0, 20),
            (3.0, 13),
        ):
            with self.subTest(speed=speed):
                app._set_playback_speed(speed)
                self.assertEqual(app._frame_delay_ms(), expected_delay)

    def test_f_key_increments_trailers(self) -> None:
        app = AforoApp.__new__(AforoApp)
        app._increment_count = Mock()
        event = SimpleNamespace(char="f", keysym="f")

        result = app._on_key_press(event)

        self.assertEqual(result, "break")
        app._increment_count.assert_called_once_with("Trailers")

    def test_space_key_toggles_playback_and_stops_button_activation(self) -> None:
        app = AforoApp.__new__(AforoApp)
        app._toggle_playback = Mock()
        event = SimpleNamespace(char=" ", keysym="space")

        result = app._on_key_press(event)

        self.assertEqual(result, "break")
        app._toggle_playback.assert_called_once_with()

    def test_reset_clears_only_current_video_and_restarts_it(self) -> None:
        app = AforoApp.__new__(AforoApp)
        current_video = Path("current.mp4")
        current_counter = VehicleCounter()
        current_counter.increment("Motos")
        other_counter = VehicleCounter()
        other_counter.increment("Carros")
        app.current_video = current_video
        app.counters = {
            current_video.name: current_counter,
            "other.mp4": other_counter,
        }

        with patch.object(AforoApp, "_start_video") as start_video:
            app._reset_video_and_counts()

        self.assertEqual(app.counters[current_video.name].total, 0)
        self.assertEqual(app.counters["other.mp4"].total, 1)
        start_video.assert_called_once_with(current_video)
