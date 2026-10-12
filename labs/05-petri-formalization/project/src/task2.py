"""Задача 2: пропускна здатність виробничої системи за двох варіантів закріплення роботів."""

import json
from pathlib import Path

import numpy as np
import robots
from petriobj import Runs, ci95, simulate

OUT = Path(__file__).resolve().parent.parent / "out"
TIME = 100_000.0
REPS = 20
HOUR = 3600.0


def metrics(r: Runs) -> dict[str, np.ndarray]:
    robot_steps = ("захоплення", "доставка", "холостий", "виклик")
    robots_busy = np.sum([x for n, x in r.busy.items() if n.startswith(robot_steps)], axis=0)
    return {
        "throughput": r.mark["склад"] / TIME * HOUR,
        "arrived": (r.mark["склад"] + r.mark["деталі в П"]) / TIME * HOUR,
        "queue": r.mean["деталі в П"],
        "machine1_busy": r.busy["обробка В1"] / robots.SLOTS,
        "machine1_held": 1 - r.mean["вільні місця В1"] / robots.SLOTS,
        "machine2_busy": r.busy["обробка В2"] / robots.SLOTS,
        "machine2_held": 1 - r.mean["вільні місця В2"] / robots.SLOTS,
        "robots_busy": robots_busy / 3,
        # холостий хід роботів на одну доставлену деталь, с: Σ зайнятих каналів · T / N
        "idle_per_part": np.sum(
            [x for n, x in r.busy.items() if n.startswith(("холостий", "виклик"))], axis=0
        )
        * TIME
        / r.mark["склад"],
    }


def main() -> None:
    files = {}
    for v in (1, 2):
        files[v] = OUT / f"task2_robots_v{v}.pnml"
        robots.build(v).write(files[v])
    runs = simulate(list(files.values()), TIME, REPS)

    m = {v: metrics(runs[f]) for v, f in files.items()}
    result = {
        v: {k: {"mean": round(float(x.mean()), 4), "ci": round(ci95(x), 4)} for k, x in mv.items()}
        for v, mv in m.items()
    }
    t1, t2 = m[1]["throughput"], m[2]["throughput"]
    diff = t1.mean() - t2.mean()
    # прогони варіантів незалежні, тож дисперсії різниці додаються
    diff_ci = 1.96 * np.sqrt(t1.var(ddof=1) / len(t1) + t2.var(ddof=1) / len(t2))

    labels = {
        "throughput": "пропускна здатність, дет./год",
        "arrived": "надійшло, дет./год",
        "queue": "середня черга в пункті прибуття",
        "machine1_busy": "В1: частка каналів в обробці",
        "machine1_held": "В1: частка зайнятих місць",
        "machine2_busy": "В2: частка каналів в обробці",
        "machine2_held": "В2: частка зайнятих місць",
        "robots_busy": "роботи: завантаження",
        "idle_per_part": "холостий хід на деталь, с",
    }
    print(f"{'':40s} {'варіант 1':>18s} {'варіант 2':>18s}")
    for k, label in labels.items():
        cells = [f"{result[v][k]['mean']:9.3f} ± {result[v][k]['ci']:.3f}" for v in (1, 2)]
        print(f"{label:40s} {cells[0]:>18s} {cells[1]:>18s}")
    print(f"різниця пропускної здатності 1 − 2: {diff:.2f} ± {diff_ci:.2f} дет./год")

    (OUT / "task2.json").write_text(
        json.dumps(
            {
                "time": TIME,
                "reps": REPS,
                "variants": result,
                "diff": {"mean": round(float(diff), 3), "ci": round(float(diff_ci), 3)},
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
