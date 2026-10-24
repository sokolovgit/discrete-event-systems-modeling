"""Пункт 3: модель запасу холодильників з практикуму 5 – базовий прогін і верифікація."""

import json

import numpy as np
from common import OUT, fridges, simulate, stat

WEEKS = 1000.0
REPS = 20
BASE = {"demand": 0.2, "review": 4.0, "lead": 3.0, "level": 72, "reorder": 18}
VARIANTS = [
    ("базова модель", {}),
    ("попит раз на 0,15 тиж.", {"demand": 0.15}),
    ("попит раз на 0,25 тиж.", {"demand": 0.25}),
    ("перегляд кожні 2 тиж.", {"review": 2.0}),
    ("перегляд кожні 6 тиж.", {"review": 6.0}),
    ("доставка 1 тиж.", {"lead": 1.0}),
    ("доставка 5 тиж.", {"lead": 5.0}),
    ("точка замовлення 30", {"reorder": 30}),
    ("контрольний рівень 90", {"level": 90}),
]


def metrics(r) -> dict[str, np.ndarray]:
    lost = r.mark["втрачені продажі"]
    backlog_sold = r.mark["відкладені продажі"]
    waiting = backlog_sold + r.mark["відкладений попит"]
    sold = r.mark["продано"] + backlog_sold
    reviews = r.mark["замовлення"] + r.mark["перегляди без замовлення"]
    return {
        "stock": r.mean["запас"],
        "between_lost": WEEKS / lost,
        "lost_per_week": lost / WEEKS,
        "lost_share": lost / (lost + sold + r.mark["відкладений попит"]),
        # серед покупців, що не застали товару, чекати партії мають 20 %
        "wait_share": waiting / (waiting + lost),
        "demand_per_week": (lost + sold + r.mark["відкладений попит"]) / WEEKS,
        "sold_per_week": sold / WEEKS,
        "backlog": r.mean["відкладений попит"],
        "in_transit": r.busy["доставка"],
        "orders": r.mark["замовлення"] / reviews,
        "orders_count": r.mark["замовлення"],
    }


def main() -> None:
    params = [BASE | kw for _, kw in VARIANTS]
    paths = []
    for k, p in enumerate(params):
        path = OUT / "fridges" / f"v{k}.pnml"
        fridges.build(**p).write(path)
        paths.append(path)
    fridges.build(**BASE).write(OUT / "part3_fridges.pnml")
    runs = simulate(paths, WEEKS, REPS)
    grid = [
        {"name": name, "params": p, **{k: stat(v) for k, v in metrics(runs[path]).items()}}
        for (name, _), p, path in zip(VARIANTS, params, paths, strict=True)
    ]

    head = (
        "варіант",
        "запас",
        "між втр.",
        "втрач.%",
        "чекають%",
        "попит/тиж",
        "в дорозі",
        "замовл.%",
    )
    print("{:24s} {:>7s} {:>9s} {:>8s} {:>9s} {:>10s} {:>9s} {:>9s}".format(*head))
    for g in grid:
        print(
            f"{g['name']:24s} {g['stock']['mean']:7.2f} {g['between_lost']['mean']:9.2f}"
            f" {100 * g['lost_share']['mean']:8.1f} {100 * g['wait_share']['mean']:9.1f}"
            f" {g['demand_per_week']['mean']:10.2f} {g['in_transit']['mean']:9.2f}"
            f" {100 * g['orders']['mean']:9.1f}"
        )
    (OUT / "part3.json").write_text(
        json.dumps({"weeks": WEEKS, "reps": REPS, "grid": grid}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
