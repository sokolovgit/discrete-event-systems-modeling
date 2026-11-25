@dataclass(frozen=True, slots=True)
class Variant:
    label: str
    params: ConveyorParams
    expected: str
    check: Check
    overloaded: bool = False


VARIANTS = [
    Variant(
        "базові значення",
        BASE,
        "Q = λ, K = λ·t_об",
        lambda s, b: _close(s.throughput, 4.0, 0.01) and _close(s.busy_mean, 4.0, 0.03),
    ),
    Variant(
        "λ = 0,05 дет./хв",
        ConveyorParams(lam=0.05),
        "W ≈ t_об, R = 0, працює лише 1-й пристрій",
        lambda s, b: _close(s.sojourn_mean, 1.0, 0.05) and s.returns_mean == 0 and _u(s, 5) < 0.01,
    ),
    Variant(
        "λ = 2 дет./хв",
        ConveyorParams(lam=2.0),
        "U, W, R менші за базові",
        lambda s, b: _u(s, 1) < _u(b, 1) and s.sojourn_mean < b.sojourn_mean,
    ),
    Variant(
        "λ = 4,5 дет./хв",
        ConveyorParams(lam=4.5),
        "Q = λ, U, W, R більші за базові",
        lambda s, b: (
            _close(s.throughput, 4.5, 0.01)
            and _u(s, 5) > _u(b, 5)
            and s.sojourn_mean > b.sojourn_mean
            and s.returns_mean > b.returns_mean
        ),
    ),
    Variant(
        "t_об = 0,5 хв",
        ConveyorParams(t_ob=0.5),
        "K = λ·t_об = 2, W і R менші за базові",
        lambda s, b: _close(s.busy_mean, 2.0, 0.03) and s.sojourn_mean < b.sojourn_mean,
    ),
    Variant(
        "t_об = 1,05 хв",
        ConveyorParams(t_ob=1.05),
        "K = λ·t_об = 4,2, W і R більші за базові",
        lambda s, b: (
            _close(s.busy_mean, 4.2, 0.03)
            and s.sojourn_mean > b.sojourn_mean
            and s.returns_mean > b.returns_mean
        ),
    ),
    Variant(
        "обробка детермінована",
        ConveyorParams(service="det"),
        "W = 2,5, σ_W = √1,25, R = 0, U = (1, 1, 1, 1, 0)",
        lambda s, b: (
            _close(s.sojourn_mean, 2.5, 1e-3)
            and _close(s.sojourn_std, 1.25**0.5, 1e-3)
            and s.returns_mean == 0
            and all(_close(_u(s, k), 1.0, 1e-3) for k in range(1, 5))
            and _u(s, 5) < 1e-3
        ),
    ),
    Variant(
        "b_i = 1",
        ConveyorParams.uniform(5, 1),
        "W і R значно менші, U1 більше",
        lambda s, b: s.sojourn_mean < b.sojourn_mean / 2 and _u(s, 1) > _u(b, 1),
    ),
    Variant(
        "b_5 = 10",
        ConveyorParams(buffers=(0, 0, 0, 0, 10)),
        "R і W менші, U5 більше",
        lambda s, b: s.returns_mean < b.returns_mean and _u(s, 5) > _u(b, 5),
    ),
    Variant(
        "n = 4",
        ConveyorParams.uniform(4),
        "Q < λ, K = Q·t_об, сталого режиму немає",
        lambda s, b: s.throughput < 0.95 * 4.0 and _close(s.busy_mean, s.throughput, 0.02),
        overloaded=True,
    ),
    Variant(
        "n = 6",
        ConveyorParams.uniform(6),
        "R менше, з'являється U6 < U5",
        lambda s, b: s.returns_mean < b.returns_mean and 0 < _u(s, 6) < _u(s, 5),
    ),
    Variant(
        "t_пов = 0 хв",
        ConveyorParams(t_ret=0.0),
        "W менше на t_пов·R",
        lambda s, b: _close(s.sojourn_mean, b.sojourn_mean - BASE.t_ret * b.returns_mean, 0.03),
    ),
    Variant(
        "t_пов = 10 хв",
        ConveyorParams(t_ret=10.0),
        "W більше на час повернень, кількість переїздів та сама",
        lambda s, b: (
            s.sojourn_mean > b.sojourn_mean
            and _close(_moves(s, ConveyorParams(t_ret=10.0)), _moves(b, BASE), 0.03)
        ),
    ),
    Variant(
        "t_пер = 0,5 хв",
        ConveyorParams(t_move=0.5),
        "W менше, кількість переїздів та сама",
        lambda s, b: (
            s.sojourn_mean < b.sojourn_mean
            and _close(_moves(s, ConveyorParams(t_move=0.5)), _moves(b, BASE), 0.03)
        ),
    ),
    Variant(
        "t_пер = 2 хв",
        ConveyorParams(t_move=2.0),
        "W більше за базове",
        lambda s, b: s.sojourn_mean > b.sojourn_mean,
    ),
]


def check(runs: pd.DataFrame, series: pd.DataFrame) -> tuple[int, float]:
    means = runs.groupby("group").mean(numeric_only=True)
    spread = runs.groupby("group").sojourn_mean.std()
    base, failed = means.loc["v0"], 0
    for i, v in enumerate(VARIANTS):
        s = means.loc[f"v{i}"]
        ok = v.check(s, base)
        failed += not ok
        print(
            f"{'OK  ' if ok else 'FAIL'} {i + 1} {v.label:20} W={s.sojourn_mean:6.2f}  {v.expected}"
        )
    for i, v in enumerate(VARIANTS):
        s = means.loc[f"v{i}"]
        fits = all(
            0 <= s[f"queue_mean_{k}"] <= v.params.buffers[k - 1] for k in range(1, v.params.n + 1)
        )
        failed += not fits
        print(f"{'OK  ' if fits else 'FAIL'} {i + 1} заповненість буферів у межах ємності")
    over = series[series.lam == SERIES_LAMBDAS[1]].L
    grows = over.iloc[-1] > 3 * over.iloc[len(over) // 4]
    failed += not grows
    print(f"{'OK  ' if grows else 'FAIL'} перевантаження: L росте з часом")
    steady = [f"v{i}" for i, v in enumerate(VARIANTS) if not v.overloaded]
    variant_runs = runs[runs.group.isin(steady)]
    little = (
        (variant_runs.sojourn_sample_mean - variant_runs.sojourn_mean).abs()
        / variant_runs.sojourn_mean
    ).max()
    print(f"середнє значень W проти накопиченої суми: найбільше відносне відхилення {little:.2e}")
    print(
        "розкид W між прогонами, найбільший відносний: "
        f"{(spread / means.sojourn_mean)[steady].max():.3f}"
    )
    return failed, little
