VARIANTS = {
    "Base": ConveyorParams(),
    "One": ConveyorParams(buffers=(0, 1, 1, 1, 7)),
    "Two": ConveyorParams.uniform(6),
    "Three": ConveyorParams(buffers=(0, 1, 1, 1, 2)),
    "Four": ConveyorParams(buffers=(0, 1, 1, 1, 1, 1)),
}


LOADS = {"A": 4.0, "B": 4.5}


def conditions() -> pd.DataFrame:
    traj = pd.concat(
        trajectories({f"{v} {load}": _params(v, load) for v in VARIANTS}, PILOT_UNTIL[load])
        for load in LOADS
    )
    rows = []
    for name in traj.config.unique():
        t = traj[traj.config == name]
        variant, load = name.split()
        rows.append({"variant": variant, "load": load, "T": duration(t, "W"),
                     "warm": transient(windowed(t, "W"))})
    return pd.DataFrame(rows)


def settings(cond: pd.DataFrame, load: str) -> tuple[float, float]:
    c = cond[cond.load == load]
    warmup = max(WARMUP, 2 * c.warm.max())
    observe = max(DURATION, math.ceil((c["T"].max() - warmup) / 1000) * 1000)
    return warmup, observe


def _series(name: str, load: str, warmup: float, observe: float) -> pd.DataFrame:
    params = _params(name, load)
    results = run_all(replications(params, runs=RUNS, warmup=warmup, duration=observe, seed=SEED,
                                   keep_sojourn=True))
    rows = []
    for k, r in enumerate(results):
        row = r.row()
        n = params.n
        rows.append({"variant": name, "load": load, "seed": SEED + k, "n": n,
                     "places": sum(params.buffers), "Q": row["throughput"],
                     "W": row["sojourn_mean"], "W95": float(np.quantile(r.sojourn, QUANTILE)),
                     "R": row["returns_mean"],
                     "U": max(row[f"utilization_{i}"] for i in range(1, n + 1)),
                     "U1": row["utilization_1"],
                     "Ulast": row[f"utilization_{n}"],
                     "Uarg": max(range(1, n + 1), key=lambda i: row[f"utilization_{i}"]),
                     "B": sum(row[f"queue_mean_{i}"] for i in range(1, n + 1))})
    return pd.DataFrame(rows)
