import sys
from collections.abc import Callable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from conveyor import ConveyorParams
from matplotlib.ticker import FuncFormatter
from report.latex import macro, num, table
from report.paths import GENERATED, MEDIA, RESULTS
from scipy import stats
from verification.publish import BLUE, INK, ORANGE, _style

from experiments.experiments import (
    BASE,
    BUSY_DT,
    BUSY_EVERY,
    BUSY_LAGS,
    DEVICES,
    DURATION,
    EPS_REL,
    FINAL_SEED,
    FINAL_TOP,
    LAWS,
    LONG_WARMUP,
    OVER_DURATION,
    OVER_UNTIL,
    PILOT,
    PILOT_SEEDS,
    PILOT_UNTIL,
    RUNS,
    SAMPLE_STEP,
    SCREEN_ALPHA,
    SCREEN_RUNS,
    WARMUP,
    WINDOW,
    anova,
    base_runs,
    binomial_test,
    busy_runs,
    chi2_test,
    cycle_shares,
    decomposition,
    devices,
    difference,
    duration,
    final,
    late_start,
    mixture_cdf,
    mixture_test,
    normal_test,
    overloaded,
    placements,
    screen,
    series,
    shortlist,
    trajectories,
    transient,
    windowed,
)

OUT = RESULTS / "experiments"
SOURCE = "experiments.publish"
GREEN = "#2e9e5b"
HIST_UNTIL = 50.0
WORDS = {5: "Five", 6: "Six", 7: "Seven", 8: "Eight"}
CONFIG_TEX = {
    "базові значення": "базові значення",
    "b_i = 1": r"$b_i = 1$",
    "b_5 = 10": r"$b_5 = 10$",
    "n = 6": r"$n = 6$",
    "n = 8": r"$n = 8$",
    "n = 3": r"$n = 3$",
    "n = 4": r"$n = 4$",
}
FRESH = "--fresh" in sys.argv


def _cached(name: str, compute: Callable[[], pd.DataFrame]) -> pd.DataFrame:
    path = OUT / f"{name}.csv"
    if path.exists() and not FRESH:
        return pd.read_csv(path)
    frame = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return frame


def _write(name: str, tex: str) -> None:
    (GENERATED / f"{name}.tex").write_text(tex)


def _int(x: float) -> str:
    return f"{round(x):,}".replace(",", r"\,") if x >= 10_000 else str(round(x))


THOUSANDS = FuncFormatter(
    lambda x, _: f"{x:,.0f}".replace(",", "\u2009") if x >= 10_000 else f"{x:g}"
)


def _pilot_table(traj: pd.DataFrame) -> tuple[str, dict[str, float]]:
    rows, found = [], {}
    for name in PILOT:
        t = traj[traj.config == name]
        last = t[t.t == t.t.max()]
        over = overloaded(PILOT[name])
        tw = float("nan") if over else duration(t, "W")
        found[name] = tw
        w = "--" if over else num(last.W.mean(), 2)
        t_w = "--" if over else _int(tw)
        resp = "Q" if over else "W"
        warm = transient(windowed(t, resp))
        t_q = duration(t, "Q")
        if np.isnan(warm):
            warm_tex = "--"
        elif warm == 0:
            warm_tex = r"$<$~" + _int(WINDOW)
        else:
            warm_tex = _int(warm)
        t_q_tex = r"$\le$~" + _int(t_q) if t_q <= t.t.min() else _int(t_q)
        rows.append([CONFIG_TEX[name], w, warm_tex, t_w, num(last.Q.mean()), t_q_tex])
    tex = table(
        "|L{3.2cm}|L{2.9cm}|L{2.6cm}|L{2.2cm}|L{2.0cm}|L{2.0cm}|",
        "Перехідний період і тривалість експерименту за пробними траєкторіями",
        "tab:exp-pilot",
        ["Конфігурація", r"$\overline{W}$ наприкінці траєкторії, хв",
         "Перехідний період, хв", r"$T$ за $\overline{W}$, хв", r"$Q$, дет./хв",
         r"$T$ за $Q$, хв"],
        rows,
        source=SOURCE,
    )  # fmt: skip
    return tex, found


