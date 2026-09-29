"""Завдання 1–2: модель обслуговування одним пристроєм і середнє завантаження.

1. Покрокова траса з детермінованими часами — звірка з таблицею сл.13 Лекції 3.1.
2. Прогін з параметрами Лекції 4 (сл.13–14) — порівняння з протоколом NetBeans.
3. 30 незалежних прогонів — порівняння з аналітичною M/M/1/5.
4. Збіжність показників зі зростанням часу моделювання.
"""

import matplotlib.pyplot as plt
import theory
from elements import Create, Dispose, Process
from experiment import metric, replicate, run, save_fig, save_json
from model import Model

CREATE_MEAN, PROCESS_MEAN, MAX_QUEUE = 2.0, 1.0, 5

# Сл.13 Лекції 3.1: V1, W1, V2, V3 (у черзі), W2, W3, V4.
TRACE_EXPECTED = [
    ("V1", 0, 1),
    ("W1", 0, 0),
    ("V2", 0, 1),
    ("V3", 1, 1),
    ("W2", 0, 1),
    ("W3", 0, 0),
    ("V4", 0, 1),
]


def build_single(create_mean=CREATE_MEAN, process_mean=PROCESS_MEAN, max_queue=MAX_QUEUE):
    c = Create("CREATE", create_mean)
    p = Process("PROCESS", process_mean, max_queue=max_queue)
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    return [c, p, d]


def trace() -> list[dict]:
    # Надходження в моменти 0, 3, 4, 8; обслуговування 2, 3, 1, 5.
    c = Create("CREATE", delays=[3, 1, 4])
    p = Process("PROCESS", delays=[2, 3, 1, 5])
    d = Dispose("DISPOSE")
    c.set_next(p)
    p.set_next(d)
    model = Model([c, p, d], trace=True)
    model.simulate(8.5)
    rows, v, w = [], 0, 0
    for entry in model.log[: len(TRACE_EXPECTED)]:
        if entry["event"] == "CREATE":
            v += 1
            label = f"V{v}"
        else:
            w += 1
            label = f"W{w}"
        s = entry["state"]["PROCESS"]
        rows.append({"time": entry["time"], "event": label, "queue": s["queue"], "busy": s["busy"]})
    return rows


def plot_trace(rows):
    fig, ax = plt.subplots(figsize=(9, 3.4))
    times = [0.0] + [r["time"] for r in rows] + [8.5]
    queue = [0] + [r["queue"] for r in rows]
    busy = [0] + [r["busy"] for r in rows]
    ax.step(times, busy + busy[-1:], where="post", lw=2.2, label="в обслуговуванні")
    ax.step(times, queue + queue[-1:], where="post", lw=2.2, ls="--", label="у черзі")
    for r in rows:
        ax.annotate(r["event"], (r["time"], 1.12), ha="center", fontsize=10, color="0.25")
        ax.axvline(r["time"], color="0.85", lw=0.8, zorder=0)
    ax.set_ylim(-0.1, 1.9)
    ax.set_yticks([0, 1])
    ax.set_xlabel("модельний час")
    ax.set_title("Покрокова траса одноканальної моделі (сл.13 Лекції 3.1)")
    ax.legend(loc="upper right", ncol=2)
    save_fig(fig, "01_trace.png")


def reference_run() -> dict:
    r = run(build_single, 1000.0, seed=2026)
    e = r["elements"]["PROCESS"]
    return {
        "created": r["created"],
        "served": e["served"],
        "failure": e["failure"],
        "mean_queue": e["mean_queue"],
        "mean_load": e["mean_load"],
        "p_failure": e["p_failure"],
        "p_failure_manual": e["p_failure_manual"],
        "lecture": {"created": 508, "served": 501, "failure": 6, "mean_queue": 0.61165},
    }


