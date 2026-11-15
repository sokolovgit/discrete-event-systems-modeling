def chi2_test(sample: np.ndarray, law: str) -> dict:
    dist, fixed = LAWS[law]
    params = dist.fit(sample, **fixed)
    counts, edges = np.histogram(sample, bins=BINS, range=(sample.min(), sample.max()))
    cdf = dist.cdf(edges, *params)
    cdf[0], cdf[-1] = 0.0, 1.0
    observed, expected = _merge(counts, np.diff(cdf) * len(sample))
    free = len(params) - len(fixed)
    df = len(observed) - 1 - free
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    critical = float(stats.chi2.ppf(1 - ALPHA, df))
    return {"law": law, "params": params, "bins": len(observed), "df": df, "chi2": chi2,
            "critical": critical, "accepted": chi2 <= critical}


def _merge(observed: np.ndarray, expected: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    obs, exp = list(map(float, observed)), list(expected)
    while len(obs) > 1:
        sparse = [i for i in range(len(obs)) if obs[i] < MIN_COUNT or exp[i] < MIN_COUNT]
        if not sparse:
            break
        i = sparse[0]
        j = i + 1 if i + 1 < len(obs) else i - 1
        obs[min(i, j)] += obs.pop(max(i, j))
        exp[min(i, j)] += exp.pop(max(i, j))
    return np.array(obs), np.array(exp)
