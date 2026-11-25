import sys
from collections.abc import Sequence

import matplotlib.pyplot as plt
import pandas as pd
from conveyor import ConveyorParams, build
from matplotlib.ticker import FuncFormatter
from report.latex import macro, num, table
from report.paths import GENERATED, MEDIA, RESULTS
from spn import Simulator, Tracer

from verification.petriobj import CASES as CHECK_CASES
from verification.petriobj import OUT as CHECK_OUT
from verification.simultaneity import LAMBDAS as SIM_LAMBDAS
from verification.simultaneity import baseline, study
from verification.speed import measure
from verification.verify import (
    BASE,
    CHECK_RUNS,
    DURATION,
    EDGE_DURATIONS,
    EDGE_LAMBDAS,
    LAMBDAS,
    LONG_DURATION,
    RUNS,
    SERIES_LAMBDAS,
    SERIES_UNTIL,
    VARIANTS,
    WARMUP,
    check,
    simulate,
)

OUT = RESULTS / "verify"
SOURCE = "verification.publish"
TRACE_SEED, TRACE_SPAN = 1, 0.5

BLUE, ORANGE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#1f1f1e", "#6b6a63", "#e3e2dc"


VARIANT_TEX = [
    "базові значення",
    r"$\lambda = 0{,}05$~дет./хв",
    r"$\lambda = 2$~дет./хв",
    r"$\lambda = 4{,}5$~дет./хв",
    r"$t_{\text{об}} = 0{,}5$~хв",
    r"$t_{\text{об}} = 1{,}05$~хв",
    r"обробка детермінована",
    r"$b_i = 1$",
    r"$b_5 = 10$",
    r"$n = 4$",
    r"$n = 6$",
    r"$t_{\text{пов}} = 0$~хв",
    r"$t_{\text{пов}} = 10$~хв",
    r"$t_{\text{пер}} = 0{,}5$~хв",
    r"$t_{\text{пер}} = 2$~хв",
]
VARIANT_INDEX = {v.label: i for i, v in enumerate(VARIANTS)}
DASH = "--"


def _v(label: str) -> str:
    return f"v{VARIANT_INDEX[label]}"


def _steady(groups: pd.Index) -> list[str]:
    return [f"v{i}" for i, v in enumerate(VARIANTS) if not v.overloaded and f"v{i}" in groups]


def _dec(x: float) -> str:
    return f"{x:g}".replace(".", "{,}")


def _buffers_tex(b: tuple[int, ...]) -> str:
    if len(set(b)) == 1:
        return str(b[0])
    return "(" + ",".join(map(str, b)) + ")"


def _inputs(params: ConveyorParams) -> list[str]:
    cells = {
        "lam": _dec(params.lam),
        "t_ob": _dec(params.t_ob),
        "service": params.service,
        "n": str(params.n),
        "buffers": _buffers_tex(params.buffers),
        "t_move": _dec(params.t_move),
        "t_ret": _dec(params.t_ret),
    }
    base_n = BASE.n
    changed = {
        "lam": params.lam != BASE.lam,
        "t_ob": params.t_ob != BASE.t_ob,
        "service": params.service != BASE.service,
        "n": params.n != base_n,
        "buffers": params.n == base_n and params.buffers != BASE.buffers,
        "t_move": params.t_move != BASE.t_move,
        "t_ret": params.t_ret != BASE.t_ret,
    }
    return [rf"\textbf{{{v}}}" if changed[k] else v for k, v in cells.items()]


def _variants_table(means: pd.DataFrame, spread: pd.Series) -> str:
    rows = []
    for i, v in enumerate(VARIANTS):
        s = means.loc[f"v{i}"]
        tail = (
            [DASH] * 4
            if v.overloaded
            else [
                num(s.sojourn_mean, 2),
                num(spread[f"v{i}"], 2),
                num(s.sojourn_std, 2),
                num(s.returns_mean),
            ]
        )
        rows.append([str(i + 1), *_inputs(v.params), num(s.throughput), num(s.busy_mean), *tail])
    tex = table(
        "|L{0.45cm}|L{0.75cm}|L{0.75cm}|L{0.9cm}|L{0.35cm}|L{1.65cm}|L{0.7cm}|L{0.7cm}|"
        "L{1.0cm}|L{0.95cm}|L{1.05cm}|L{0.85cm}|L{0.95cm}|L{0.95cm}|",
        "Результати верифікації варіюванням вхідних змінних і параметрів "
        f"({RUNS} прогонів по {_thousands(WARMUP + DURATION)}~хв: відкидання перших "
        f"{_thousands(WARMUP)}~хв, час спостереження {_thousands(DURATION)}~хв; "
        r"$\lambda$ -- дет./хв, $Q$ -- дет./хв, часи -- хв; змінене значення виділено жирним)",
        "tab:verify",
        ["№", r"$\lambda$", r"$t_{\text{об}}$", "закон", "$n$", "$b_i$", r"$t_{\text{пер}}$",
         r"$t_{\text{пов}}$", "$Q$", r"$\overline{K}$", r"$\overline{W}$", r"$s_{\overline{W}}$",
         r"$\sigma_W$", r"$\overline{R}$"],
        rows,
        source=SOURCE,
    )  # fmt: skip
    return "{\\footnotesize\\setlength\\tabcolsep{2pt}\n" + tex + "}\n"


