"""Вимірювання часу імітації і теоретична кількість операцій."""

import time
from collections.abc import Callable
from typing import TypedDict

import funrand
import numpy as np
from model import Model

NS = [1, 5, 10, 20, 40, 60, 80, 100, 125, 150, 175, 200]
TIME = 500.0
REPEATS = 3


class Point(TypedDict):
    n: int
    events: int
    seconds: float
    us_per_event: float


def measure(build: Callable[[int], Model], ns: list[int] = NS) -> list[Point]:
    points: list[Point] = []
    for n in ns:
        best, events = float("inf"), 0
        # Мінімум із повторів відсікає випадкові затримки операційної системи.
        for _ in range(REPEATS):
            funrand.seed(1)
            model = build(n)
            start = time.perf_counter()
            events = model.simulate(TIME)["events"]
            best = min(best, time.perf_counter() - start)
        per_event = best / events * 1e6
        points.append({"n": n, "events": events, "seconds": best, "us_per_event": per_event})
        print(f"  N = {n:3}: подій {events:6}, час {best:7.3f} с, {per_event:6.1f} мкс/подію")
    return points


def operations_per_event(n: int) -> int:
    # По одному зверненню до кожного з n + 2 елементів у п'яти проходах циклу
    # Model.simulate і до кожної СМО при підрахунку вимог у мережі.
    elements = n + 2
    return 5 * elements + n


def power_fit(x: list[float], y: list[float]) -> tuple[float, float]:
    p, log_c = np.polyfit(np.log(x), np.log(y), 1)
    return float(p), float(np.exp(log_c))
