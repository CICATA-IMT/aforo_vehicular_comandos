import unittest

from aforo.counter import CATEGORIES, VehicleCounter


class VehicleCounterTests(unittest.TestCase):
    def test_increments_categories_and_computes_total(self) -> None:
        counter = VehicleCounter()
        counter.increment("Motos")
        counter.increment("Motos")
        counter.increment("Carros")
        counter.increment("Autobuses")
        counter.increment("Trailers")

        self.assertEqual(counter.counts["Motos"], 2)
        self.assertEqual(counter.counts["Trailers"], 1)
        self.assertEqual(counter.total, 5)

    def test_counters_are_independent(self) -> None:
        first = VehicleCounter()
        second = VehicleCounter()
        first.increment("Camionetas")

        self.assertEqual(first.total, 1)
        self.assertEqual(second.total, 0)
        self.assertEqual(set(first.counts), set(CATEGORIES))

    def test_rejects_unknown_category(self) -> None:
        with self.assertRaises(ValueError):
            VehicleCounter().increment("Bicicletas")
