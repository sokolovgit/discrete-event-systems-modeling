"""Швидка звірка моделі з еталонами — одна команда для захисту (`just verify`)."""

import sys

import task1_2
import task3_4
import task6
import theory
from elements import Create, Dispose, Process
from experiment import metric, replicate, run
from model import Model


def check_trace() -> bool:
    rows = task1_2.trace()
    return [(r["event"], r["queue"], r["busy"]) for r in rows] == task1_2.TRACE_EXPECTED


def check_two_channels() -> bool:
    # Надходження 0, 1, 2; обслуговування по 3; два канали: третя вимога чекає до t = 3.
    c = Create("CREATE", delays=[1, 1])
    p = Process("PROCESS", channels=2, delays=[3, 3, 3])
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    model = Model([c, p, d], trace=True)
    model.simulate(10.0)
    got = [
        (e["time"], e["state"]["PROCESS"]["queue"], e["state"]["PROCESS"]["busy"])
        for e in model.log
    ]
    expected = [(0, 0, 1), (1, 0, 2), (2, 1, 2), (3, 0, 2), (4, 0, 1), (6, 0, 0)]
    return got == expected and d.quantity == 3


def check_balance() -> bool:
    ok = True
    for seed in range(5):
        r = run(task3_4.build_chain, 5000.0, seed=seed)
        ok &= task3_4.balance(r)["ok"]
        r = run(task6.build, 5000.0, seed=seed)
        ok &= r["created"] == r["left"] + r["in_system"] + r["failed"]
    return ok


def check_mm1k() -> bool:
    runs = replicate(task1_2.build_single, 10_000.0, n=15)
    th = theory.mmck(0.5, 1.0, 1, 5)
    return all(
        abs(metric(runs, "PROCESS", k)["mean"] - th[k]) <= 2 * metric(runs, "PROCESS", k)["half"]
        for k in ["mean_load", "mean_queue", "p_failure"]
    )


def check_network() -> bool:
    runs = replicate(task6.build, 10_000.0, n=10)
    return all(
        abs(metric(runs, n, "mean_load")["mean"] - task6.LECTURE["mean_load"][i]) < 0.02
        for i, n in enumerate(task6.NODES)
    )


CHECKS = [
    ("траса одноканальної моделі = таблиця сл.13 Лекції 3.1", check_trace),
    ("траса двоканальної моделі на детермінованих часах", check_two_channels),
    ("баланс потоків у схемі 2.1 і в мережі з поверненням", check_balance),
    ("одноканальна модель ≈ аналітична M/M/1/5", check_mm1k),
    ("мережа з поверненням ≈ аналітичний розв'язок Лекції 6", check_network),
]


def main():
    failed = 0
    for title, fn in CHECKS:
        ok = fn()
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {title}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
