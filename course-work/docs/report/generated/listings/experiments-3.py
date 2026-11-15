def windowed(traj: pd.DataFrame, response: str) -> pd.Series:
    frames = []
    for _, g in traj.sort_values("t").groupby("seed"):
        g = g[g.t % WINDOW == 0]
        k = np.concatenate([[0.0], (g.Q * g.t).to_numpy()])
        total = np.concatenate([[0.0], (g.W * g.Q * g.t).to_numpy()])
        values = np.diff(total) / np.diff(k) if response == "W" else np.diff(k) / WINDOW
        frames.append(pd.Series(values, index=g.t.to_numpy() - WINDOW))
    return pd.concat(frames, axis=1).mean(axis=1)


def transient(means: pd.Series) -> float:
    steady = means[means.index >= means.index.to_numpy().max() / 2].mean()
    early = means[means.index < OVER_UNTIL]
    inside = ((early - steady).abs() < EPS_REL * steady)[::-1].cummin()[::-1]
    return float(inside.idxmax()) if inside.any() else float("nan")


def late_start() -> pd.DataFrame:
    runs = replications(BASE, runs=RUNS, warmup=LONG_WARMUP, duration=DURATION, seed=SEED)
    return pd.DataFrame([r.row() for r in run_all(runs)])
