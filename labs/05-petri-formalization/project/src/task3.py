"""Задача 3: час очікування, оптимальна місткість n і денна виручка маршрутного таксі."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import minibuses
import numpy as np
from petriobj import Runs, ci95, simulate

OUT = Path(__file__).resolve().parent.parent / "out"
DAY = 600.0
REPS = 200
FARE = 20
SIZES = range(1, 26)


def metrics(r: Runs) -> dict[str, float]:
    cities, buses = (1, 2), ("A", "B")
    cabins = [f"у салоні {b} {c}" for b in buses for c in cities]

    def total(stat: dict[str, np.ndarray], names: list[str]) -> np.ndarray:
        return np.sum([stat[k] for k in names], axis=0)

    carried = {b: r.mark[f"перевезено {b}"] for b in buses}
    boarded = carried["A"] + carried["B"] + total(r.mark, cabins)
    lost = total(r.mark, [f"втрачені пасажири {c}" for c in cities])
    queue_area = total(r.mean, [f"черга {c}" for c in cities]) * DAY
    cabin_area = total(r.mean, cabins) * DAY
    wait = queue_area / boarded
    income = FARE * (carried["A"] + carried["B"])
    m = {
        "wait": wait.mean(),
        "wait_ci": ci95(wait),
        "cabin": (cabin_area / boarded).mean(),
        "queue": (queue_area / DAY / 2).mean(),
        "carried_A": carried["A"].mean(),
        "carried_B": carried["B"].mean(),
        "lost": lost.mean(),
        "lost_share": (lost / (boarded + lost)).mean(),
        "income": income.mean(),
        "net": (income - FARE * lost).mean(),
        "net_ci": ci95(income - FARE * lost),
    }
    return {k: round(float(v), 3) for k, v in m.items()}


def main() -> None:
    files = {}
    for n in SIZES:
        files[n] = OUT / "minibuses" / f"n{n:02d}.pnml"
        minibuses.build(n).write(files[n])
    minibuses.build(25).write(OUT / "task3_minibuses.pnml")

    runs = simulate(list(files.values()), DAY, REPS)
    table = {n: metrics(runs[f]) for n, f in files.items()}
    best = min(table, key=lambda n: table[n]["wait"])

    print(" n   W черга  W салон  черга  перевез A  перевез B  втрачено  виручка  мінус втрати")
    for n, m in table.items():
        print(
            f"{n:2d}  {m['wait']:7.2f}  {m['cabin']:7.2f}  {m['queue']:5.1f}  {m['carried_A']:9.1f}"
            f"  {m['carried_B']:9.1f}  {m['lost']:8.1f}  {m['income']:7.0f}  {m['net']:12.0f}"
        )
    print(f"мінімальний час очікування в черзі: n = {best}, {table[best]['wait']:.2f} хв")

    (OUT / "task3.json").write_text(
        json.dumps(
            {"reps": REPS, "day": DAY, "best": best, "table": table}, ensure_ascii=False, indent=1
        ),
        encoding="utf-8",
    )
    plot(table)


def plot(table: dict[int, dict[str, float]]) -> None:
    n = list(table)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.errorbar(
        n,
        [table[k]["wait"] for k in n],
        yerr=[table[k]["wait_ci"] for k in n],
        marker="o",
        ms=3,
        capsize=2,
        label="у черзі",
    )
    ax1.plot(n, [table[k]["cabin"] for k in n], marker="s", ms=3, label="у салоні до відправлення")
    ax1.set(
        xlabel="кількість місць n",
        ylabel="середній час, хв",
        title="Час очікування пасажира",
        yscale="log",
    )
    ax1.legend()
    ax2.plot(n, [table[k]["income"] for k in n], marker="o", ms=3, label="плата за проїзд")
    ax2.plot(n, [table[k]["net"] for k in n], marker="s", ms=3, label="за вирахуванням втрат")
    ax2.set(xlabel="кількість місць n", ylabel="грн за 10 год", title="Денна виручка")
    ax2.legend()
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "task3_sizes.png", dpi=300)


if __name__ == "__main__":
    main()