def _base_table(frame: pd.DataFrame) -> str:
    items = [
        (r"Вихідний потік $Q$, дет./хв", "throughput", 3),
        (r"Середній час перебування $\overline{W}$, хв", "sojourn_mean", 2),
        (r"Середнє квадратичне відхилення $\sigma_W$, хв", "sojourn_std", 2),
        *((rf"Завантаження пристрою $U_{i}$", f"utilization_{i}", 3) for i in range(1, 6)),
        (r"Середня кількість зайнятих пристроїв $\overline{K}$", "busy_mean", 3),
        (r"Середнє квадратичне відхилення $\sigma_K$", "busy_std", 3),
        (r"Середня кількість повернень $\overline{R}$", "returns_mean", 3),
    ]
    rows = []
    for title, col, digits in items:
        s = frame[col].std()
        rows.append(
            [title, num(frame[col].mean(), digits), num(s, digits + 1), num(s / 2, digits + 1)]
        )
    return table(
        "|L{8.7cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|",
        f"Статистичні характеристики базової моделі ({_conditions()})",
        "tab:exp-base",
        ["Характеристика", "Середнє", r"$s$", r"$\varepsilon = s/2$"],
        rows,
        source=SOURCE,
    )


def _pk_table(frame: pd.DataFrame) -> str:
    cells = [num(frame[f"busy_share_{k}"].mean(), 4) for k in range(6)]
    return table(
        "|L{2.4cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|L{1.9cm}|",
        "Розподіл кількості зайнятих пристроїв базової моделі",
        "tab:exp-pk",
        ["$k$", "0", "1", "2", "3", "4", "5"],
        [["$P_k$", *cells]],
        source=SOURCE,
    )


def _verdict(r: dict) -> str:
    return "не відхиляється" if r["accepted"] else "відхиляється"


