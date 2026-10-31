"""Задача 3: багатопотокові сервери зі спільною БД – прогін, верифікація, залежність від потоків."""

import json
import math

import matplotlib.pyplot as plt
import numpy as np
import servers
from common import OUT, simulate, stat

TIME = 100_000.0
REPS = 50
GRID_REPS = 20
BASE = {
    "arrival": servers.ARRIVAL,
    "p_aux": servers.P_AUX,
    "queue": servers.QUEUE,
    "db": servers.DB,
    "connections": servers.CONNECTIONS,
}
# кожен варіант змінює один параметр базової моделі
VARIANTS = [
    ("базова модель", {}),
    ("запити раз на 12,5 мс", {"arrival": 12.5}),
    ("запити раз на 8 мс", {"arrival": 8.0}),
    ("до допоміжного 0,4", {"p_aux": 0.4}),
    ("головний: 4 потоки", {"main": {"threads": 4}}),
    ("головний: 16 потоків", {"main": {"threads": 16}}),
    ("головний: 6 ядер", {"main": {"cores": 6}}),
    ("запис у БД 30 мс", {"db": 30.0}),
    ("2 з'єднання з БД", {"connections": 2}),
    ("перевантаження: раз на 4 мс", {"arrival": 4.0}),
]
# вироджені випадки з точним розв'язком: потоків стільки ж, скільки ядер, запис у БД миттєвий
EXACT = [
    ("M/M/1: по 1 потоку і ядру", {"db": 0.0, "main": {"threads": 1, "cores": 1, "compute": 10.0}}
     | {"aux": {"threads": 1, "cores": 1, "compute": 20.0}}),
    ("M/M/c: потоки = ядра", {"db": 0.0, "main": {"threads": 4}, "aux": {"threads": 2}}),
]  # fmt: skip
GRID_KEYS = (
    "time", "main_time", "aux_time", "main_cores", "aux_cores", "main_threads", "aux_threads",
    "db_load", "main_reject", "aux_reject", "aux_share", "main_queue", "aux_queue",
)  # fmt: skip
EXACT_KEYS = ("main_cores", "aux_cores", "main_wait", "aux_wait", "main_time", "aux_time", "time")
THREADS = [2, 3, 4, 5, 6, 8, 10, 12, 16]
ARRIVALS = [16.0, 14.0, 12.0, 11.0, 10.0, 9.0, 8.5, 8.0, 7.5]


def params(kw: dict) -> dict:
    p = BASE | kw
    for key in ("main", "aux"):
        p[key] = servers.SERVERS[key] | kw.get(key, {})
    return p


def metrics(r, p: dict) -> dict[str, np.ndarray]:
    m = {}
    for key, n in servers.NAMES.items():
        s = p[key]
        threads = s["threads"] - r.mean[n["threads"]]
        queue = r.mean[n["queue"]]
        rejected = r.mark[n["rejected"]]
        # прийняті запити: з відповіддю, у черзі і в потоках на кінець прогону
        accepted = r.mark[n["done"]] + r.mark[n["queue"]] + s["threads"] - r.mark[n["threads"]]
        m |= {
            f"{key}_routed": accepted + rejected,
            f"{key}_reject": rejected / (accepted + rejected),
            f"{key}_queue": queue,
            f"{key}_threads": threads,
            f"{key}_cores": 1 - r.mean[n["cores"]] / s["cores"],
            f"{key}_rate": r.mark[n["done"]] / TIME,
            f"{key}_wait": queue * TIME / accepted,
            f"{key}_time": (queue + threads) * TIME / accepted,
            f"{key}_l": queue + threads,
            f"{key}_acc": accepted,
        }
    total = m["main_routed"] + m["aux_routed"]
    m["aux_share"] = m["aux_routed"] / total
    m["arrival_rate"] = total / TIME
    m["db_load"] = 1 - r.mean[servers.DB_POOL] / p["connections"]
    m["time"] = (m["main_l"] + m["aux_l"]) * TIME / (m["main_acc"] + m["aux_acc"])
    for k in ("main_l", "aux_l", "main_acc", "aux_acc"):
        del m[k]
    return m


def erlang_c(lam: float, tau: float, c: int) -> dict[str, float | None]:
    """M/M/c: завантаження, ймовірність чекати, час очікування і перебування."""
    a = lam * tau
    rho = a / c
    if rho >= 1:
        return {"cores": 1.0, "wait": None, "time": None}
    head = sum(a**k / math.factorial(k) for k in range(c))
    tail = a**c / math.factorial(c) / (1 - rho)
    wait = tail / (head + tail) * tau / (c * (1 - rho))
    return {"cores": rho, "wait": wait, "time": wait + tau}


