def placements(total: int = TOTAL_BUFFER, n: int = 5) -> list[tuple[int, ...]]:
    result = []
    for cuts in combinations(range(total + n - 1), n - 1):
        bounds = (-1, *cuts, total + n - 1)
        result.append(tuple(bounds[i + 1] - bounds[i] - 1 for i in range(n)))
    return result


def screen() -> pd.DataFrame:
    tasks = [
        Run(ConveyorParams(buffers=b), SEED + k, WARMUP, DURATION)
        for b in placements()
        for k in range(SCREEN_RUNS)
    ]
    results = run_all(tasks)
    return pd.DataFrame(
        {"buffers": ",".join(map(str, run.params.buffers)), "seed": run.seed,
         "W": r.sojourn_mean, "R": r.returns_mean, "Q": r.throughput}
        for run, r in zip(tasks, results, strict=True)
    )


def shortlist(screened: pd.DataFrame) -> pd.DataFrame:
    table = screened.pivot(index="seed", columns="buffers", values="W")
    best = table.mean().idxmin()
    d = table.sub(table[best], axis=0)
    summary = pd.DataFrame(
        {"W": table.mean(), "d": d.mean(), "se": d.std(ddof=1) / np.sqrt(len(table))}
    )
    limit = stats.t.ppf(1 - SCREEN_ALPHA, len(table) - 1)
    summary["kept"] = summary.d <= limit * summary.se
    return summary.sort_values("W")


def capacity(placements: Sequence[str]) -> pd.DataFrame:
    rows = []
    for buffers in placements:
        params = ConveyorParams(buffers=tuple(int(b) for b in buffers.split(",")), lam=CAPACITY_LAM)
        q = series(params, seed=FINAL_SEED).throughput
        rows.append({"buffers": buffers, "Q": q.mean(), "eps": q.std(ddof=1) / 2})
    return pd.DataFrame(rows)