def _chi2_table(tests: list[dict], mix: dict) -> str:
    rows = []
    for r in tests:
        dist = LAWS[r["law"]][0]
        mean, std = dist.mean(*r["params"]), dist.std(*r["params"])
        rows.append([r["law"], num(mean, 2), num(std, 2), str(r["bins"]), str(r["df"]),
                     num(r["chi2"], 1), num(r["critical"], 1), _verdict(r)])  # fmt: skip
    rows.append(["суміш зсунутих експонент", num(mix["mean"], 2), num(mix["std"], 2),
                 str(mix["bins"]), str(mix["df"]), num(mix["chi2"], 1), num(mix["critical"], 1),
                 _verdict(mix)])  # fmt: skip
    return table(
        "|L{3.8cm}|L{2.1cm}|L{1.8cm}|L{0.7cm}|L{0.7cm}|L{1.3cm}|L{1.3cm}|L{2.7cm}|",
        r"Перевірка гіпотез про закон розподілу часу перебування за критерієм $\chi^2$",
        "tab:exp-chi2",
        ["Закон", "Середнє закону, хв", r"$\sigma$ закону, хв", "$S$", r"$\nu$", r"$\chi^2$",
         r"$\chi^2_{0{,}05}$", "Гіпотеза"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _plot_pilot(traj: pd.DataFrame, found: dict[str, float]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.8))
    for ax, name in zip(axes, ("базові значення", "b_i = 1"), strict=True):
        t = traj[traj.config == name]
        for k, (_, s) in enumerate(t.groupby("seed")):
            ax.plot(s.t, s.W, color=BLUE, linewidth=1, label="траєкторії" if k == 0 else None)
        ax.axvline(found[name], color=ORANGE, linewidth=1.5, linestyle="--", label="$T$")
        ax.set_title(CONFIG_TEX[name], fontsize=12, color=INK)
        ax.set_xlabel("Час моделювання, хв", fontsize=12, color=INK)
        ax.set_ylabel(r"$\overline{W}(t)$, хв", fontsize=12, color=INK)
        ax.set_xlim(0, PILOT_UNTIL)
        _style(ax)
        ax.xaxis.set_major_formatter(THOUSANDS)
        ax.set_xticks([0, 20_000, 40_000, 60_000])
    axes[0].legend(fontsize=10, frameon=False)
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-pilot.pdf")
    plt.close(fig)


def _plot_hist(sample: np.ndarray, tests: list[dict], weights: pd.Series) -> None:
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    ax.hist(sample, bins=np.arange(0.0, HIST_UNTIL + 1.0).tolist(), density=True,
            color="#c9d8ef", edgecolor="white", label="вибірка")  # fmt: skip
    x = np.linspace(0.01, HIST_UNTIL, 2_000)
    for r, color in zip(tests, (BLUE, ORANGE, INK), strict=True):
        ax.plot(x, LAWS[r["law"]][0].pdf(x, *r["params"]), color=color, linewidth=1.5,
                label=r["law"])  # fmt: skip
    mixture = np.gradient(mixture_cdf(x, weights), x)
    ax.plot(x, mixture, color=GREEN, linewidth=1.2, label="суміш")
    ax.set_xlim(0, HIST_UNTIL)
    ax.legend(fontsize=11, frameon=False, loc="upper right")
    ax.set_xlabel("Час перебування, хв", fontsize=12, color=INK)
    ax.set_ylabel("Щільність, 1/хв", fontsize=12, color=INK)
    _style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-hist.pdf")
    plt.close(fig)


def _u_normal_table(tests: list[dict]) -> str:
    rows = [[f"$U_{i}$", num(r["mean"], 3), num(r["std"], 4), str(r["bins"]), str(r["df"]),
             num(r["chi2"], 1), num(r["critical"], 1), _verdict(r)]
            for i, r in enumerate(tests, start=1)]  # fmt: skip
    return table(
        "|L{2.3cm}|L{2.1cm}|L{2.1cm}|L{0.7cm}|L{0.7cm}|L{1.3cm}|L{1.3cm}|L{4.0cm}|",
        r"Перевірка нормальності завантаження пристроїв за прогонами за критерієм $\chi^2$",
        "tab:exp-u-normal",
        ["Величина", "Середнє", r"$\sigma$", "$S$", r"$\nu$", r"$\chi^2$",
         r"$\chi^2_{0{,}05}$", "Гіпотеза"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _plot_u_hist(frame: pd.DataFrame, tests: list[dict]) -> None:
    fig, grid = plt.subplots(2, 3, figsize=(6.3, 3.5))
    axes = grid.ravel()
    for i, (ax, r) in enumerate(zip(axes, tests, strict=False), start=1):
        u = frame[f"utilization_{i}"]
        edges = stats.norm.ppf(np.linspace(0.0, 1.0, 9), r["mean"], r["std"])
        edges[0], edges[-1] = min(edges[1], u.min()), max(edges[-2], u.max())
        ax.hist(u, bins=edges, density=True, color="#c9d8ef", edgecolor="white")
        x = np.linspace(edges[0], edges[-1], 200)
        ax.plot(x, stats.norm.pdf(x, r["mean"], r["std"]), color=BLUE, linewidth=1.5)
        ax.set_xlabel(f"$U_{i}$, частка часу", fontsize=11, color=INK)
        ax.set_ylabel("Щільність", fontsize=11, color=INK)
        _style(ax)
        ax.tick_params(labelsize=9)
        ax.xaxis.set_major_locator(plt.MaxNLocator(3))
    axes[-1].axis("off")
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-u-hist.pdf")
    plt.close(fig)


def _plot_transient(traj: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.6))
    panels = (("базові значення", "W", r"$\overline{W}$, хв"), ("n = 3", "Q", r"$Q$, дет./хв"))
    for ax, (name, resp, label) in zip(axes, panels, strict=True):
        means = windowed(traj[traj.config == name], resp)
        steady = means[means.index >= means.index.to_numpy().max() / 2].mean()
        early = means[means.index < OVER_UNTIL]
        ax.axhspan(steady * (1 - EPS_REL), steady * (1 + EPS_REL), color="#e8eef8")
        ax.axhline(steady, color=INK, linewidth=1, linestyle=":")
        ax.step(early.index + WINDOW, early.to_numpy(), where="pre", color=BLUE, linewidth=2)
        ax.axvline(WARMUP, color=ORANGE, linewidth=1.5, linestyle="--")
        ax.set_title(CONFIG_TEX[name], fontsize=12, color=INK)
        ax.set_xlabel("Час моделювання, хв", fontsize=12, color=INK)
        ax.set_ylabel(label, fontsize=12, color=INK)
        ax.set_xlim(0, OVER_UNTIL)
        _style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-transient.pdf")
    plt.close(fig)


def _with_buffer_sum(frame: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in frame.columns if c.startswith("queue_mean_")]
    return frame.assign(buffer_sum=frame[cols].sum(axis=1))


def _buffers_table(base: pd.DataFrame, buf: pd.DataFrame) -> str:
    items = [
        (r"Вихідний потік $Q$, дет./хв", "throughput", 3),
        (r"Середній час перебування $\overline{W}$, хв", "sojourn_mean", 2),
        (r"Середнє квадратичне відхилення $\sigma_W$, хв", "sojourn_std", 2),
        (r"Середня кількість повернень $\overline{R}$", "returns_mean", 3),
        *((rf"Завантаження пристрою $U_{i}$", f"utilization_{i}", 3) for i in range(1, 6)),
        (r"Середня кількість зайнятих пристроїв $\overline{K}$", "busy_mean", 3),
        (r"Сумарна заповненість буферів $\sum \overline{B}_i$, дет.", "buffer_sum", 3),
    ]
    rows = []
    for title, col, digits in items:
        a, b = base[col].mean(), buf[col].mean()
        change = "--" if abs(a) < 1e-9 else num(abs(100 * (b - a) / a), 1)
        if change not in ("--", "0,0") and b < a:
            change = "−" + change
        rows.append([title, "--" if abs(a) < 1e-9 else num(a, digits), num(b, digits), change])
    return table(
        "|L{8.8cm}|L{2.0cm}|L{2.0cm}|L{2.0cm}|",
        f"Характеристики конвеєра без буферів і з буферами на одну деталь ({_conditions()})",
        "tab:exp-buf1",
        ["Характеристика", "Без буферів", r"$b_i = 1$", r"Зміна, \%"],
        rows,
        source=SOURCE,
    )


def _sig(x: float) -> str:
    digits = 1 if abs(x) >= 100 else 2 if abs(x) >= 10 else 3 if abs(x) >= 1 else 4
    return num(x, digits)


def _conditions(over: bool = False) -> str:
    duration = OVER_DURATION if over else DURATION
    return (
        f"{RUNS} прогонів, відкидання перших {_int(WARMUP)}~хв, "
        f"час спостереження {_int(duration)}~хв"
    )


def _anova_table(rows: list[tuple[str, dict]], caption: str, label: str) -> str:
    body = [[name, str(r["q"]), _sig(r["d_f"]), _sig(r["d_r"]), num(r["f"], 1),
             num(r["critical"], 2), "суттєвий" if r["significant"] else "несуттєвий"]
            for name, r in rows]  # fmt: skip
    return table(
        "|L{4.4cm}|L{0.8cm}|L{2.1cm}|L{2.1cm}|L{1.6cm}|L{1.4cm}|L{2.2cm}|",
        caption,
        label,
        [
            "Відгук (одиниця) і фактор",
            "$q$",
            r"$D_f$, од.$^2$",
            r"$D_r$, од.$^2$",
            "$F$",
            r"$F_{0{,}05}$",
            "Вплив",
        ],
        body,
        source=SOURCE,
    )


def _placement(buffers: str) -> str:
    return "(" + ",~".join(buffers.split(",")) + ")"


def _label(buffers: str) -> str:
    return "(" + ", ".join(buffers.split(",")) + ")"


def _final_summary(finals: pd.DataFrame) -> pd.DataFrame:
    table_w = finals.pivot(index="seed", columns="buffers", values="sojourn_mean")
    best = table_w.mean().idxmin()
    rows = []
    for buffers in table_w.columns:
        d, eps = difference(table_w[buffers], table_w[best])
        group = finals[finals.buffers == buffers]
        rows.append({"buffers": buffers, "W": table_w[buffers].mean(), "d": d, "eps": eps,
                     "R": group.returns_mean.mean(), "best": buffers == best,
                     "same": buffers == best or d <= eps})  # fmt: skip
    return pd.DataFrame(rows).sort_values("W").reset_index(drop=True)


def _final_table(summary: pd.DataFrame, short: pd.DataFrame) -> str:
    rows = []
    rank = {b: i for i, b in enumerate(short.index, start=1)}
    for _, r in summary.iterrows():
        stage = "залишено" if short.kept[r.buffers] else "відкинуто"
        rows.append([_placement(r.buffers), str(rank[r.buffers]), num(r.W, 3),
                     "--" if r.best else num(r.d, 3), "--" if r.best else num(r.eps, 3),
                     num(r.R, 3), stage])  # fmt: skip
    return table(
        "|L{2.8cm}|L{2.2cm}|L{1.7cm}|L{1.8cm}|L{1.7cm}|L{1.5cm}|L{2.5cm}|",
        r"Десять найкращих за першим етапом розміщень буферів, упорядковані за $\overline{W}$ "
        f"за другим етапом ({_conditions()})",
        "tab:exp-final",
        [r"$(b_1, \ldots, b_5)$", "Місце за першим етапом", r"$\overline{W}$, хв",
         r"$\overline{\Delta W}$, хв", r"$\varepsilon_{\Delta}$, хв", r"$\overline{R}$",
         "Перший етап"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _plot_screen(short: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(6.0, 2.6))
    rank = np.arange(1, len(short) + 1)
    kept = short.kept.to_numpy()
    ax.plot(rank[~kept], short.W[~kept], "o", color=BLUE, markersize=2.5, label="відкинуті")
    ax.plot(rank[kept], short.W[kept], "o", color=ORANGE, markersize=5, label="залишені")
    order = {b: i for i, b in enumerate(short.index, start=1)}
    for buffers, dx, dy in (
        ("0,1,1,1,7", 60, 1.4),
        ("2,2,2,2,2", -110, 2.4),
        ("0,0,0,0,10", 90, 1.0),
    ):
        x, y = order[buffers], short.W[buffers]
        ax.annotate(_label(buffers), (x, y), (x + dx, y + dy), fontsize=11, color=INK,
                    arrowprops={"arrowstyle": "-", "color": INK, "linewidth": 0.8})  # fmt: skip
    ax.set_xlabel("Номер розміщення за зростанням $\\overline{W}$", fontsize=12, color=INK)
    ax.set_ylabel(r"$\overline{W}$, хв", fontsize=12, color=INK)
    ax.legend(fontsize=11, frameon=False)
    _style(ax)
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-screen.pdf")
    plt.close(fig)


def _devices_summary(dev: pd.DataFrame) -> pd.DataFrame:
    return dev.groupby(["n", "b"])[["throughput", "sojourn_mean", "returns_mean"]].mean()


def _devices_table(summary: pd.DataFrame) -> str:
    rows = []
    for n in DEVICES:
        over = overloaded(ConveyorParams.uniform(n))
        cells = []
        for b in (0, 1):
            r = summary.loc[(n, b)]
            cells += [num(r.throughput), "--" if over else num(r.sojourn_mean, 2)]
        rows.append([str(n), *cells])
    return table(
        "|L{1.4cm}|L{3.3cm}|L{3.3cm}|L{3.3cm}|L{3.3cm}|",
        "Продуктивність конвеєра залежно від кількості пристроїв "
        f"({_conditions()}; для $n = 3$ і $n = 4$ час спостереження {_int(OVER_DURATION)}~хв)",
        "tab:exp-devices",
        ["$n$", r"$Q$ без буферів, дет./хв", r"$\overline{W}$ без буферів, хв",
         r"$Q$ за $b_i = 1$, дет./хв", r"$\overline{W}$ за $b_i = 1$, хв"],
        rows,
        source=SOURCE,
    )  # fmt: skip


def _plot_devices(summary: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.6))
    ns = list(DEVICES)
    stable = [n for n in ns if not overloaded(ConveyorParams.uniform(n))]
    for b, color, label in ((0, BLUE, "без буферів"), (1, ORANGE, "$b_i = 1$")):
        axes[0].plot(ns, [summary.loc[(n, b)].throughput for n in ns], "o-", color=color,
                     linewidth=2, markersize=5, label=label)  # fmt: skip
        axes[1].plot(stable, [summary.loc[(n, b)].sojourn_mean for n in stable], "o-",
                     color=color, linewidth=2, markersize=5, label=label)  # fmt: skip
    for ax, ylabel, ticks in zip(axes, (r"$Q$, дет./хв", r"$\overline{W}$, хв"), (ns, stable),
                                 strict=True):  # fmt: skip
        ax.set_xticks(ticks)
        ax.set_xlabel("Кількість пристроїв $n$", fontsize=12, color=INK)
        ax.set_ylabel(ylabel, fontsize=12, color=INK)
        _style(ax)
    axes[0].legend(fontsize=11, frameon=False)
    fig.tight_layout()
    fig.savefig(MEDIA / "exp-devices.pdf")
    plt.close(fig)


def _decomposition_table(dev: pd.DataFrame) -> tuple[str, dict[int, tuple[float, float]]]:
    parts = decomposition(dev).set_index(["n", "b"])
    rows, diffs = [], {}
    for n in sorted({int(n) for n, _ in parts.index}):
        a = dev[(dev.n == n) & (dev.b == 0)].set_index("seed").sojourn_mean
        b = dev[(dev.n == n) & (dev.b == 1)].set_index("seed").sojourn_mean
        d, eps = difference(b, a)
        diffs[n] = (d, eps)
        p0, p1 = parts.loc[(n, 0)], parts.loc[(n, 1)]
        rows.append([str(n), _signed(d, 3), num(eps, 3), _signed(p1.move - p0.move, 2),
                     _signed(p1.back - p0.back, 2), num(p1.wait, 2)])  # fmt: skip
    tex = table(
        "|L{1.2cm}|L{2.6cm}|L{2.0cm}|L{2.9cm}|L{2.9cm}|L{2.9cm}|",
        r"Зміна середнього часу перебування від буферів на одну деталь та її складові",
        "tab:exp-decomp",
        ["$n$", r"$\overline{\Delta W}$, хв", r"$\varepsilon_{\Delta}$, хв",
         r"Зміна часу переїздів, хв", r"Зміна часу повернень, хв",
         r"Очікування в буферах, хв"],
        rows,
        source=SOURCE,
    )  # fmt: skip
    return tex, diffs


def _signed(x: float, digits: int) -> str:
    text = num(abs(x), digits)
    return ("−" if x < 0 and text.strip("0,") else "+") + text if text.strip("0,") else text


def _base_cached() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    paths = [OUT / f"{n}.csv" for n in ("base", "sample", "acf", "weights")]
    if all(p.exists() for p in paths) and not FRESH:
        acf = pd.read_csv(paths[2]).set_index("lag").acf
        weights = pd.read_csv(paths[3]).set_index("D").p
        return pd.read_csv(paths[0]), pd.read_csv(paths[1]), acf, weights
    frame, sample, acf, weights = base_runs()
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(paths[0], index=False)
    sample.to_csv(paths[1], index=False)
    acf.rename("acf").to_csv(paths[2], index_label="lag")
    weights.rename("p").to_csv(paths[3], index_label="D")
    return frame, sample, acf, weights


def _busy_cached() -> tuple[np.ndarray, pd.Series]:
    paths = [OUT / f"{n}.csv" for n in ("busy", "busy-acf")]
    if all(p.exists() for p in paths) and not FRESH:
        return pd.read_csv(paths[0]).K.to_numpy(), pd.read_csv(paths[1]).set_index("lag").acf
    sample, acf = busy_runs()
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"K": sample}).to_csv(paths[0], index=False)
    acf.rename("acf").to_csv(paths[1], index_label="lag")
    return sample, acf


def _manual_ratio(results: list[dict]) -> float:
    return min(r["f"] * (r["q"] - 1) / (r["q"] * r["p"] - 1) / r["critical"] for r in results)


def main() -> None:
    plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix"})
    GENERATED.mkdir(parents=True, exist_ok=True)

    traj = _cached("pilot", trajectories)
    pilot_tex, found = _pilot_table(traj)
    frame, samples, acf, weights = _base_cached()
    sample = samples.W.to_numpy()
    tests = [chi2_test(sample, law) for law in LAWS]
    mix = mixture_test(samples[samples.run >= RUNS // 2].W.to_numpy(), weights)
    u_tests = [normal_test(frame[f"utilization_{i}"].to_numpy()) for i in range(1, 6)]
    busy_sample, busy_acf = _busy_cached()
    busy = binomial_test(busy_sample, BASE.n)
    late = _cached("late-start", late_start)
    late_d, late_eps = difference(late.sojourn_mean, frame.sojourn_mean)

    base = _with_buffer_sum(frame)
    buf = _with_buffer_sum(_cached("buffers1", lambda: series(ConveyorParams.uniform(5, 1))))
    buf_diff, buf_eps = difference(buf.sojourn_mean, base.sojourn_mean)
    buf_anova = anova([base.sojourn_mean.to_numpy(), buf.sojourn_mean.to_numpy()])

    screened = _cached("screen", screen)
    short = shortlist(screened)
    assert short.kept.sum() <= FINAL_TOP and short.kept.iloc[: short.kept.sum()].all()
    finals = _cached("final", lambda: final(list(short.index[:FINAL_TOP])))
    summary = _final_summary(finals)
    best = summary.iloc[0]
    second = summary.iloc[1]
    pair = finals.pivot(index="seed", columns="buffers", values="sojourn_mean")
    pair_d = pair[second.buffers] - pair[best.buffers]
    pair_t = pair_d.mean() / (pair_d.std(ddof=1) / np.sqrt(len(pair_d)))
    screen_rank = {b: i for i, b in enumerate(short.index, start=1)}
    moved = [b for i, b in enumerate(summary.buffers, start=1) if screen_rank[b] != i]
    rank = short.reset_index().reset_index().set_index("buffers")["index"] + 1
    limit = float(stats.t.ppf(1 - SCREEN_ALPHA, SCREEN_RUNS - 1))

    dev = _cached("devices", devices)
    dev_summary = _devices_summary(dev)
    dev_anova = []
    for b in (0, 1):
        part = dev[dev.b == b]
        stable = [n for n in DEVICES if not overloaded(ConveyorParams.uniform(n))]
        over = [n for n in DEVICES if n not in stable]
        dev_anova.append(
            (
                rf"$\overline{{W}}$ (хв), \mbox{{$n = {stable[0]}, \ldots, {stable[-1]}$}}, "
                rf"$b_i = {b}$",
                anova([part[part.n == n].sojourn_mean.to_numpy() for n in stable]),
            )
        )
        q_groups = [part[part.n == n].throughput.to_numpy() for n in over]
        dev_anova.append(
            (rf"$Q$ (дет./хв), $n = {over[0]}, {over[-1]}$, $b_i = {b}$", anova(q_groups))
        )

    decomp_tex, dev_diffs = _decomposition_table(dev)
    manual_ratio = _manual_ratio([buf_anova, *(r for _, r in dev_anova)])
    base_traj = traj[traj.config == "базові значення"]
    end = base_traj[base_traj.t == base_traj.t.max()].W
    warm = {name: transient(windowed(traj[traj.config == name],
                                     "Q" if overloaded(PILOT[name]) else "W"))
            for name in PILOT}  # fmt: skip
    q3 = dev[(dev.n == 3) & (dev.b == 0)].throughput
    stable_t = [v for v in found.values() if not np.isnan(v)]
    over_t = [duration(traj[traj.config == name], "Q") for name in PILOT if overloaded(PILOT[name])]
    numbers = {
        "expEps": num(100 * EPS_REL, 0),
        "expSeeds": str(PILOT_SEEDS),
        "expPilotUntil": _int(PILOT_UNTIL),
        "expOverUntil": _int(OVER_UNTIL),
        "expTBase": _int(found["базові значення"]),
        "expTMin": _int(min(stable_t)),
        "expTOver": _int(max(over_t)),
        "expWarmup": _int(WARMUP),
        "expDuration": _int(DURATION),
        "expOverDuration": _int(OVER_DURATION),
        "expRuns": str(RUNS),
        "expStep": _int(SAMPLE_STEP),
        "expStepMin": _int(SAMPLE_STEP / BASE.lam),
        "expSample": _int(len(sample)),
        "expMixSample": _int(mix["size"]),
        "expMixParams": str(len(weights)),
        "expBusyDt": num(BUSY_DT, 2),
        "expBusyStep": num(BUSY_DT * BUSY_EVERY, 1),
        "expBusyAcfOne": num(busy_acf.iloc[0], 2),
        "expBusyAcfCycle": num(busy_acf.iloc[BUSY_LAGS.index(17)], 2),
        "expBusyAcfStep": num(abs(busy_acf.iloc[-1]), 2),
        "expBusySize": _int(busy["size"]),
        "expBusyP": num(busy["p"], 3),
        "expBusyDf": str(busy["df"]),
        "expBusyChiSq": num(busy["chi2"], 0),
        "expBusyCrit": num(busy["critical"], 1),
        "expBusyVerdict": _verdict(busy),
        "expLateWarmup": _int(LONG_WARMUP),
        "expLateD": num(late_d, 3),
        "expLateEps": num(late_eps, 3),
        "expUOneMin": num(frame.utilization_1.min(), 3),
        "expUOneMax": num(frame.utilization_1.max(), 3),
        "expUFiveMin": num(frame.utilization_5.min(), 3),
        "expUFiveMax": num(frame.utilization_5.max(), 3),
        "expMixHalf": str(RUNS // 2),
        "expAcfOne": num(acf.iloc[0], 3),
        "expAcfH": num(acf[100], 3),
        "expAcfF": num(acf[400], 3),
        "expAcfE": num(acf[800], 3),
        "expWindow": _int(WINDOW),
        "expTransBase": _int(warm["базові значення"]),
        "expTransMax": _int(max(v for k, v in warm.items() if k != "базові значення")),
        "expSpreadEnd": num(100 * (end.max() - end.min()) / end.mean(), 1),
        "expEpsQ": num(q3.std() / 2, 3),
        "expQThree": num(q3.mean(), 3),
        "expPkLow": num(100 * sum(frame[f"busy_share_{k}"].mean() for k in range(3)), 1),
        "expAcfStep": num(acf[SAMPLE_STEP], 3),
        "expEpsW": num(frame.sojourn_mean.std() / 2, 2),
        "expBaseW": num(frame.sojourn_mean.mean(), 2),
        "expBaseSigmaW": num(frame.sojourn_std.mean(), 2),
        "expBaseUOne": num(frame.utilization_1.mean(), 3),
        "expBaseUFive": num(frame.utilization_5.mean(), 3),
        **{
            f"expShare{c}": num(100 * v, 1)
            for c, v in zip("ABCDE", cycle_shares(sample), strict=True)
        },
        "expBufDiff": num(-buf_diff, 2),
        "expBufEps": num(buf_eps, 2),
        "expBufGain": num(-100 * buf_diff / base.sojourn_mean.mean(), 0),
        "expBufReturns": num(base.returns_mean.mean() / buf.returns_mean.mean(), 0),
        "expScreenTotal": _int(len(placements())),
        "expScreenRuns": str(SCREEN_RUNS),
        "expScreenLimit": num(limit, 2),
        "expScreenAlpha": num(100 * SCREEN_ALPHA, 1),
        "expScreenDf": str(SCREEN_RUNS - 1),
        "expFinalTop": str(FINAL_TOP),
        "expKept": str(int(short.kept.sum())),
        "expDropped": str(int((~short.kept).sum())),
        "expNearest": _placement(short[~short.kept].index[0]),
        "expNearestD": num(short[~short.kept].d.iloc[0], 3),
        "expNearestLimit": num(limit * short[~short.kept].se.iloc[0], 3),
        "expBest": _placement(best.buffers),
        "expBestW": num(best.W, 3),
        "expWMin": num(frame.sojourn_min.min(), 2),
        "expWMax": num(frame.sojourn_max.max(), 1),
        "expAnovaManual": str(int(manual_ratio)),
        "expSecond": _placement(second.buffers),
        "expSecondD": num(second.d, 3),
        "expSecondEps": num(second.eps, 3),
        "expSecondPct": num(100 * second.d / best.W, 1),
        "expSecondT": num(pair_t, 1),
        "expMoved": str(len(moved)),
        "expMovedA": _placement(moved[0]) if moved else "",
        "expMovedB": _placement(moved[1]) if len(moved) > 1 else "",
        "expRestD": num(short.d.iloc[FINAL_TOP], 3),
        "expRest": str(len(short) - FINAL_TOP),
        "expScreenMin": num(short.W.min(), 2),
        **{f"expDiff{w}": num(abs(dev_diffs[n][0]), 3) for n, w in WORDS.items()},
        "expFinalSeeds": f"{FINAL_SEED}--{FINAL_SEED + RUNS - 1}",
        **{f"expDiffEps{w}": num(dev_diffs[n][1], 3) for n, w in WORDS.items()},
        "expUniformW": num(short.W["2,2,2,2,2"], 2),
        "expUniformRank": str(int(rank["2,2,2,2,2"])),
        "expLastW": num(short.W["0,0,0,0,10"], 2),
        "expLastRank": str(int(rank["0,0,0,0,10"])),
        "expFirstW": num(short.W["10,0,0,0,0"], 2),
        "expFirstRank": str(int(rank["10,0,0,0,0"])),
        "expWorstW": num(short.W.max(), 2),
        "expWorst": _placement(short.W.idxmax()),
    }
    print(numbers)

    (GENERATED / "exp-numbers.tex").write_text(
        f"% Згенеровано {SOURCE} — не редагувати вручну.\n"
        + "".join(f"\\newcommand\\{k}{{{macro(v)}}}\n" for k, v in numbers.items())
    )
    _write("exp-pilot", pilot_tex)
    _write("exp-base", _base_table(frame))
    _write("exp-pk", _pk_table(frame))
    _write("exp-chi2", _chi2_table(tests, mix))
    _write("exp-u-normal", _u_normal_table(u_tests))
    _write("exp-buf1", _buffers_table(base, buf))
    _write(
        "exp-anova-buf1",
        _anova_table(
            [(r"$\overline{W}$ (хв), наявність буферів", buf_anova)],
            "Дисперсійний аналіз впливу буферів на одну деталь",
            "tab:exp-anova-buf1",
        ),
    )
    _write("exp-final", _final_table(summary, short))
    _write("exp-devices", _devices_table(dev_summary))
    _write("exp-decomp", decomp_tex)
    _write(
        "exp-anova-n",
        _anova_table(
            dev_anova, "Дисперсійний аналіз впливу кількості пристроїв", "tab:exp-anova-n"
        ),
    )
    _plot_pilot(traj, found)
    _plot_transient(traj)
    _plot_hist(sample, tests, weights)
    _plot_u_hist(frame, u_tests)
    _plot_screen(short)
    _plot_devices(dev_summary)
    summary.to_csv(OUT / "final-summary.csv", index=False)


if __name__ == "__main__":
    main()
