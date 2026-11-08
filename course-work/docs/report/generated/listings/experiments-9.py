def decomposition(dev: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (n, b), g in dev.groupby(["n", "b"]):
        params = ConveyorParams.uniform(int(n), int(b))
        if overloaded(params):
            continue
        wait = sum(g[f"queue_mean_{i}"] for i in range(1, params.n + 1)) / params.lam
        back = g.returns_mean * params.t_ret
        rows.append({"n": n, "b": b, "W": g.sojourn_mean.mean(), "wait": wait.mean(),
                     "back": back.mean(),
                     "move": (g.sojourn_mean - params.t_ob - back - wait).mean()})
    return pd.DataFrame(rows)