def against_theory() -> dict:
    runs = replicate(build_single, 10_000.0, n=30)
    th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, 1, MAX_QUEUE)
    keys = ["mean_load", "mean_queue", "p_failure"]
    sim = {k: metric(runs, "PROCESS", k) for k in keys}
    sim["p_failure_manual"] = metric(runs, "PROCESS", "p_failure_manual")
    return {"theory": th, "sim": sim, "runs": len(runs), "time": 10_000.0}


def plot_theory(res):
    labels = {
        "mean_load": "середнє завантаження",
        "mean_queue": "середня довжина черги",
        "p_failure": "ймовірність відмови",
    }
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, (k, title) in zip(axes, labels.items(), strict=True):
        s, t = res["sim"][k], res["theory"][k]
        ax.bar(["імітація"], [s["mean"]], yerr=[s["half"]], capsize=6, color="#4c78a8")
        ax.bar(["теорія M/M/1/5"], [t], color="#f58518")
        ax.set_title(title)
        top = s["mean"] + s["half"]
        ax.set_ylim(0, 1.3 * max(top, t))
        label = f"{s['mean']:.4f}\n±{s['half']:.4f}"
        ax.text(0, top, label, ha="center", va="bottom", fontsize=9)
        ax.text(1, t, f"{t:.4f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle(
        "Одноканальна модель: 30 прогонів по T = 10 000, 95 % довірчі інтервали",
        fontsize=11,
        y=1.02,
    )
    save_fig(fig, "02_single_vs_theory.png")


def convergence() -> dict:
    th = theory.mmck(1 / CREATE_MEAN, PROCESS_MEAN, 1, MAX_QUEUE)
    horizons = [100, 300, 1000, 3000, 10_000, 30_000]
    out = {"horizons": horizons, "theory": th, "mean_load": [], "mean_queue": []}
    for T in horizons:
        runs = replicate(build_single, float(T), n=20, base_seed=100)
        out["mean_load"].append(metric(runs, "PROCESS", "mean_load"))
        out["mean_queue"].append(metric(runs, "PROCESS", "mean_queue"))
    return out


def plot_convergence(conv):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, key, title in zip(
        axes,
        ["mean_load", "mean_queue"],
        ["середнє завантаження", "середня довжина черги"],
        strict=True,
    ):
        m = [s["mean"] for s in conv[key]]
        h = [s["half"] for s in conv[key]]
        ax.errorbar(conv["horizons"], m, yerr=h, fmt="o-", capsize=4, label="імітація, 20 прогонів")
        ax.axhline(conv["theory"][key], color="#f58518", ls="--", label="теорія")
        ax.set_xscale("log")
        ax.set_xlabel("час моделювання T")
        ax.set_title(title)
        ax.legend()
    save_fig(fig, "03_convergence.png")


def main():
    rows = trace()
    trace_ok = [(r["event"], r["queue"], r["busy"]) for r in rows] == TRACE_EXPECTED
    plot_trace(rows)
    ref = reference_run()
    res = against_theory()
    plot_theory(res)
    conv = convergence()
    plot_convergence(conv)
    save_json(
        "task1_2.json",
        {"trace": rows, "trace_ok": trace_ok, "reference": ref, "theory": res, "convergence": conv},
    )

    print(f"траса з Лекції 3.1: {'збігається' if trace_ok else 'НЕ збігається'}")
    print(
        f"прогін T=1000: створено {ref['created']}, обслуговано {ref['served']}, "
        f"відмов {ref['failure']}, черга {ref['mean_queue']:.4f}, "
        f"завантаження {ref['mean_load']:.4f} (лекція: 508 / 501 / 6 / 0.6117)"
    )
    for k in ["mean_load", "mean_queue", "p_failure"]:
        s = res["sim"][k]
        print(f"{k:12s} імітація {s['mean']:.4f} ± {s['half']:.4f}   теорія {res['theory'][k]:.4f}")
    manual = res["sim"]["p_failure_manual"]["mean"]
    print(f"відмова за формулою методички (failure/served): {manual:.4f}")


if __name__ == "__main__":
    main()
