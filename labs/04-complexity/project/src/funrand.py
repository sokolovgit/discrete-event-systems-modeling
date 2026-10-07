"""Генератори часових затримок."""

import math

import numpy as np

_rng = np.random.default_rng(0)


def seed(value: int) -> None:
    global _rng
    _rng = np.random.default_rng(value)


def _uniform01() -> float:
    # Нуль відкидаємо, бо ln 0 = -inf.
    a = 0.0
    while a == 0.0:
        a = _rng.random()
    return a


def exp(mean: float) -> float:
    return -mean * math.log(_uniform01())


def unif(low: float, high: float) -> float:
    return low + _uniform01() * (high - low)


def norm(mean: float, dev: float) -> float:
    return mean + dev * _rng.standard_normal()


def erlang(mean: float, k: int) -> float:
    return -mean / k * sum(math.log(_uniform01()) for _ in range(k))


def choice(values: list, probs: list[float]):
    u = _uniform01()
    acc = 0.0
    for value, p in zip(values, probs, strict=True):
        acc += p
        if u <= acc:
            return value
    return values[-1]