def analytic(p: dict) -> dict[str, float | None]:
    lam = 1 / p["arrival"]
    a = {}
    for key, share in (("main", 1 - p["p_aux"]), ("aux", p["p_aux"])):
        s = p[key]
        a |= {f"{key}_{k}": v for k, v in erlang_c(lam * share, s["compute"], s["cores"]).items()}
    if a["main_time"] is not None and a["aux_time"] is not None:
        a["time"] = (1 - p["p_aux"]) * a["main_time"] + p["p_aux"] * a["aux_time"]
    else:
        a["time"] = None
    return a


def run(variants: list[tuple[str, dict]], reps: int, tag: str) -> list[dict]:
    ps = [params(kw) for _, kw in variants]
    paths = []
    for k, (_, kw) in enumerate(variants):
        path = OUT / "servers" / f"{tag}{k}.pnml"
        servers.build(**kw).write(path)
        paths.append(path)
    runs = simulate(paths, TIME, reps)
    return [
        {
            "name": name,
            "params": p,
            "analytic": analytic(p),
            **{k: stat(v) for k, v in metrics(runs[path], p).items()},
        }
        for (name, _), p, path in zip(variants, ps, paths, strict=True)
    ]


def main() -> None:
    servers.build().write(OUT / "part4_servers.pnml")
    servers.build(layout=servers.COMPACT).write(OUT / "part4_servers_compact.pnml")
    base = run([("базова модель", {})], REPS, "base")[0]
    grid = run(VARIANTS, GRID_REPS, "v")
    exact = run(EXACT, GRID_REPS, "exact")
    threads = run([(f"{n}", {"main": {"threads": n}}) for n in THREADS], GRID_REPS, "thr")
    arrivals = run([(f"{a}", {"arrival": a}) for a in ARRIVALS], GRID_REPS, "arr")

    print(f"базова модель, {REPS} прогонів по {TIME:.0f} мс")
    for k in (
        "main_time", "main_wait", "main_queue", "main_threads", "main_cores", "main_reject",
        "aux_time", "aux_wait", "aux_queue", "aux_threads", "aux_cores", "aux_reject",
        "time", "db_load", "aux_share", "arrival_rate",
    ):  # fmt: skip
        print(f"  {k:14s} {base[k]['mean']:9.4f} ± {base[k]['ci']:.4f}")
    print(
        "\nверифікація: W, Wгол, Wдоп, ρядер гол/доп, потоки гол/доп, БД, відмови гол/доп, частка"
    )
    for g in grid:
        print(f"{g['name']:30s} " + "  ".join(f"{g[k]['mean']:7.3f}" for k in GRID_KEYS))
    print("\nточні розв'язки: модель (аналітика)")
    for g in exact:
        a = g["analytic"]
        cells = [f"{k} {g[k]['mean']:.3f} ± {g[k]['ci']:.3f} ({a[k]:.3f})" for k in EXACT_KEYS]
        print(f"{g['name']:30s} " + "  ".join(cells))
    print("\nпотоки головного: W головного")
    for t in threads:
        w, q = t["main_time"], t["main_wait"]["mean"]
        cores = t["main_cores"]["mean"]
        print(
            f"  {t['name']:>3s}  {w['mean']:8.2f} ± {w['ci']:.2f}  черга {q:.2f}  ядра {cores:.3f}"
        )
    print("\nінтервал надходження: W")
    for t in arrivals:
        print(f"  {t['name']:>5s}  {t['time']['mean']:8.2f} ± {t['time']['ci']:.2f}")

    (OUT / "part4.json").write_text(
        json.dumps(
            {
                "time": TIME,
                "reps": REPS,
                "grid_reps": GRID_REPS,
                "base": base,
                "grid": grid,
                "exact": exact,
                "threads": threads,
                "arrivals": arrivals,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    plot(threads, arrivals)


def plot(threads: list[dict], arrivals: list[dict]) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8))
    n = [int(t["name"]) for t in threads]
    a1.errorbar(n, [t["main_time"]["mean"] for t in threads],
                yerr=[t["main_time"]["ci"] for t in threads], fmt="o-", color="#4C72B0",
                capsize=3)  # fmt: skip
    a1.axvline(servers.SERVERS["main"]["cores"], color="#C44E52", lw=0.8, ls=":")
    a1.set(xlabel="потоків на головному сервері", ylabel="час обробки запиту, мс", yscale="log")
    rate = [1000 / float(t["name"]) for t in arrivals]
    a2.errorbar(rate, [t["time"]["mean"] for t in arrivals],
                yerr=[t["time"]["ci"] for t in arrivals], fmt="o-", color="#4C72B0",
                capsize=3)  # fmt: skip
    a2.set(
        xlabel="інтенсивність надходження, запитів/с", ylabel="час обробки запиту, мс", yscale="log"
    )
    for ax in (a1, a2):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "part4_sweep.png", dpi=300)


if __name__ == "__main__":
    main()
