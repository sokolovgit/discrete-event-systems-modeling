"""Завдання 5: PROCESS з кількома ідентичними пристроями.

Кожен канал має свій момент звільнення, tnext елемента — найближчий з них.
Звірка з аналітичною M/M/c/K при c = 1…4 і однаковому навантаженні.
"""

from typing import TypedDict

import matplotlib.pyplot as plt
import theory
from elements import Create, Dispose, Process
from experiment import Estimate, metric, replicate, save_fig, save_json

CREATE_MEAN, PROCESS_MEAN, MAX_QUEUE = 0.5, 1.0, 5
CHANNELS = [1, 2, 3, 4]
TIME, RUNS = 10_000.0, 20
KEYS = {
    "p_failure": "ймовірність відмови",
    "mean_queue": "середня довжина черги",
    "mean_load": "середня кількість зайнятих каналів",
}


class Row(TypedDict):
    channels: int
    sim: dict[str, Estimate]
    theory: dict[str, float]
    within: dict[str, bool]


def build(channels: int):
    c = Create("CREATE", CREATE_MEAN)
    p = Process("PROCESS", PROCESS_MEAN, channels=channels, max_queue=MAX_QUEUE)
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    return [c, p, d]


def main():
    rows: list[Row] = []
    for ch in CHANNELS:
        runs = replicate(lambda ch=ch: build(ch), TIME, n=RUNS)
        th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, ch, MAX_QUEUE)
        sim = {k: metric(runs, "PROCESS", k) for k in [*KEYS, "utilization"]}
        inside = {k: abs(sim[k]["mean"] - th[k]) <= sim[k]["half"] for k in KEYS}
        rows.append({"channels": ch, "sim": sim, "theory": th, "within": inside})

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (key, title) in zip(axes, KEYS.items(), strict=True):
        ax.errorbar(
            CHANNELS,
            [r["sim"][key]["mean"] for r in rows],
            yerr=[r["sim"][key]["half"] for r in rows],
            fmt="o",
            capsize=5,
            ms=7,
            label="імітація, 20 прогонів",
        )
        ax.plot(
            CHANNELS,
            [r["theory"][key] for r in rows],
            "--",
            color="#f58518",
            label="теорія M/M/c/5",
        )
        ax.set_xticks(CHANNELS)
        ax.set_xlabel("кількість каналів c")
        ax.set_title(title)
        ax.legend(fontsize=8)
    fig.suptitle(
        "Багатоканальний PROCESS: λ = 2, середній час обслуговування 1, 5 місць у черзі",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "06_multichannel.png")
    save_json("task5.json", {"rows": rows, "time": TIME, "runs": RUNS})

    for r in rows:
        s, t = r["sim"], r["theory"]
        print(
            f"c={r['channels']}: "
            f"відмови {s['p_failure']['mean']:.4f} (теорія {t['p_failure']:.4f}), "
            f"черга {s['mean_queue']['mean']:.3f} ({t['mean_queue']:.3f}), "
            f"зайнято {s['mean_load']['mean']:.3f} ({t['mean_load']:.3f})"
        )


if __name__ == "__main__":
    main()
