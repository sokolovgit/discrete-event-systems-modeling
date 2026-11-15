def series(params: ConveyorParams, runs: int = RUNS, seed: int = SEED) -> pd.DataFrame:
    duration = OVER_DURATION if overloaded(params) else DURATION
    results = run_all(replications(params, runs=runs, warmup=WARMUP, duration=duration, seed=seed))
    frame = pd.DataFrame([r.row() for r in results])
    frame.insert(0, "seed", range(seed, seed + runs))
    return frame


def anova(groups: Sequence[np.ndarray]) -> dict:
    y = np.array(groups)
    q, p = y.shape
    means = y.mean(axis=1)
    d_f = p * ((means - means.mean()) ** 2).sum() / (q - 1)
    d_r = ((y - means[:, None]) ** 2).sum() / (q * (p - 1))
    critical = float(stats.f.ppf(1 - ALPHA, q - 1, q * (p - 1)))
    return {"q": q, "p": p, "d_f": d_f, "d_r": d_r, "f": d_f / d_r, "critical": critical,
            "significant": d_f / d_r > critical}


def difference(a: pd.Series, b: pd.Series) -> tuple[float, float]:
    d = a.to_numpy() - b.to_numpy()
    return float(d.mean()), float(d.std(ddof=1) / 2)
