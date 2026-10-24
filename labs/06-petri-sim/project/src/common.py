"""Спільне для задач: мережі й рушій з практикуму 5, каталог результатів, статистика прогонів."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

LAB5 = Path(__file__).resolve().parents[3] / "05-petri-formalization/project/src"
sys.path.insert(0, str(LAB5))

import conveyor  # noqa: E402
import fridges  # noqa: E402
from petriobj import JAR, Runs, ci95  # noqa: E402
from petriobj import simulate as simulate_serial  # noqa: E402
from pnml import Net  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "out"
SRC = Path(__file__).resolve().parent

__all__ = ["JAR", "OUT", "SRC", "Net", "conveyor", "fridges", "simulate", "stat"]


def simulate(files: list[Path], time: float, reps: int, workers: int = 6) -> dict[Path, Runs]:
    """Кожна мережа в окремій JVM, кілька одночасно: рушій однопотоковий."""
    with ThreadPoolExecutor(workers) as pool:
        parts = pool.map(lambda f: simulate_serial([f], time, reps), files)
        return {f: r for part in parts for f, r in part.items()}


def stat(x: np.ndarray) -> dict[str, float]:
    x = np.asarray(x, dtype=float)
    return {"mean": round(float(x.mean()), 4), "ci": round(ci95(x), 4)}
