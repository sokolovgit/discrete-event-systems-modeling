"""Пункт 2: модель конвеєра з практикуму 5 – базовий прогін і верифікація зміною параметрів."""

import json

import matplotlib.pyplot as plt
import numpy as np
from common import OUT, conveyor, simulate, stat

TIME = 20_000.0
REPS = 50
GRID_REPS = 20
BASE = {"arrival": 0.25, "service": 1.0, "travel": 1.0, "ret": 5.0}
# кожен варіант змінює один параметр базової моделі
VARIANTS = [
    ("базова модель", {}),
    ("надходження 2 дет./хв", {"arrival": 0.5}),
    ("надходження 4,5 дет./хв", {"arrival": 1 / 4.5}),
    ("обробка 0,5 хв", {"service": 0.5}),
    ("обробка 1,1 хв", {"service": 1.1}),
    ("переїзд 0,5 хв", {"travel": 0.5}),
    ("переїзд 2 хв", {"travel": 2.0}),
    ("повернення 1 хв", {"ret": 1.0}),
    ("повернення 10 хв", {"ret": 10.0}),
]
SWEEP = [2.0, 1.0, 0.5, 1 / 3, 1 / 3.5, 0.25, 1 / 4.25, 1 / 4.5]


def metrics(r, p: dict) -> dict[str, np.ndarray]:
    devices = range(1, conveyor.DEVICES + 1)
    rate = 1 / p["arrival"]
    load = {i: 1 - r.mean[f"пристрій {i} вільний"] for i in devices}
    processed = np.sum([r.mark[f"оброблено {i}"] for i in devices], axis=0)
    # деталі в системі – це маркери всередині переходів обробки, переїздів і повернення
    in_system = np.sum([r.busy[n] for n in r.busy if n.startswith(("обробка", "переїзд"))], axis=0)
    m = {f"load{i}": load[i] for i in devices}
    m |= {f"share{i}": r.mark[f"оброблено {i}"] / processed for i in devices}
    return m | {
        "busy": np.sum(list(load.values()), axis=0),
        "in_system": in_system,
        "time_in_system": in_system / rate,
        "returns_per_part": r.busy["переїзд до 1-го"] / p["ret"] / rate,
        "processed": processed / TIME,
        "on_belt": np.sum([r.busy[n] for n in r.busy if n.startswith("переїзд")], axis=0),
    }


def run(variants: list[tuple[str, dict]], reps: int) -> list[dict]:
    params = [BASE | kw for _, kw in variants]
    paths = []
    for k, p in enumerate(params):
        path = OUT / "conveyor" / f"v{k}.pnml"
        conveyor.build(**p).write(path)
        paths.append(path)
    runs = simulate(paths, TIME, reps)
    return [
        {"name": name, "params": p, **{k: stat(v) for k, v in metrics(runs[path], p).items()}}
        for (name, _), p, path in zip(variants, params, paths, strict=True)
    ]


def main() -> None:
    path = OUT / "part2_conveyor.pnml"
    conveyor.build(**BASE).write(path)
    base = run([("базова модель", {})], REPS)[0]
    grid = run(VARIANTS, GRID_REPS)
    sweep = run([(f"{1 / a:.2f} дет./хв", {"arrival": a}) for a in SWEEP], GRID_REPS)

    print(f"базова модель, {REPS} прогонів по {TIME:.0f} хв")
    for k in ("time_in_system", "in_system", "busy", "returns_per_part", "processed"):
        print(f"  {k:18s} {base[k]['mean']:8.3f} ± {base[k]['ci']:.3f}")
    print("  завантаження", [base[f"load{i}"]["mean"] for i in range(1, 6)])
    print("\nверифікація")
    head = "варіант", "λτ", "зайнято", "1-й", "5-й", "час", "повернень", "оброблено/хв"
    print("{:26s} {:>5s} {:>8s} {:>6s} {:>6s} {:>7s} {:>9s} {:>12s}".format(*head))
    for g in grid:
        p = g["params"]
        print(
            f"{g['name']:26s} {p['service'] / p['arrival']:5.2f} {g['busy']['mean']:8.3f}"
            f" {g['load1']['mean']:6.3f} {g['load5']['mean']:6.3f}"
            f" {g['time_in_system']['mean']:7.2f} {g['returns_per_part']['mean']:9.3f}"
            f" {g['processed']['mean']:12.3f}"
        )

    (OUT / "part2.json").write_text(
        json.dumps(
            {
                "time": TIME,
                "reps": REPS,
                "grid_reps": GRID_REPS,
                "base": base,
                "grid": grid,
                "sweep": sweep,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    plot(sweep)


def plot(sweep: list[dict]) -> None:
    rate = [1 / s["params"]["arrival"] for s in sweep]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8))
    a1.plot(rate, [s["busy"]["mean"] for s in sweep], "o-", color="#4C72B0", label="модель")
    a1.plot(rate, rate, "--", color="#999999", label="λ·τ")
    a1.axhline(conveyor.DEVICES, color="#C44E52", lw=0.8, ls=":")
    a1.set(xlabel="інтенсивність надходження, дет./хв", ylabel="зайнято пристроїв")
    a1.legend()
    a2.plot(rate, [s["time_in_system"]["mean"] for s in sweep], "o-", color="#4C72B0")
    a2.set(xlabel="інтенсивність надходження, дет./хв", ylabel="час перебування, хв")
    for ax in (a1, a2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "part2_sweep.png", dpi=300)


if __name__ == "__main__":
    main()
