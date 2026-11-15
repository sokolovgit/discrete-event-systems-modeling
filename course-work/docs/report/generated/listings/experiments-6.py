class BusySampler(Observer):
    def __init__(self, model: ConveyorNet, step: float, start: float) -> None:
        self.free, self.step, self.next = model.free, step, start
        self.values: list[int] = []

    def advance(self, t0: float, t1: float) -> None:
        while self.next < t1:
            self.values.append(len(self.free) - sum(f.count for f in self.free))
            self.next += self.step


def _busy_series(task: tuple[int, float]) -> np.ndarray:
    seed, step = task
    model = build(BASE)
    sampler = BusySampler(model, step, WARMUP)
    Simulator(model.net, seed=seed, observers=[sampler]).run(WARMUP + DURATION)
    return np.array(sampler.values)


def busy_runs() -> tuple[np.ndarray, pd.Series]:
    with ProcessPoolExecutor() as pool:
        dense = list(pool.map(_busy_series, [(SEED + k, BUSY_DT) for k in range(RUNS)]))
    acf = pd.Series(
        {lag * BUSY_DT: np.mean([_acf(v.astype(float), lag) for v in dense]) for lag in BUSY_LAGS}
    )
    return np.concatenate([v[::BUSY_EVERY] for v in dense]), acf


def binomial_test(sample: np.ndarray, n: int) -> dict:
    p = float(sample.mean()) / n
    counts = np.bincount(sample, minlength=n + 1)
    observed, expected = _merge(counts, stats.binom.pmf(np.arange(n + 1), n, p) * len(sample))
    df = len(observed) - 1 - 1
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    critical = float(stats.chi2.ppf(1 - ALPHA, df))
    return {"p": p, "size": len(sample), "bins": len(observed), "df": df, "chi2": chi2,
            "critical": critical, "accepted": chi2 <= critical}
