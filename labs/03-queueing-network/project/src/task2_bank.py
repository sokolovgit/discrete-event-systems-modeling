"""Завдання 2: банк для автомобілістів – дві каси з окремими смугами."""

import funrand
import matplotlib.pyplot as plt
from elements import Create, Dispose, Job, Process
from experiment import fmt, metric, replicate, save_fig, save_json, summary
from model import Model

LANE_LIMIT = 3  # машин у черзі на смузі, без тієї, що обслуговується
TIME = 1000.0


def cars(lane: Process) -> int:
    return len(lane.queue) + lane.state


def switch_lanes(model: Model, lanes: list[Process]) -> None:
    a, b = lanes
    while abs(len(a.queue) - len(b.queue)) >= 2:
        longer, shorter = (a, b) if len(a.queue) > len(b.queue) else (b, a)
        shorter.queue.append(longer.queue.pop())
        model.counters["lane_changes"] += 1


def build(trace: list | None = None, initial: bool = True) -> Model:
    lanes = [
        Process(f"Каса {i}", lambda job: funrand.exp(0.3), max_queue=LANE_LIMIT) for i in (1, 2)
    ]
    out = Dispose("Виїзд")
    arrivals = Create("Прибуття", lambda job: funrand.exp(0.5), first=0.1)
    # При рівній кількості машин min віддає першу смугу.
    arrivals.router = lambda job: min(lanes, key=cars)
    for lane in lanes:
        lane.set_next(out)
        if not initial:
            continue
        lane.preload(
            busy=[(Job(0.0), max(0.0, funrand.norm(1.0, 0.3)))], queue=[Job(0.0), Job(0.0)]
        )

    def on_event(model: Model) -> None:
        switch_lanes(model, lanes)
        if trace is not None:
            trace.append((model.tcurr, cars(lanes[0]), cars(lanes[1])))

    return Model([arrivals, *lanes, out], on_event=on_event)


def main() -> None:
    runs = replicate(build, TIME, n=30)
    results = {
        "load_1": metric(runs, "Каса 1", "mean_load"),
        "load_2": metric(runs, "Каса 2", "mean_load"),
        "mean_in_bank": summary([r["mean_in_system"] for r in runs]),
        "exit_interval": metric(runs, "Виїзд", "mean_exit_interval"),
        "time_in_bank": metric(runs, "Виїзд", "mean_time"),
        "queue_1": metric(runs, "Каса 1", "mean_queue"),
        "queue_2": metric(runs, "Каса 2", "mean_queue"),
        "refused_pct": summary([100 * r["failed"] / r["created"] for r in runs]),
        "lane_changes": summary([r["counters"].get("lane_changes", 0) for r in runs]),
    }
    labels = {
        "load_1": "1) завантаження касира 1",
        "load_2": "1) завантаження касира 2",
        "mean_in_bank": "2) середнє число клієнтів у банку",
        "exit_interval": "3) середній інтервал між від'їздами",
        "time_in_bank": "4) середній час перебування в банку",
        "queue_1": "5) середня черга на смузі 1",
        "queue_2": "5) середня черга на смузі 2",
        "refused_pct": "6) відмовлено в обслуговуванні, %",
        "lane_changes": f"7) змін смуги за {TIME:.0f} од. часу",
    }
    print(f"Банк, 30 прогонів по {TIME:.0f} од. часу:")
    for key, value in results.items():
        print(f"  {labels[key]:42} {fmt(value)}")

    horizons = [5, 10, 20, 50, 100, 300, 1000]
    transient = {
        label: [
            summary(
                [
                    r["mean_in_system"]
                    for r in replicate(lambda init=init: build(initial=init), h, n=30)
                ]
            )
            for h in horizons
        ]
        for label, init in (("заданий початковий стан", True), ("порожній банк", False))
    }
    save_json(
        "task2.json",
        {
            "time": TIME,
            "results": results,
            "labels": labels,
            "horizons": horizons,
            "transient": transient,
        },
    )
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for label, values in transient.items():
        ax.errorbar(
            horizons,
            [v["mean"] for v in values],
            yerr=[v["half"] for v in values],
            marker="o",
            capsize=3,
            label=label,
        )
    ax.set_xscale("log")
    ax.set_xlabel("тривалість прогону, од. часу")
    ax.set_ylabel("середнє число клієнтів у банку")
    ax.legend()
    save_fig(fig, "04_bank_initial_state.png")

    trace: list = []
    funrand.seed(1)
    build(trace).simulate(15.0)
    t, n1, n2 = zip(*trace, strict=True)
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.step(t, n1, where="post", label="смуга 1")
    ax.step(t, n2, where="post", label="смуга 2", alpha=0.8)
    ax.set_xlabel("модельний час")
    ax.set_ylabel("машин на смузі")
    ax.set_yticks(range(LANE_LIMIT + 2))
    ax.legend()
    save_fig(fig, "02_bank_lanes.png")


if __name__ == "__main__":
    main()
