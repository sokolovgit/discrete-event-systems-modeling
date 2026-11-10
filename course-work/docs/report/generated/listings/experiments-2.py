def _trajectory(task: tuple[str, int]) -> pd.DataFrame:
    name, seed = task
    params = PILOT[name]
    until = OVER_UNTIL if overloaded(params) else PILOT_UNTIL
    model = build(params)
    log = Released()
    Simulator(model.net, seed=seed, observers=[log]).run(until)
    t, w = np.array(log.t), np.cumsum(log.w)
    grid = np.arange(PILOT_STEP, until + PILOT_STEP / 2, PILOT_STEP)
    k = np.searchsorted(t, grid, side="right")
    return pd.DataFrame({"config": name, "seed": seed, "t": grid, "W": w[k - 1] / k, "Q": k / grid})


def duration(traj: pd.DataFrame, response: str) -> float:
    table = traj.pivot(index="t", columns="seed", values=response)
    eps = EPS_REL * table.iloc[-1].mean()
    spread = table.max(axis=1) - table.min(axis=1)
    late = spread[::-1].cummax()[::-1] < eps
    return float(late.idxmax()) if late.any() else float("nan")
