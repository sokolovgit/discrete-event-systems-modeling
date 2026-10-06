"""Завдання 1: перевірка універсального алгоритму на еталонній мережі та маршрут за пріоритетом."""

from typing import TypedDict

import funrand
import matplotlib.pyplot as plt
import numpy as np
from elements import Create, Dispose, Process
from experiment import Estimate, fmt, metric, replicate, save_fig, save_json, summary
from model import Model

ANALYTIC = {
    "СМО1": {"mean_queue": 1.786, "mean_load": 0.714},
    "СМО2": {"mean_queue": 0.003, "mean_load": 0.054},
    "СМО3": {"mean_queue": 0.004, "mean_load": 0.062},
    "СМО4": {"mean_queue": 0.00001, "mean_load": 0.036},
}


class BenchRow(TypedDict):
    name: str
    queue: Estimate
    load: Estimate
    ref: dict[str, float]


def benchmark() -> Model:
    c = Create("Надходження", lambda job: funrand.exp(2.0))
    q1 = Process("СМО1", lambda job: funrand.exp(0.6))
    q2 = Process("СМО2", lambda job: funrand.exp(0.3))
    q3 = Process("СМО3", lambda job: funrand.exp(0.4))
    q4 = Process("СМО4", lambda job: funrand.exp(0.1), channels=2)
    c.set_next(q1)
    q1.set_routes([(q2, 0.15), (q3, 0.13), (q4, 0.30)])
    for q in (q2, q3, q4):
        q.set_next(q1)
    return Model([c, q1, q2, q3, q4])


def priority_demo(use_reserve: bool) -> Model:
    c = Create("Надходження", lambda job: funrand.exp(1.0))
    main = Process("Основна", lambda job: funrand.exp(0.9), max_queue=2)
    reserve = Process("Резервна", lambda job: funrand.exp(0.9), max_queue=2)
    out = Dispose("Вихід")
    if use_reserve:
        c.set_priority([main, reserve])
    else:
        c.set_next(main)
    main.set_next(out)
    reserve.set_next(out)
    return Model([c, main, reserve, out])


def main() -> None:
    runs = replicate(benchmark, time=10_000, n=30)
    rows: list[BenchRow] = []
    print("Еталонна мережа, 30 прогонів по 10 000 од. часу:")
    print(f"{'СМО':6} {'черга':>18} {'еталон':>8} {'зайнятість':>18} {'еталон':>8}")
    for name, ref in ANALYTIC.items():
        q = metric(runs, name, "mean_queue")
        load = metric(runs, name, "mean_load")
        rows.append({"name": name, "queue": q, "load": load, "ref": ref})
        print(
            f"{name:6} {fmt(q, 4):>18} {ref['mean_queue']:>8}"
            f" {fmt(load, 4):>18} {ref['mean_load']:>8}"
        )

    demo = {}
    for use_reserve in (False, True):
        r = replicate(lambda u=use_reserve: priority_demo(u), time=10_000, n=30)
        key = "з резервною" if use_reserve else "без резервної"
        demo[key] = {
            "p_failure": metric(r, "Основна", "p_failure"),
            "to_reserve": metric(r, "Резервна", "arrivals"),
            "arrivals": metric(r, "Основна", "arrivals"),
            "lost": summary([x["failed"] / x["created"] for x in r]),
        }
        print(f"Маршрут за пріоритетом, {key}: частка втрачених {fmt(demo[key]['lost'], 4)}")

    save_json("task1.json", {"benchmark": rows, "priority": demo})

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    x = np.arange(len(rows))
    for ax, key, ref_key, title in (
        (axes[0], "queue", "mean_queue", "середня довжина черги"),
        (axes[1], "load", "mean_load", "середня зайнятість пристроїв"),
    ):
        ax.bar(
            x - 0.2,
            [r[key]["mean"] for r in rows],
            0.4,
            yerr=[r[key]["half"] for r in rows],
            label="імітація",
            capsize=3,
        )
        ax.bar(x + 0.2, [r["ref"][ref_key] for r in rows], 0.4, label="аналітичний розрахунок")
        ax.set_xticks(x, [r["name"] for r in rows])
        ax.set_title(title)
        ax.legend()
    save_fig(fig, "01_benchmark.png")


if __name__ == "__main__":
    main()
