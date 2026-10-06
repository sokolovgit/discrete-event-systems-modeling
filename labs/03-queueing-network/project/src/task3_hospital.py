"""Завдання 3: приймальне відділення лікарні та лабораторія, час у хвилинах."""

import funrand
import matplotlib.pyplot as plt
import numpy as np
from elements import Create, Dispose, Job, Process
from experiment import fmt, metric, replicate, save_fig, save_json, summary
from model import Model

TIME = 50_000.0
TYPES = [1, 2, 3]
FREQ = [0.5, 0.1, 0.4]
REGISTRATION = {1: 15.0, 2: 40.0, 3: 30.0}


def new_patient(t: float) -> Job:
    kind = funrand.choice(TYPES, FREQ)
    return Job(t, type=kind, origin=kind)


def build() -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(15.0), new_job=new_patient)
    # Закон часу реєстрації не заданий, лише середнє – беремо експоненційний.
    reception = Process(
        "Приймальне",
        lambda job: funrand.exp(REGISTRATION[job.type]),
        channels=2,
        priority=lambda job: 0 if job.type == 1 else 1,
    )
    escort = Process("Супровід у палату", lambda job: funrand.unif(3.0, 8.0), channels=3)
    ward = Dispose("Палата")
    to_lab = Process("Перехід у лабораторію", lambda job: funrand.unif(2.0, 5.0), channels=None)
    registry = Process("Реєстратура лабораторії", lambda job: funrand.erlang(4.5, 3))
    lab = Process("Лаборанти", lambda job: funrand.erlang(4.0, 2), channels=2)
    from_lab = Process("Перехід у приймальне", lambda job: funrand.unif(2.0, 5.0), channels=None)
    lab_exit = Dispose("Вихід з лабораторії")

    def after_lab(job: Job) -> Process | Dispose:
        if job.origin == 3:
            return lab_exit
        job.type = 1
        return from_lab

    arrivals.set_next(reception)
    reception.router = lambda job: escort if job.type == 1 else to_lab
    escort.set_next(ward)
    to_lab.set_next(registry)
    registry.set_next(lab)
    lab.router = after_lab
    from_lab.set_next(reception)
    return Model([arrivals, reception, escort, ward, to_lab, registry, lab, from_lab, lab_exit])


def main() -> None:
    runs = replicate(build, TIME, n=30)
    by_type = {
        1: [r["elements"]["Палата"]["mean_time_by_type"][1] for r in runs],
        2: [r["elements"]["Палата"]["mean_time_by_type"][2] for r in runs],
        3: [r["elements"]["Вихід з лабораторії"]["mean_time_by_type"][3] for r in runs],
    }

    results = {
        "time_type_1": summary(by_type[1]),
        "time_type_2": summary(by_type[2]),
        "time_type_3": summary(by_type[3]),
        "lab_interarrival": metric(runs, "Реєстратура лабораторії", "mean_interarrival"),
    }
    loads = {
        name: metric(runs, name, "mean_load")
        for name in ("Приймальне", "Супровід у палату", "Реєстратура лабораторії", "Лаборанти")
    }
    queues = {
        name: metric(runs, name, "mean_queue")
        for name in ("Приймальне", "Супровід у палату", "Реєстратура лабораторії", "Лаборанти")
    }
    print(f"Лікарня, 30 прогонів по {TIME:.0f} хв:")
    for k in (1, 2, 3):
        print(f"  час у системі, тип {k}:               {fmt(results[f'time_type_{k}'], 2)} хв")
    print(f"  інтервал між прибуттями в лабораторію: {fmt(results['lab_interarrival'], 2)} хв")
    for name in loads:
        print(f"  {name:26} зайнято каналів {fmt(loads[name])}, черга {fmt(queues[name])}")
    save_json("task3.json", {"time": TIME, "results": results, "loads": loads, "queues": queues})

    fig, ax = plt.subplots(figsize=(7, 3.4))
    x = np.arange(3)
    ax.bar(
        x,
        [results[f"time_type_{k}"]["mean"] for k in (1, 2, 3)],
        yerr=[results[f"time_type_{k}"]["half"] for k in (1, 2, 3)],
        capsize=4,
        color=["#4c78a8", "#f58518", "#54a24b"],
    )
    ax.set_xticks(
        x, ["тип 1\n(у палату)", "тип 2\n(лабораторія → палата)", "тип 3\n(лише обстеження)"]
    )
    ax.set_ylabel("середній час у системі, хв")
    save_fig(fig, "03_hospital_time.png")


if __name__ == "__main__":
    main()
