def _shift(result: ConveyorResult) -> np.ndarray:
    return np.rint(np.array(result.sojourn) - np.array(result.tau)).astype(int)


def mixture_cdf(w: np.ndarray, weights: pd.Series, t_ob: float = BASE.t_ob) -> np.ndarray:
    d = weights.index.to_numpy(dtype=float)
    lag = np.clip(np.asarray(w, dtype=float)[:, None] - d[None, :], 0.0, None)
    return (1.0 - np.exp(-lag / t_ob)) @ weights.to_numpy()


def mixture_test(sample: np.ndarray, weights: pd.Series) -> dict:
    edges = np.arange(0.0, np.ceil(sample.max()) + 1.0)
    counts, _ = np.histogram(sample, bins=edges)
    cdf = mixture_cdf(edges, weights)
    cdf[-1] = 1.0
    observed, expected = _merge(counts, np.diff(cdf) * len(sample))
    df = len(observed) - 1
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    critical = float(stats.chi2.ppf(1 - ALPHA, df))
    d = weights.index.to_numpy(dtype=float)
    mean = float(d @ weights.to_numpy()) + BASE.t_ob
    var = float(((d - mean + BASE.t_ob) ** 2) @ weights.to_numpy()) + BASE.t_ob**2
    return {"law": "суміш", "mean": mean, "std": var**0.5, "bins": len(observed), "df": df,
            "chi2": chi2, "critical": critical, "accepted": chi2 <= critical,
            "size": len(sample)}


def normal_test(values: np.ndarray, bins: int = 8) -> dict:
    mean, std = float(values.mean()), float(values.std(ddof=1))
    edges = stats.norm.ppf(np.linspace(0.0, 1.0, bins + 1), mean, std)
    counts = np.histogram(values, bins=np.r_[-np.inf, edges[1:-1], np.inf])[0]
    observed, expected = _merge(counts, np.full(bins, len(values) / bins))
    df = len(observed) - 1 - 2
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    critical = float(stats.chi2.ppf(1 - ALPHA, df))
    return {"mean": mean, "std": std, "bins": len(observed), "df": df, "chi2": chi2,
            "critical": critical, "accepted": chi2 <= critical}
