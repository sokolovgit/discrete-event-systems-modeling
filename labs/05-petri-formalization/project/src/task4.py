"""Задача 4: середній запас холодильників і середній час між втраченими продажами."""

import json
from pathlib import Path

import fridges
from petriobj import ci95, simulate

OUT = Path(__file__).resolve().parent.parent / "out"
WEEKS = 1000.0
REPS = 20


def main() -> None:
    path = OUT / "task4_fridges.pnml"
    fridges.build().write(path)
    r = simulate([path], WEEKS, REPS)[path]

    lost = r.mark["втрачені продажі"]
    sold = r.mark["продано"] + r.mark["відкладені продажі"]
    reviews = r.mark["замовлення"] + r.mark["перегляди без замовлення"]
    m = {
        "stock": r.mean["запас"],
        "between_lost": WEEKS / lost,
        "lost_per_week": lost / WEEKS,
        "lost_share": lost / (lost + sold + r.mark["відкладений попит"]),
        "backlog_share": r.mark["відкладені продажі"] / (lost + sold),
        "backlog": r.mean["відкладений попит"],
        "in_transit": r.busy["доставка"],
        "orders": r.mark["замовлення"] / reviews,
        "sold_per_week": sold / WEEKS,
    }
    result = {k: {"mean": round(float(v.mean()), 4), "ci": round(ci95(v), 4)} for k, v in m.items()}

    labels = {
        "stock": "середній запас, шт.",
        "between_lost": "середній час між втраченими продажами, тиж.",
        "lost_per_week": "втрачених продажів за тиждень",
        "lost_share": "частка втраченого попиту",
        "backlog_share": "частка відкладених продажів",
        "backlog": "середній відкладений попит, шт.",
        "in_transit": "середньо в дорозі, шт.",
        "orders": "частка переглядів із замовленням",
        "sold_per_week": "продано за тиждень",
    }
    for k, label in labels.items():
        print(f"{label:46s} {result[k]['mean']:9.4f} ± {result[k]['ci']:.4f}")

    (OUT / "task4.json").write_text(
        json.dumps({"weeks": WEEKS, "reps": REPS, **result}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
