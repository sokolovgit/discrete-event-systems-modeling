def base_runs() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    results = run_all(
        replications(
            BASE, runs=RUNS, warmup=WARMUP, duration=DURATION, seed=SEED, keep_sojourn=True
        )
    )
    frame = pd.DataFrame([r.row() for r in results])
    frame["sojourn_min"] = [min(r.sojourn) for r in results]
    frame["sojourn_max"] = [max(r.sojourn) for r in results]
    picked = slice(SAMPLE_STEP - 1, None, SAMPLE_STEP)
    sample = pd.concat(
        pd.DataFrame({"run": k, "W": np.array(r.sojourn)[picked], "D": _shift(r)[picked]})
        for k, r in enumerate(results)
    )
    acf = pd.Series(
        {lag: np.mean([_acf(np.array(r.sojourn), lag) for r in results]) for lag in LAGS}
    )
    shifts = pd.Series(np.concatenate([_shift(r) for r in results[: RUNS // 2]]))
    weights = shifts.value_counts(normalize=True).sort_index()
    return frame, sample, acf, weights


def _acf(w: np.ndarray, lag: int) -> float:
    d = w - w.mean()
    return float((d[:-lag] * d[lag:]).mean() / (d * d).mean())


def cycle_shares(sample: np.ndarray, params: ConveyorParams = BASE, groups: int = 4) -> pd.Series:
    cycle = (params.n - 1) * params.t_move + params.t_ret
    index = np.minimum(sample // cycle, groups).astype(int)
    return pd.Series(np.bincount(index, minlength=groups + 1) / len(sample))
