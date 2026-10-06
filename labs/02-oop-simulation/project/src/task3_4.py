"""Завдання 3–4: модель за схемою 2.1 і її верифікація.

Схема: CREATE → PROCESS 1 → PROCESS 2 → PROCESS 3 → DISPOSE.
Верифікація — перевірка напрямку реакції: змінюємо одну вхідну
змінну чи параметр і дивимось, чи змінюються вихідні показники так, як
цього вимагає логіка моделі.
"""

from itertools import pairwise
from typing import TypedDict

import matplotlib.pyplot as plt
from elements import Create, Dispose, Process
from experiment import Estimate, metric, replicate, run, save_fig, save_json

TIME = 10_000.0
RUNS = 20
BASE = {"create": 2.0, "p1": 1.0, "p2": 1.5, "p3": 0.8, "q1": 5, "q2": 5, "q3": 5}
NAMES = ["PROCESS 1", "PROCESS 2", "PROCESS 3"]


def build_chain(**overrides):
    cfg = BASE | overrides
    dist = cfg.get("dist", "exp")
    c = Create("CREATE", cfg["create"], distribution=dist)
    ps = [
        Process(name, cfg[f"p{i}"], max_queue=cfg[f"q{i}"], distribution=dist)
        for i, name in enumerate(NAMES, start=1)
    ]
    d = Dispose("DISPOSE")
    c.set_next(ps[0])
    ps[0].set_next(ps[1])
    ps[1].set_next(ps[2])
    ps[2].set_next(d)
    return [c, *ps, d]


def balance(r: dict) -> dict:
    """Кожна вимога або відмовлена, або вийшла, або ще в системі."""
    total = r["failed"] + r["left"] + r["in_system"]
    return {"created": r["created"], "accounted": total, "ok": total == r["created"]}


def measure(**overrides) -> dict:
    runs = replicate(lambda: build_chain(**overrides), TIME, n=RUNS)
    out = {}
    for name in NAMES:
        out[name] = {k: metric(runs, name, k) for k in ["mean_load", "mean_queue", "p_failure"]}
    out["balance_ok"] = all(balance(r)["ok"] for r in runs)
    return out


class Experiment(TypedDict):
    id: str
    param: str
    label: str
    values: list[float]
    expect: str
    check: list[tuple[str, str, str]]


# Кожен рядок: що змінюємо, значення, і яку реакцію вимагає логіка моделі.
EXPERIMENTS: list[Experiment] = [
    {
        "id": "λ",
        "param": "create",
        "label": "середній інтервал надходжень",
        "values": [1.5, 2.0, 3.0],
        "expect": "інтервал ↑ ⇒ завантаження, черги і відмови в усіх пристроях ↓",
        "check": [(n, k, "down") for n in NAMES for k in ["mean_load", "mean_queue"]],
    },
    {
        "id": "t2",
        "param": "p2",
        "label": "середній час обслуговування PROCESS 2",
        "values": [1.0, 1.5, 2.0],
        "expect": "час P2 ↑ ⇒ завантаження, черга і відмови P2 ↑; потік у P3 ↓; P1 не змінюється",
        "check": [
            ("PROCESS 2", "mean_load", "up"),
            ("PROCESS 2", "mean_queue", "up"),
            ("PROCESS 2", "p_failure", "up"),
            ("PROCESS 3", "mean_load", "down"),
            ("PROCESS 1", "mean_load", "flat"),
        ],
    },
    {
        "id": "q2",
        "param": "q2",
        "label": "місць у черзі PROCESS 2",
        "values": [1, 5, 10],
        "expect": "черга P2 довша ⇒ відмови P2 ↓, середня черга P2 ↑, у P3 проходить більше",
        "check": [
            ("PROCESS 2", "p_failure", "down"),
            ("PROCESS 2", "mean_queue", "up"),
            ("PROCESS 3", "mean_load", "up"),
        ],
    },
    {
        "id": "t1",
        "param": "p1",
        "label": "середній час обслуговування PROCESS 1",
        "values": [0.5, 1.0, 1.5],
        "expect": "час P1 ↑ ⇒ завантаження і черга P1 ↑",
        "check": [("PROCESS 1", "mean_load", "up"), ("PROCESS 1", "mean_queue", "up")],
    },
]


