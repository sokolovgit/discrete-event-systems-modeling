"""Пункт 4: головний і допоміжний сервер – прогін і порівняння з аналітичною моделлю M/M/1."""

import json

import numpy as np
import servers
from common import OUT, simulate, stat

TIME = 10_000.0
REPS = 50
GRID_REPS = 20
BASE = {
    "arrival": servers.ARRIVAL,
    "main": servers.MAIN,
    "aux": servers.AUX,
    "p_aux": servers.P_AUX,
}
VARIANTS = [
    ("базова модель", {}),
    ("запити раз на 1,25 хв", {"arrival": 1.25}),
    ("запити раз на 0,8 хв", {"arrival": 0.8}),
    ("обробка головним 0,8 хв", {"main": 0.8}),
    ("обробка допоміжним 1,5 хв", {"aux": 1.5}),
    ("до допоміжного 0,1", {"p_aux": 0.1}),
    ("до допоміжного 0,4", {"p_aux": 0.4}),
]


def metrics(r, p: dict) -> dict[str, np.ndarray]:
    m = {}
    for key, n in servers.NAMES.items():
        done = r.mark[n["done"]]
        # запити, що пішли на сервер: оброблені, у черзі й в обробці на кінець прогону
        routed = done + r.mark[n["queue"]] + r.active[n["serve"]]
        load = 1 - r.mean[n["free"]]
        queue = r.mean[n["queue"]]
        m |= {
            f"{key}_routed": routed,
            f"{key}_load": load,
            f"{key}_queue": queue,
            f"{key}_in": queue + load,
            f"{key}_rate": done / TIME,
            f"{key}_wait": queue * TIME / routed,
            f"{key}_time": (queue + load) * TIME / routed,
        }
    total = m["main_routed"] + m["aux_routed"]
    m["aux_share"] = m["aux_routed"] / total
    m["arrival_rate"] = total / TIME
    m["time"] = (m["main_in"] + m["aux_in"]) * TIME / total
    return m


def analytic(p: dict) -> dict[str, float | None]:
    lam = 1 / p["arrival"]
    a = {}
    for key, share, tau in (("main", 1 - p["p_aux"], p["main"]), ("aux", p["p_aux"], p["aux"])):
        rho = lam * share * tau
        stable = rho < 1
        a |= {
            f"{key}_load": min(rho, 1.0),
            f"{key}_queue": rho**2 / (1 - rho) if stable else None,
            f"{key}_in": rho / (1 - rho) if stable else None,
            f"{key}_wait": rho * tau / (1 - rho) if stable else None,
            f"{key}_time": tau / (1 - rho) if stable else None,
        }
    if a["main_time"] is not None and a["aux_time"] is not None:
        a["time"] = (1 - p["p_aux"]) * a["main_time"] + p["p_aux"] * a["aux_time"]
    else:
        a["time"] = None
    return a


def run(variants: list[tuple[str, dict]], reps: int) -> list[dict]:
    params = [BASE | kw for _, kw in variants]
    paths = []
    for k, p in enumerate(params):
        path = OUT / "servers" / f"v{k}.pnml"
        servers.build(**p).write(path)
        paths.append(path)
    runs = simulate(paths, TIME, reps)
    return [
        {
            "name": name,
            "params": p,
            "analytic": analytic(p),
            **{k: stat(v) for k, v in metrics(runs[path], p).items()},
        }
        for (name, _), p, path in zip(variants, params, paths, strict=True)
    ]


def main() -> None:
    servers.build(**BASE).write(OUT / "part4_servers.pnml")
    base = run([("базова модель", {})], REPS)[0]
    grid = run(VARIANTS, GRID_REPS)

    print(f"базова модель, {REPS} прогонів по {TIME:.0f} хв: модель / M/M/1")
    for k in (
        "main_load", "main_queue", "main_in", "main_wait", "main_time",
        "aux_load", "aux_queue", "aux_in", "aux_wait", "aux_time", "time",
    ):  # fmt: skip
        a = base["analytic"][k]
        print(f"  {k:12s} {base[k]['mean']:8.3f} ± {base[k]['ci']:.3f}   {a:8.3f}")
    print(f"  частка до допоміжного {base['aux_share']['mean']:.4f}")
    print(f"  надходження за хв     {base['arrival_rate']['mean']:.4f}")
    print("\nверифікація: модель (M/M/1)")
    for g in grid:
        a = g["analytic"]
        cells = [
            f"{g[k]['mean']:6.3f} ({'—' if a[k] is None else f'{a[k]:.3f}'})"
            for k in ("main_load", "aux_load", "main_time", "aux_time", "time")
        ]
        print(f"{g['name']:28s} " + "  ".join(cells) + f"  частка {g['aux_share']['mean']:.3f}")

    (OUT / "part4.json").write_text(
        json.dumps(
            {"time": TIME, "reps": REPS, "grid_reps": GRID_REPS, "base": base, "grid": grid},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
