import tempfile
import unittest
from pathlib import Path

from aforo.counter import CATEGORIES
from aforo.persistence import save_results


class PersistenceTests(unittest.TestCase):
    def test_saves_category_counts_and_total_without_video_extension(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            video_path = Path(temporary_directory) / "conteo.mkv"
            counts = {category: 0 for category in CATEGORIES}
            counts["Motos"] = 2
            counts["Carros"] = 3

            result_path = save_results(video_path, counts)

            self.assertEqual(result_path.name, "aforo_conteo.txt")
            self.assertIn("Motos: 2", result_path.read_text(encoding="utf-8"))
            self.assertIn("Carros: 3", result_path.read_text(encoding="utf-8"))
            self.assertIn("Trailers: 0", result_path.read_text(encoding="utf-8"))
            self.assertIn("Aforo total: 5", result_path.read_text(encoding="utf-8"))