def trend(series: list[Estimate], direction: str) -> bool:
    means = [s["mean"] for s in series]
    halves = [s["half"] for s in series]
    if direction == "up":
        return all(b > a for a, b in pairwise(means))
    if direction == "down":
        return all(b < a for a, b in pairwise(means))
    # «не змінюється» — крайні значення в межах довірчих інтервалів одне одного
    return abs(means[-1] - means[0]) <= halves[0] + halves[-1]


def verification() -> list[dict]:
    rows = []
    for exp in EXPERIMENTS:
        results = [measure(**{exp["param"]: v}) for v in exp["values"]]
        checks = []
        for name, key, direction in exp["check"]:
            series = [res[name][key] for res in results]
            checks.append(
                {
                    "element": name,
                    "metric": key,
                    "direction": direction,
                    "ok": trend(series, direction),
                }
            )
        rows.append(
            {**exp, "results": results, "checks": checks, "ok": all(c["ok"] for c in checks)}
        )
    return rows


def deterministic() -> dict:
    """Детермінований прогін: без черг і відмов, завантаження рівно t / інтервал."""
    r = run(lambda: build_chain(dist="const"), 1000.0, seed=0)
    loads = {n: r["elements"][n]["mean_load"] for n in NAMES}
    expected = {n: BASE[f"p{i}"] / BASE["create"] for i, n in enumerate(NAMES, start=1)}
    queues = {n: r["elements"][n]["mean_queue"] for n in NAMES}
    fails = {n: r["elements"][n]["failure"] for n in NAMES}
    ok = all(abs(loads[n] - expected[n]) < 1e-2 for n in NAMES) and not any(fails.values())
    return {"loads": loads, "expected": expected, "queues": queues, "failures": fails, "ok": ok}


def plot_chain(base: dict):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    titles = {
        "mean_load": "середнє завантаження",
        "mean_queue": "середня довжина черги",
        "p_failure": "ймовірність відмови",
    }
    for ax, (key, title) in zip(axes, titles.items(), strict=True):
        m = [base[n][key]["mean"] for n in NAMES]
        h = [base[n][key]["half"] for n in NAMES]
        ax.bar(["P1", "P2", "P3"], m, yerr=h, capsize=5, color=["#4c78a8", "#e45756", "#4c78a8"])
        ax.set_title(title)
    fig.suptitle(
        "Схема 2.1 з базовими параметрами: P2 — вузьке місце (20 прогонів, T = 10 000)",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "04_chain.png")


def plot_verification(rows: list[dict]):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, row in zip(axes.flat, rows, strict=True):
        for name, color in zip(NAMES, ["#4c78a8", "#e45756", "#54a24b"], strict=True):
            key = "p_failure" if row["id"] == "q2" and name == "PROCESS 2" else "mean_load"
            m = [res[name][key]["mean"] for res in row["results"]]
            h = [res[name][key]["half"] for res in row["results"]]
            label = f"{name}: {'відмови' if key == 'p_failure' else 'завантаження'}"
            ax.errorbar(row["values"], m, yerr=h, fmt="o-", capsize=4, color=color, label=label)
        ax.set_xlabel(row["label"])
        ax.set_title(f"{row['label']} — {'✓' if row['ok'] else '✗'}", fontsize=10)
        ax.legend(fontsize=8)
    save_fig(fig, "05_verification.png")


def main():
    base = measure()
    det = deterministic()
    rows = verification()
    plot_chain(base)
    plot_verification(rows)
    save_json(
        "task3_4.json",
        {"base": base, "deterministic": det, "verification": rows, "runs": RUNS, "time": TIME},
    )

    print("базова схема (20 прогонів, T = 10 000):")
    for n in NAMES:
        s = base[n]
        print(
            f"  {n}: завантаження {s['mean_load']['mean']:.3f}, "
            f"черга {s['mean_queue']['mean']:.3f}, відмови {s['p_failure']['mean']:.4f}"
        )
    print(f"  баланс потоків: {'сходиться' if base['balance_ok'] else 'НЕ сходиться'}")
    print(f"детермінований прогін: {'OK' if det['ok'] else 'FAIL'} {det['loads']}")
    for row in rows:
        mark = "OK" if row["ok"] else "FAIL"
        print(f"{mark}  {row['label']}: {row['expect']}")
        for c in row["checks"]:
            if not c["ok"]:
                print(f"      не виконано: {c}")


if __name__ == "__main__":
    main()
