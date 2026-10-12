"""Задача 1: час перебування деталі, завантаження і кількість зайнятих пристроїв конвеєра."""

import json
from pathlib import Path

import conveyor
import matplotlib.pyplot as plt
import numpy as np
from petriobj import ci95, simulate

OUT = Path(__file__).resolve().parent.parent / "out"
TIME = 20_000.0
REPS = 50
RATE = 1 / conveyor.ARRIVAL


def main() -> None:
    path = OUT / "task1_conveyor.pnml"
    conveyor.build().write(path)
    r = simulate([path], TIME, REPS)[path]
    devices = range(1, conveyor.DEVICES + 1)

    load = {i: 1 - r.mean[f"пристрій {i} вільний"] for i in devices}
    busy = np.sum(list(load.values()), axis=0)
    processed = np.sum([r.mark[f"оброблено {i}"] for i in devices], axis=0)
    share = {i: r.mark[f"оброблено {i}"] / processed for i in devices}
    # деталі в системі – це маркери всередині переходів обробки, переїздів і повернення
    moving = [n for n in r.busy if n.startswith(("обробка", "переїзд"))]
    in_system = np.sum([r.busy[n] for n in moving], axis=0)
    returns = r.busy["переїзд до 1-го"] / conveyor.RETURN
    result = {
        "time_in_system": stat(in_system / RATE),
        "in_system": stat(in_system),
        "busy_devices": stat(busy),
        "load": {i: stat(load[i]) for i in devices},
        "share": {i: stat(share[i]) for i in devices},
        "returns_per_part": stat(returns / RATE),
        "processed": stat(processed / TIME),
    }

    print(f"час перебування   {fmt(result['time_in_system'])} хв")
    print(f"деталей у системі {fmt(result['in_system'])}")
    print(f"зайнятих пристроїв {fmt(result['busy_devices'])} з {conveyor.DEVICES}")
    print(f"повернень на деталь {fmt(result['returns_per_part'])}")
    print(f"оброблено за хв   {fmt(result['processed'])}")
    for i in devices:
        print(
            f"  пристрій {i}: завантаження {fmt(result['load'][i])},"
            f" частка деталей {fmt(result['share'][i])}"
        )

    (OUT / "task1.json").write_text(
        json.dumps({"time": TIME, "reps": REPS, **result}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    plot(result)


def stat(x: np.ndarray) -> dict[str, float]:
    return {"mean": round(float(x.mean()), 4), "ci": round(ci95(x), 4)}


def fmt(s: dict[str, float]) -> str:
    return f"{s['mean']:.3f} ± {s['ci']:.3f}"


def plot(result: dict) -> None:
    devices = list(result["load"])
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(devices, [result["load"][i]["mean"] for i in devices], color="#4C72B0")
    for i in devices:
        ax.text(
            i, result["load"][i]["mean"] + 0.02, f"{result['load'][i]['mean']:.3f}", ha="center"
        )
    ax.set(
        xlabel="пристрій",
        ylabel="завантаження",
        ylim=(0, 1.05),
        title="Завантаження пристроїв конвеєра",
    )
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "task1_load.png", dpi=300)


if __name__ == "__main__":
    main()
