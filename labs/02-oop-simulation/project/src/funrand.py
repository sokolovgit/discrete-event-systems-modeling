"""Генератори часових затримок — аналог FunRand з методички (с. 8)."""

import math

import numpy as np

_rng = np.random.default_rng(0)


def seed(value: int) -> None:
    """Перезапустити генератор: один seed — один відтворюваний прогін."""
    global _rng
    _rng = np.random.default_rng(value)


def _uniform01() -> float:
    # Нуль відкидаємо, бо ln 0 = -inf — той самий прийом, що й у методичці.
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
