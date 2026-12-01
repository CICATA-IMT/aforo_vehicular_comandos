"""Persistencia de resultados del aforo."""

from pathlib import Path
from collections.abc import Mapping


def save_results(video_path: Path, counts: Mapping[str, int]) -> Path:
    """Guarda el conteo y devuelve la ruta del archivo creado."""
    output_path = video_path.with_name(f"aforo_{video_path.stem}.txt")
    total = sum(counts.values())
    lines = [
        f"Aforo vehicular - {video_path.name}",
        "",
        *(f"{category}: {count}" for category, count in counts.items()),
        f"Aforo total: {total}",
    ]
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path
