"""Частина 1: експоненційний генератор і мультиплікативний конгруентний."""

import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import rng
from scipy import stats

matplotlib.use("Agg")

N = 10_000
OUT = Path(__file__).resolve().parents[1] / "out"
OUT.mkdir(exist_ok=True)

LAMBDAS = [0.5, 1.0, 2.0, 5.0]
VARIANTS = [
    (rng.A, rng.C, "a = 5¹³, c = 2³¹  (задані)"),
    (5**5, rng.C, "a = 5⁵, c = 2³¹"),
    (3, rng.C, "a = 3, c = 2³¹"),
    (rng.A, 2**16, "a = 5¹³, c = 2¹⁶"),
    (16807, 2**31 - 1, "a = 7⁵, c = 2³¹−1"),
]
OK, NO = "#2a9d5c", "#c1443c"


def verdict_box(ax, chi2, crit, p, passed, extra=""):
    ax.text(
        0.97,
        0.95,
        f"χ² = {chi2:.2f}   кр = {crit:.2f}\np = {p:.4f}{extra}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        bbox={
            "boxstyle": "round,pad=0.4",
            "fc": "white",
            "ec": OK if passed else NO,
            "lw": 1.6,
            "alpha": 0.92,
        },
    )


def part_exponential(report):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    print("\nГЕНЕРАТОР 1:  x = −(1/λ)·ln(ξ)")
    for ax, lam in zip(axes.ravel(), LAMBDAS, strict=True):
        data = rng.exponential(lam, N, np.random.default_rng(20260910 + int(lam * 10)))
        dist = stats.expon(scale=1 / lam)
        chi2, df, crit, p, nb = rng.chi2_test(data, dist)
        d = rng.describe(data)

        counts, edges = np.histogram(data, bins=rng.BINS)
        ax.bar(
            edges[:-1],
            counts,
            width=np.diff(edges),
            align="edge",
            color="#4c78a8",
            edgecolor="white",
            linewidth=0.6,
            label="спостережувані частоти $n_i$",
        )
        centers = (edges[:-1] + edges[1:]) / 2
        ax.plot(
            centers,
            N * np.diff(dist.cdf(edges)),
            color=NO,
            lw=2,
            marker="o",
            ms=3,
            label="очікувані за законом $n\\cdot p_i$",
        )
        ax.set_title(
            f"λ = {lam}    середнє {d['mean']:.4f} (теор. {1 / lam:.4f}),   "
            f"дисперсія {d['var']:.4f} (теор. {1 / lam**2:.4f})",
            fontsize=9,
        )
        ax.set_xlabel("x")
        ax.set_ylabel("кількість влучень")
        ax.legend(fontsize=7, loc="center right")
        verdict_box(ax, chi2, crit, p, chi2 < crit, f"\ndf = {df},  інтервалів {nb}")

        print(
            f"  λ={lam:<5} mean={d['mean']:.5f}  var={d['var']:.5f}  "
            f"χ²={chi2:7.3f}  кр={crit:6.3f}  p={p:.4f}  "
            f"{'відповідає' if chi2 < crit else 'ВІДХИЛЕНО'}"
        )
        report["exponential"].append(
            {
                "lambda": lam,
                **d,
                "chi2": chi2,
                "df": df,
                "critical": crit,
                "p": p,
                "passed": chi2 < crit,
            }
        )
    fig.suptitle("Експоненційний генератор: гістограми частот і очікувані частоти", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "01_exponential.png", dpi=130)
    plt.close(fig)


