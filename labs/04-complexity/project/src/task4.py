"""Завдання 4: той самий експеримент для паралельних гілок з N СМО."""

import json

import matplotlib.pyplot as plt
from complexity import TIME, measure, power_fit
from experiment import OUT, save_fig, save_json
from networks import parallel


def main() -> None:
    print(f"Паралельні гілки, час моделювання {TIME:.0f}:")
    points = measure(parallel)
    tail = [p for p in points if p["n"] >= 20]
    p, c = power_fit([q["n"] + 1 for q in tail], [q["seconds"] for q in tail])
    print(f"  апроксимація t ≈ {c:.2e} · (N + 1)^{p:.2f}")
    save_json("task4.json", {"time": TIME, "points": points, "fit": {"power": p, "coef": c}})

    chain_points = json.loads((OUT / "task2.json").read_text(encoding="utf-8"))["points"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for data, label in ((chain_points, "ланцюжок"), (points, "паралельні гілки")):
        x = [q["n"] + 1 for q in data]
        ax[0].plot(x, [q["seconds"] for q in data], "o-", label=label)
        ax[1].plot(x, [q["us_per_event"] for q in data], "o-", label=label)
    ax[0].set_yscale("log")
    ax[0].set_ylabel("час імітації, с")
    ax[1].set_ylabel("час на одну подію, мкс")
    for a in ax:
        a.set_xlabel("кількість подій у моделі, N + 1")
        a.legend()
    save_fig(fig, "02_structures.png")


if __name__ == "__main__":
    main()
