"""Завдання 1: модель з N СМО і перевірка її точності."""

from experiment import fmt, metric, replicate, save_json, summary
from networks import ARRIVAL, SERVICE, chain

N = 5
TIME = 10_000.0


def main() -> None:
    # Ланцюжок M/M/1 з пуассонівським входом: кожна СМО – окрема M/M/1 (теорема Берка).
    rho = SERVICE / ARRIVAL
    theory = {"mean_load": rho, "mean_queue": rho**2 / (1 - rho)}
    runs = replicate(lambda: chain(N), TIME, n=30)

    rows = []
    print(f"Ланцюжок з N = {N} СМО, 30 прогонів по {TIME:.0f} од. часу:")
    for i in range(1, N + 1):
        load = metric(runs, f"СМО{i}", "mean_load")
        queue = metric(runs, f"СМО{i}", "mean_queue")
        rows.append({"name": f"СМО{i}", "load": load, "queue": queue})
        print(
            f"  СМО{i}: завантаження {fmt(load)} (теорія {theory['mean_load']}),"
            f" черга {fmt(queue)} (теорія {theory['mean_queue']})"
        )

    events = summary([r["events"] for r in runs])
    expected = (N + 1) * TIME / ARRIVAL
    print(f"  подій за прогон: {fmt(events, 0)}, очікувано (N + 1) · T / t_надх = {expected:.0f}")
    save_json(
        "task1.json",
        {
            "n": N,
            "time": TIME,
            "theory": theory,
            "rows": rows,
            "events": events,
            "events_expected": expected,
        },
    )


if __name__ == "__main__":
    main()