def part_control(report):
    """Контроль потужності та калібрування критерію."""
    data = rng.exponential(2.0, N, np.random.default_rng(20260910))
    chi2, df, crit, p, _ = rng.chi2_test(data, stats.expon(scale=1 / 3.0))
    print(
        f"\n  Контроль потужності: вибірка λ=2 проти закону λ=3 -> "
        f"χ²={chi2:.1f} при критичному {crit:.2f} — відхилено"
    )
    report["control"] = {"chi2": chi2, "critical": crit}

    reps = 1000
    bad = badu = 0
    for s in range(reps):
        x = rng.exponential(2.0, N, np.random.default_rng(s))
        c, _, cr, _, _ = rng.chi2_test(x, stats.expon(scale=0.5))
        bad += c >= cr
        u = np.random.default_rng(s).random(N)
        c, _, cr, _, _ = rng.chi2_test(u, stats.uniform(0, 1), span=(0, 1))
        badu += c >= cr
    print(
        f"  Калібрування на {reps} вибірках (очікувано 0.050): "
        f"експоненційний {bad / reps:.3f}, рівномірний {badu / reps:.3f}"
    )
    report["calibration"] = {
        "reps": reps,
        "rejection_exponential": bad / reps,
        "rejection_uniform": badu / reps,
    }

    same = [
        round(
            rng.chi2_test(
                rng.exponential(l, N, np.random.default_rng(1)), stats.expon(scale=1 / l)
            )[0],
            9,
        )
        for l in LAMBDAS
    ]
    print(
        f"  χ² при спільному зерні для λ={LAMBDAS}: {same[0]:.6f} — "
        f"{'однакові' if len(set(same)) == 1 else 'різні'}"
    )
    report["scale_invariance"] = {"identical": len(set(same)) == 1, "chi2": same[0]}


def part_mcg(report):
    print("\nГЕНЕРАТОР 2:  z(i+1) = a·z(i) mod c,  x = z/c")
    uni = stats.uniform(0, 1)
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    fig2, axes2 = plt.subplots(2, 3, figsize=(13, 7))
    k = len(VARIANTS)
    for ax, ax2, (a, c, label) in zip(axes.ravel()[:k], axes2.ravel()[:k], VARIANTS, strict=True):
        data = rng.mcg(N, a=a, c=c)
        chi2, df, crit, p, _ = rng.chi2_test(data, uni, span=(0, 1))
        d = rng.describe(data)
        corr = rng.serial_correlation(data)
        passed = chi2 < crit

        counts, edges = np.histogram(data, bins=rng.BINS, range=(0, 1))
        ax.bar(
            edges[:-1],
            counts,
            width=np.diff(edges),
            align="edge",
            color="#4c78a8",
            edgecolor="white",
            linewidth=0.6,
        )
        ax.axhline(N / rng.BINS, color=NO, lw=2, label=f"очікувані $N/k$ = {N // rng.BINS}")
        ax.set_title(
            f"{label}\nсереднє {d['mean']:.4f} (теор. 0,5),  "
            f"дисперсія {d['var']:.5f} (теор. 0,08333)",
            fontsize=8.5,
        )
        ax.set_xlabel("x")
        ax.set_ylabel("кількість влучень")
        ax.set_ylim(0, 1.6)
        ax.legend(fontsize=7, loc="lower right")
        verdict_box(ax, chi2, crit, p, passed)

        ax2.plot(
            data[:-1][:2000],
            data[1:][:2000],
            ".",
            ms=1.6,
            color=NO if abs(corr) > 0.05 else "#4c78a8",
        )
        ax2.set_title(f"{label}\nпослідовна кореляція = {corr:+.4f}", fontsize=8.5)
        ax2.set_xlabel("$x_i$")
        ax2.set_ylabel("$x_{i+1}$")
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
        ax2.set_aspect("equal")

        print(
            f"  {label:<26} mean={d['mean']:.5f}  corr={corr:+.5f}  "
            f"χ²={chi2:7.3f}  p={p:.4f}  {'рівномірний' if passed else 'ВІДХИЛЕНО'}"
        )
        report["mcg"].append(
            {
                "a": a,
                "c": c,
                "label": label,
                **d,
                "serial_correlation": corr,
                "chi2": chi2,
                "critical": crit,
                "p": p,
                "passed": passed,
            }
        )
    for axs in (axes, axes2):
        axs.ravel()[-1].axis("off")
    fig.suptitle("МКГ: перевірка на рівномірність", fontsize=11)
    fig2.suptitle("МКГ: сусідні пари $(x_i,\\ x_{i+1})$ — перевірка на незалежність", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "02_mcg_uniformity.png", dpi=130)
    plt.close(fig)
    fig2.tight_layout()
    fig2.savefig(OUT / "03_mcg_independence.png", dpi=130)
    plt.close(fig2)


def main():
    report = {"n": N, "bins": rng.BINS, "alpha": rng.ALPHA, "exponential": [], "mcg": []}
    part_exponential(report)
    part_control(report)
    part_mcg(report)
    (OUT / "part1.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nГрафіки та результати -> {OUT}")


if __name__ == "__main__":
    main()
