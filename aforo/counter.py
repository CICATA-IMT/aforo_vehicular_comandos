"""Logica de conteo independiente de la interfaz grafica."""

from dataclasses import dataclass, field


CATEGORIES = ("Motos", "Carros", "Camionetas", "Autobuses", "Trailers")


@dataclass
class VehicleCounter:
    """Mantiene los conteos de un video y calcula el aforo total."""

    counts: dict[str, int] = field(
        default_factory=lambda: {category: 0 for category in CATEGORIES}
    )

    def increment(self, category: str) -> int:
        """Incrementa una categoria y devuelve el nuevo valor."""
        if category not in self.counts:
            raise ValueError(f"Categoria vehicular no valida: {category}")
        self.counts[category] += 1
        return self.counts[category]

    @property
    def total(self) -> int:
        return sum(self.counts.values())
