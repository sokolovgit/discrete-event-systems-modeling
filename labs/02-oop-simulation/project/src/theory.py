"""Аналітичні розв'язки для звірки імітації: M/M/c/K і відкрита мережа СМО."""

import math

import numpy as np


def mmck(lam: float, mean_service: float, channels: int = 1, max_queue: float = math.inf) -> dict:
    """Система M/M/c з max_queue місцями в черзі (inf — черга не обмежена).

    Повертає ймовірність відмови, середню довжину черги і середню кількість
    зайнятих пристроїв — ті самі показники, що рахує Process.
    """
    a = lam * mean_service
    c = channels
    if math.isinf(max_queue):
        if a >= c:
            raise ValueError("необмежена черга при a >= c не має стаціонарного режиму")
        top = c + 2000
    else:
        top = c + int(max_queue)
    n = np.arange(top + 1)
    log_p = np.where(
        n <= c,
        n * math.log(a) - np.array([math.lgamma(k + 1) for k in n]),
        c * math.log(a) - math.lgamma(c + 1) + (n - c) * math.log(a / c),
    )
    p = np.exp(log_p - log_p.max())
    p /= p.sum()
    p_fail = 0.0 if math.isinf(max_queue) else float(p[-1])
    return {
        "p_failure": p_fail,
        "mean_queue": float(np.sum(np.maximum(n - c, 0) * p)),
        "mean_load": a * (1 - p_fail),
        "utilization": a * (1 - p_fail) / c,
    }


def open_network(
    lam_ext: list[float], routing: list[list[float]], mean_service: list[float], channels: list[int]
) -> list[dict]:
    """Відкрита мережа з необмеженими чергами (мережа Джексона).

    routing[i][j] — ймовірність переходу з вузла i у вузол j. Інтенсивності
    потоків знаходяться з рівнянь балансу λ = λ_ext + λ·P, а далі кожен вузол
    розраховується як незалежна M/M/c.
    """
    p = np.array(routing, dtype=float)
    lam = np.linalg.solve(np.eye(len(lam_ext)) - p.T, np.array(lam_ext, dtype=float))
    return [
        {"lambda": float(l), **mmck(float(l), t, c)}
        for l, t, c in zip(lam, mean_service, channels, strict=True)
    ]
