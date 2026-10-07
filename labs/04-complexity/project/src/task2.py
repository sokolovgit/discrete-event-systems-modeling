"""Завдання 2: експериментальна оцінка складності для ланцюжка з N СМО."""

import matplotlib.pyplot as plt
from complexity import TIME, measure, power_fit
from experiment import save_fig, save_json
from networks import chain


def main() -> None:
    print(f"Ланцюжок, час моделювання {TIME:.0f}:")
    points = measure(chain)
    tail = [p for p in points if p["n"] >= 20]
    p, c = power_fit([q["n"] + 1 for q in tail], [q["seconds"] for q in tail])
    print(f"  апроксимація t ≈ {c:.2e} · (N + 1)^{p:.2f}")
    save_json("task2.json", {"time": TIME, "points": points, "fit": {"power": p, "coef": c}})

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    x = [q["n"] + 1 for q in points]
    ax[0].plot(x, [q["seconds"] for q in points], "o-", label="вимірювання")
    ax[0].plot(x, [c * v**p for v in x], "--", label=f"$c\\,(N+1)^{{{p:.2f}}}$")
    ax[0].set_xlabel("кількість подій у моделі, N + 1")
    ax[0].set_ylabel("час імітації, с")
    ax[0].legend()
    ax[1].plot(x, [q["events"] for q in points], "o-", color="#54a24b")
    ax[1].set_xlabel("кількість подій у моделі, N + 1")
    ax[1].set_ylabel("оброблено подій за прогон")
    save_fig(fig, "01_chain_time.png")


if __name__ == "__main__":
    main()
