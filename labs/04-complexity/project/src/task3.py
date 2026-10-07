"""Завдання 3: теоретична оцінка складності O(v · timeMod · k) і порівняння з вимірюванням."""

import json

import matplotlib.pyplot as plt
import numpy as np
from complexity import TIME, operations_per_event
from experiment import OUT, save_fig, save_json
from networks import ARRIVAL


def expected_events(structure: str, n: int) -> float:
    per_job = n + 1 if structure == "chain" else 2
    return per_job * TIME / ARRIVAL


def main() -> None:
    result = {}
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for structure, label in (("chain", "ланцюжок"), ("parallel", "паралельні гілки")):
        name = "task2.json" if structure == "chain" else "task4.json"
        points = json.loads((OUT / name).read_text(encoding="utf-8"))["points"]
        # Фактична кількість подій: на початку прогону ланцюжок ще не заповнений.
        ops = [q["events"] * operations_per_event(q["n"]) for q in points]
        expected = [expected_events(structure, q["n"]) for q in points]
        seconds = [q["seconds"] for q in points]
        a = float(np.dot(ops, seconds) / np.dot(ops, ops))
        r2 = 1 - np.sum((np.array(seconds) - a * np.array(ops)) ** 2) / np.sum(
            (np.array(seconds) - np.mean(seconds)) ** 2
        )
        result[structure] = {
            "ns_per_op": a * 1e9,
            "r2": float(r2),
            "ops": ops,
            "expected_events": expected,
        }
        print(f"{label}: {a * 1e9:.0f} нс на операцію, R² = {r2:.4f}")
        ax.plot(ops, seconds, "o", label=f"{label}, $R^2$ = {r2:.3f}")
        ax.plot(ops, [a * w for w in ops], "--", color="0.5")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("теоретична кількість операцій $v \\cdot timeMod \\cdot k$")
    ax.set_ylabel("виміряний час, с")
    ax.legend()
    save_fig(fig, "03_theory_vs_measured.png")
    save_json("task3.json", result)


if __name__ == "__main__":
    main()
