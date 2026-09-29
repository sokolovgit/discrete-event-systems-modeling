"""Завдання 6: вихід PROCESS у кілька блоків, з поверненням у попередні.

Модель — еталонна мережа з Лекції 6 (kb/reference/qn-benchmark.md): після СМО1
вимога йде в СМО2, СМО3, СМО4 або виходить; з СМО2–СМО4 повертається в СМО1.
СМО4 двоканальна, тож тест перевіряє одразу завдання 5 і 6.
"""

import matplotlib.pyplot as plt
import numpy as np
import theory
from elements import Create, Dispose, Process
from experiment import metric, replicate, save_fig, save_json, summary

TIME, RUNS = 20_000.0, 20
NODES = ["СМО1", "СМО2", "СМО3", "СМО4"]
MEANS = [0.6, 0.3, 0.4, 0.1]
CHANNELS = [1, 1, 1, 2]
ROUTES = {"СМО2": 0.15, "СМО3": 0.13, "СМО4": 0.30}

# Аналітичний розв'язок, наведений у Лекції 6, сл.6.
LECTURE = {
    "mean_queue": [1.786, 0.003, 0.004, 0.00001],
    "mean_load": [0.714, 0.054, 0.062, 0.036],
}


def build():
    c = Create("CREATE", 2.0)
    s = {n: Process(n, t, channels=k) for n, t, k in zip(NODES, MEANS, CHANNELS, strict=True)}
    d = Dispose("DISPOSE")
    c.set_next(s["СМО1"])
    s["СМО1"].set_routes([(s[n], p) for n, p in ROUTES.items()] + [(d, 1 - sum(ROUTES.values()))])
    for n in ["СМО2", "СМО3", "СМО4"]:
        s[n].set_next(s["СМО1"])
    return [c, *s.values(), d]


def main():
    runs = replicate(build, TIME, n=RUNS)
    net = theory.open_network(
        [1 / 2.0, 0, 0, 0],
        [[0, *ROUTES.values()], [1, 0, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0]],
        MEANS,
        CHANNELS,
    )
    sim = {
        n: {k: metric(runs, n, k) for k in ["mean_queue", "mean_load", "arrivals"]} for n in NODES
    }

    # Частоти маршрутів із СМО1 і кількість проходжень через СМО1 на одну вимогу.
    shares = {}
    for target in [*ROUTES, "DISPOSE"]:
        shares[target] = summary(
            [
                r["elements"]["СМО1"]["routed"].get(target, 0) / r["elements"]["СМО1"]["served"]
                for r in runs
            ]
        )
    visits = summary([r["elements"]["СМО1"]["arrivals"] / r["created"] for r in runs])

    table = []
    for i, n in enumerate(NODES):
        table.append(
            {
                "node": n,
                "sim_queue": sim[n]["mean_queue"],
                "sim_load": sim[n]["mean_load"],
                "lecture_queue": LECTURE["mean_queue"][i],
                "lecture_load": LECTURE["mean_load"][i],
                "theory": net[i],
            }
        )

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
    x = np.arange(len(NODES))
    for ax, key, title, log in [
        (axes[0], "mean_load", "середня кількість зайнятих каналів", False),
        (axes[1], "mean_queue", "середня довжина черги (лог. шкала)", True),
    ]:
        m = [sim[n][key]["mean"] for n in NODES]
        h = [sim[n][key]["half"] for n in NODES]
        ax.bar(x - 0.2, m, 0.4, yerr=h, capsize=4, label="імітація, 20 прогонів", color="#4c78a8")
        ax.bar(x + 0.2, LECTURE[key], 0.4, label="аналітика, Лекція 6", color="#f58518")
        ax.set_xticks(x, NODES)
        ax.set_title(title)
        if log:
            ax.set_yscale("log")
        ax.legend(fontsize=8)
    targets = [*ROUTES, "DISPOSE"]
    expected = [*ROUTES.values(), 1 - sum(ROUTES.values())]
    axes[2].bar(
        np.arange(4) - 0.2,
        [shares[t]["mean"] for t in targets],
        0.4,
        label="імітація",
        color="#4c78a8",
    )
    axes[2].bar(np.arange(4) + 0.2, expected, 0.4, label="задано", color="#f58518")
    axes[2].set_xticks(np.arange(4), ["→ СМО2", "→ СМО3", "→ СМО4", "→ вихід"])
    axes[2].set_title("куди йдуть вимоги після СМО1")
    axes[2].legend(fontsize=8)
    fig.suptitle(
        "Мережа з поверненням у СМО1 (Лекція 6): імітація проти аналітичного розв'язку",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "07_network.png")
    save_json(
        "task6.json",
        {
            "table": table,
            "shares": shares,
            "visits": visits,
            "visits_theory": 1 / (1 - sum(ROUTES.values())),
            "time": TIME,
            "runs": RUNS,
        },
    )

    for row in table:
        q, load = row["sim_queue"], row["sim_load"]
        print(
            f"{row['node']}: зайнято {load['mean']:.4f} ± {load['half']:.4f} "
            f"(лекція {row['lecture_load']}), "
            f"черга {q['mean']:.5f} ± {q['half']:.5f} (лекція {row['lecture_queue']})"
        )
    v = f"{visits['mean']:.3f} ± {visits['half']:.3f}"
    print(f"проходжень через СМО1 на вимогу: {v} (теорія {1 / 0.42:.3f})")
    for t, e in zip(targets, expected, strict=True):
        print(f"  частка → {t}: {shares[t]['mean']:.4f} ± {shares[t]['half']:.4f} (задано {e:.2f})")


if __name__ == "__main__":
    main()
