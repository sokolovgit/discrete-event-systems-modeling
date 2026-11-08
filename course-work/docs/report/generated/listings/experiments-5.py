def base_runs() -> tuple[pd.DataFrame, np.ndarray, pd.Series]:
    results = run_all(
        replications(
            BASE, runs=RUNS, warmup=WARMUP, duration=DURATION, seed=SEED, keep_sojourn=True
        )
    )
    frame = pd.DataFrame([r.row() for r in results])
    sample = np.concatenate([np.array(r.sojourn)[SAMPLE_STEP - 1 :: SAMPLE_STEP] for r in results])
    acf = pd.Series(
        {lag: np.mean([_acf(np.array(r.sojourn), lag) for r in results]) for lag in LAGS}
    )
    return frame, sample, acf


def _acf(w: np.ndarray, lag: int) -> float:
    d = w - w.mean()
    return float((d[:-lag] * d[lag:]).mean() / (d * d).mean())


def cycle_shares(sample: np.ndarray, params: ConveyorParams = BASE, groups: int = 4) -> pd.Series:
    cycle = (params.n - 1) * params.t_move + params.t_ret
    index = np.minimum(sample // cycle, groups).astype(int)
    return pd.Series(np.bincount(index, minlength=groups + 1) / len(sample))