def _thousands(x: float) -> str:
    return f"{x:,.0f}".replace(",", r"\," if x >= 10_000 else "")


def _utilization_table(means: pd.DataFrame) -> str:
    rows = []
    for i, v in enumerate(VARIANTS):
        s = means.loc[f"v{i}"]
        cells = [num(s[f"utilization_{k}"]) if k <= v.params.n else "--" for k in range(1, 7)]
        rows.append([str(i + 1), VARIANT_TEX[i], *cells])
    return table(
        "|L{0.7cm}|L{3.6cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|",
        "Завантаження пристроїв у варіантах верифікації",
        "tab:verify-u",
        ["№", "Змінена величина", "$U_1$", "$U_2$", "$U_3$", "$U_4$", "$U_5$", "$U_6$"],
        rows,
        source=SOURCE,
    )


def _buffers(s: pd.Series, n: int) -> float:
    return sum(s[f"queue_mean_{k}"] for k in range(1, n + 1))


def _buffers_table(means: pd.DataFrame) -> str:
    rows = []
    for label in ("b_i = 1", "b_5 = 10"):
        i = VARIANT_INDEX[label]
        s = means.loc[f"v{i}"]
        rows.append([str(i + 1), VARIANT_TEX[i], *(num(s[f"queue_mean_{k}"]) for k in range(1, 6))])
    return table(
        "|L{0.7cm}|L{3.6cm}|L{1.8cm}|L{1.8cm}|L{1.8cm}|L{1.8cm}|L{1.8cm}|",
        "Середня заповненість буферів у варіантах з буферами",
        "tab:verify-b",
        ["№", "Змінена величина", r"$\overline{B}_1$", r"$\overline{B}_2$", r"$\overline{B}_3$",
         r"$\overline{B}_4$", r"$\overline{B}_5$"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _runs_table(runs: pd.DataFrame) -> str:
    rows = []
    for i, v in enumerate(VARIANTS):
        for _, s in runs[runs.group == f"v{i}"].iterrows():
            mid = (
                [DASH] * 3
                if v.overloaded
                else [num(s.sojourn_mean, 2), num(s.sojourn_std, 2), num(s.returns_mean)]
            )
            rows.append([str(i + 1), str(int(s.seed)), num(s.throughput), num(s.busy_mean),
                         *mid, num(_buffers(s, v.params.n))])  # fmt: skip
    return table(
        "|L{1.9cm}|L{1.6cm}|L{2cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|L{1.6cm}|L{2.2cm}|",
        "Результати окремих прогонів верифікації",
        "tab:verify-runs",
        ["Варіант", "Зерно", r"$Q$, дет./хв", r"$\overline{K}$", r"$\overline{W}$, хв",
         r"$\sigma_W$, хв", r"$\overline{R}$", r"$\sum \overline{B}_i$"],
        rows,
        source=SOURCE,
    )  # fmt: skip


CASE_TEX = {
    "база": "базові значення",
    "буфери по 1": r"$b_i = 1$",
    "10 перед 5-м": r"$b_5 = 10$",
    "n = 6": r"$n = 6$",
    "λ = 0,2": r"${\lambda = 0{,}2}$~дет./хв",
}


def _independent_table(means: pd.DataFrame) -> str:
    check = pd.read_csv(CHECK_OUT / "check.csv").set_index(["case", "model"])
    rows = []
    for i, (name, *_) in enumerate(CHECK_CASES):
        po, des, own = check.loc[(name, "petriobj")], check.loc[(name, "des")], means.loc[f"c{i}"]
        rows.append([CASE_TEX[name], num(po.W), num(des.W), num(own.sojourn_mean),
                     num(po.R), num(des.R), num(own.returns_mean)])  # fmt: skip
    return table(
        "|L{3.4cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|",
        "Порівняння з незалежними реалізаціями моделі",
        "tab:verify-independent",
        [r"Конфігурація", r"$\overline{W}$, хв, PetriObj", r"$\overline{W}$, хв, подієва",
         r"$\overline{W}$, хв, модель", r"$\overline{R}$, PetriObj", r"$\overline{R}$, подієва",
         r"$\overline{R}$, модель"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _comparison_numbers(means: pd.DataFrame, spread: pd.Series) -> dict[str, str]:
    check = pd.read_csv(CHECK_OUT / "check.csv").set_index(["case", "model"])
    des_diff, po_diff = [], []
    for i, (name, *_) in enumerate(CHECK_CASES):
        own = means.loc[f"c{i}"].sojourn_mean
        des_diff.append(abs(own - check.loc[(name, "des")].W) / own)
        po_diff.append(abs(own - check.loc[(name, "petriobj")].W) / own)
    return {
        "verifyDesDiff": num(100 * max(des_diff), 1),
        "verifyPoDiff": num(100 * max(po_diff), 1),
        "verifyCheckSE": num(spread["c0"] / CHECK_RUNS**0.5, 2),
        "verifyCheckRuns": str(CHECK_RUNS),
    }


def _trace() -> tuple[str, tuple[float, float]]:
    model = build(BASE)
    belt = model.belt
    tracer = Tracer((*belt, *model.free, model.returns))
    Simulator(model, seed=TRACE_SEED, observers=[tracer]).run(60.0)
    back = next(r.t for r in tracer.records if r.transition == "Повернення" and r.kind == "вихід")
    lo, n = back - TRACE_SPAN, len(belt)

    def digits(xs: Sequence[int]) -> str:
        return " ".join(map(str, xs))

    rows = [
        [num(r.t, 3), r.kind, r.transition.replace("→", r"$\to$"),
         num(r.moment, 3) if r.kind == "вхід" else "",
         digits(r.marking[:n]), digits(r.marking[n : 2 * n]), str(r.marking[-1])]
        for r in tracer.records
        if lo <= r.t <= back + 1e-9
    ]  # fmt: skip
    tex = table(
        "|L{1.4cm}|L{1.3cm}|L{3.0cm}|L{2.0cm}|L{2.5cm}|L{2.5cm}|L{0.9cm}|",
        rf"Фрагмент протоколу подій базової моделі від {num(lo, 2)} до {num(back, 2)} хв "
        "(маркування після події)",
        "tab:trace",
        ["$t$, хв", "Подія", "Перехід", "Момент виходу, хв", r"$A_1 \ldots A_5$",
         r"$F_1 \ldots F_5$", "$R$"],
        rows,
        source=SOURCE,
    )  # fmt: skip
    return "{\\small\\renewcommand\\arraystretch{0.9}\n" + tex + "}\n", (lo, back)


def _style(ax: plt.Axes) -> None:
    comma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
    ax.xaxis.set_major_formatter(comma)
    ax.yaxis.set_major_formatter(comma)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=12)


def _plot_series(series: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.6))
    for ax, lam, color in zip(axes, SERIES_LAMBDAS, (BLUE, ORANGE), strict=True):
        s = series[series.lam == lam]
        ax.plot(s.t, s.L, color=color, linewidth=2)
        ax.set_title(rf"$\lambda = {num(lam, 0)}$ дет./хв", fontsize=12, color=INK)
        ax.set_xlabel("Час моделювання, хв", fontsize=12, color=INK)
        ax.set_ylabel("Кількість деталей у системі, дет.", fontsize=12, color=INK)
        ax.set_xlim(0, SERIES_UNTIL)
        ax.set_ylim(0, None)
        _style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "verify-in-system.pdf")
    plt.close(fig)


def _plot_lambda(means: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    w = [means.loc[f"l{i}"].sojourn_mean for i in range(len(LAMBDAS))]
    ax.plot(LAMBDAS, w, color=BLUE, linewidth=2, marker="o", markersize=6)
    ax.set_xlabel(r"Інтенсивність надходження $\lambda$, дет./хв", fontsize=12, color=INK)
    ax.set_ylabel(r"$\overline{W}$, хв", fontsize=12, color=INK)
    ax.set_ylim(0, None)
    _style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "verify-lambda.pdf")
    plt.close(fig)


def main() -> int:
    plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix"})
    runs, series = simulate()
    failed, little = check(runs, series)
    means = runs.groupby("group").mean(numeric_only=True)
    spread = runs.groupby("group").sojourn_mean.std()

    def moves(label: str) -> str:
        params = VARIANTS[VARIANT_INDEX[label]].params
        s = means.loc[_v(label)]
        return num(
            (s.sojourn_mean - params.t_ob - params.t_ret * s.returns_mean) / params.t_move, 2
        )

    steady = _steady(means.index)
    long = means.loc["long"]
    base_w = means.loc["v0"].sojourn_mean
    over = means.loc[_v("n = 4")]
    print("замір прискорення…", flush=True)
    fast5, fast8 = measure(BASE), measure(ConveyorParams.uniform(8))
    print("перевірка допуску одночасності…", flush=True)
    sim = [study(lam) for lam in SIM_LAMBDAS]
    rounding = max(r["rounding_max"] for r in sim)
    mantissa, exponent = f"{rounding:.1e}".split("e")

    numbers = {
        "verifyLittle": num(100 * little, 2),
        "verifySpread": num(100 * (spread / means.sojourn_mean)[steady].max(), 1),
        "verifyOverloadQ": num(means.loc["o"].throughput, 2),
        "verifyOverloadK": num(means.loc["o"].busy_mean, 2),
        "verifyEdgeLam": num(EDGE_LAMBDAS[0], 2),
        "verifyPastLam": num(EDGE_LAMBDAS[1], 1),
        "verifyEdgeShort": f"{EDGE_DURATIONS[0]:,.0f}".replace(",", r"\,"),
        "verifyEdgeLong": f"{EDGE_DURATIONS[1]:,.0f}".replace(",", r"\,"),
        "verifyEdgeWShort": num(means.loc["e00"].sojourn_mean, 0),
        "verifyEdgeWLong": num(means.loc["e01"].sojourn_mean, 0),
        "verifyPastWShort": num(means.loc["e10"].sojourn_mean, 0),
        "verifyPastWLong": num(means.loc["e11"].sojourn_mean, 0),
        **_comparison_numbers(means, spread),
        "verifyMovesBase": moves("базові значення"),
        "verifyMovesRet": moves("t_пов = 0 хв"),
        "verifyMovesRetUp": moves("t_пов = 10 хв"),
        "verifyMovesMoveDown": moves("t_пер = 0,5 хв"),
        "verifyMovesMove": moves("t_пер = 2 хв"),
        "verifyBufFirst": num(means.loc[_v("b_i = 1")].queue_mean_1),
        "verifyBufLast": num(means.loc[_v("b_i = 1")].queue_mean_5),
        "verifyBufTen": num(means.loc[_v("b_5 = 10")].queue_mean_5, 2),
        "verifyFourQ": num(over.throughput, 2),
        "verifyFourK": num(over.busy_mean, 2),
        "verifyLongDuration": f"{int(LONG_DURATION):,}".replace(",", r"\,"),
        "verifyLongParts": num(long.completed / 1000, 0),
        "verifyLongW": num(long.sojourn_mean, 2),
        "verifyLongDiff": num(100 * abs(long.sojourn_mean - base_w) / base_w, 1),
        "verifySpeedFull": num(fast5["full"], 1),
        "verifySpeedAdapted": num(fast5["adapted"], 1),
        "verifySpeedRatio": num(fast5["ratio"], 1),
        "verifySpeedRatioEight": num(fast8["ratio"], 1),
        "verifySimRounding": f"{mantissa.replace('.', ',')} \\cdot 10^{{{int(exponent)}}}",
        "verifySimMargin": num(1e-9 / rounding, 0),
        "verifySimMerged": str(max(r["merged_distinct"] for r in sim)),
        "verifySimCloseExact": f"{min(r['close_exact'] for r in sim):,}".replace(",", r"\,"),
        "verifySimCloseTol": str(max(r["close_tolerance"] for r in sim)),
        "verifySimCloseBinary": str(baseline()),
    }
    print(numbers)

    OUT.mkdir(parents=True, exist_ok=True)
    runs.to_csv(OUT / "runs.csv", index=False)
    series.to_csv(OUT / "in_system.csv", index=False)
    GENERATED.mkdir(parents=True, exist_ok=True)
    (GENERATED / "verify-numbers.tex").write_text(
        f"% Згенеровано {SOURCE} — не редагувати вручну.\n"
        + "".join(f"\\newcommand\\{k}{{{macro(v)}}}\n" for k, v in numbers.items())
    )
    (GENERATED / "verify-variants.tex").write_text(_variants_table(means, spread))
    (GENERATED / "verify-utilization.tex").write_text(_utilization_table(means))
    (GENERATED / "verify-buffers.tex").write_text(_buffers_table(means))
    (GENERATED / "verify-runs.tex").write_text(_runs_table(runs))
    (GENERATED / "verify-independent.tex").write_text(_independent_table(means))
    trace_tex, (lo, hi) = _trace()
    (GENERATED / "trace.tex").write_text(trace_tex)
    print(f"протокол: {lo:g}–{hi:g} хв")
    _plot_series(series)
    _plot_lambda(means)
    print(f"→ {OUT}/\n→ {GENERATED}/\n→ {MEDIA}/verify-*.pdf")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
