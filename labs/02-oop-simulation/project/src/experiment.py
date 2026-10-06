"""Повторні прогони моделі, довірчі інтервали, спільний стиль графіків."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

import funrand
import matplotlib.pyplot as plt
import numpy as np
from elements import Element
from model import Model
from scipy import stats

OUT = Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)


class Estimate(TypedDict):
    mean: float
    half: float


plt.rcParams.update(
    {
        "figure.dpi": 130,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def run(build: Callable[[], list[Element]], time: float, seed: int) -> dict:
    funrand.seed(seed)
    return Model(build()).simulate(time)


def replicate(
    build: Callable[[], list[Element]], time: float, n: int = 30, base_seed: int = 1
) -> list[dict]:
    return [run(build, time, base_seed + i) for i in range(n)]


def summary(values: list[float], confidence: float = 0.95) -> Estimate:
    """Середнє і півширина довірчого інтервалу за t-розподілом Стьюдента."""
    x = np.asarray(values, dtype=float)
    half = stats.t.ppf((1 + confidence) / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return {"mean": float(x.mean()), "half": float(half)}


def metric(runs: list[dict], element: str, key: str) -> Estimate:
    return summary([r["elements"][element][key] for r in runs])


def save_json(name: str, data: dict) -> None:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_fig(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
