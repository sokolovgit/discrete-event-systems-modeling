"""Частина 2: закон розподілу часової затримки сортування 10⁶ об'єктів."""

import json
import sys
import time
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import rng
from scipy import stats

matplotlib.use("Agg")

N_OBJECTS = 1_000_000
SAMPLES = 500
OUT = Path(__file__).resolve().parents[1] / "out"
TIMES = OUT / "sort_times.json"
OK, NO = "#2a9d5c", "#c1443c"


def measure(samples=SAMPLES, warmup=5):
    """Затримка виконання list.sort() для колекції з n_objects елементів."""
    r = np.random.default_rng(20260910)
    out = []
    for i in range(samples + warmup):
        data = r.random(N_OBJECTS).tolist()
        t = time.perf_counter()
        data.sort()
        if i >= warmup:
            out.append(time.perf_counter() - t)
        if i and i % 100 == 0:
            print(f"    {i}/{samples + warmup}", flush=True)
    return out


def plot_data(d, cut, path):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
    a1.hist(d, bins=rng.BINS, color="#4c78a8", edgecolor="white", linewidth=0.6)
    a1.axvline(cut, color=NO, ls="--", lw=1.5, label=f"95-й перцентиль = {cut:.4f} с")
    a1.set_title(
        f"Увесь діапазон [{d.min():.4f}; {d.max():.4f}] с\n20 інтервалів методики §1.3", fontsize=9
    )
    a1.set_xlabel("час сортування, с")
    a1.set_ylabel("кількість влучень")
    a1.legend(fontsize=8)

    bulk = d[d <= cut]
    a2.hist(bulk, bins=rng.BINS, color="#4c78a8", edgecolor="white", linewidth=0.6)
    a2.set_title(
        f"Базова компонента: нижні 95 % ({len(bulk)} з {len(d)} вимірювань)\n"
        f"різка нижня межа {bulk.min():.4f} с, пологий правий хвіст",
        fontsize=9,
    )
    a2.set_xlabel("час сортування, с")
    a2.set_ylabel("кількість влучень")
    fig.suptitle(
        "Часова затримка сортування: поодинокі викиди руйнують рівномірну сітку інтервалів",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_laws(d, rows, path, top=4):
    fig, ax = plt.subplots(figsize=(10, 5))
    counts, edges = np.histogram(d, bins=rng.BINS)
    ax.bar(
        edges[:-1],
        counts,
        width=np.diff(edges),
        align="edge",
        color="#4c78a8",
        edgecolor="white",
        linewidth=0.6,
        label="заміряні затримки $n_i$",
    )
    centers = (edges[:-1] + edges[1:]) / 2
    for r in rows[:top]:
        ax.plot(
            centers,
            len(d) * np.diff(r["dist"].cdf(edges)),
            lw=1.8,
            marker="o",
            ms=3,
            label=f"{r['law']}: χ² = {r['chi2']:.1f}, кр = {r['critical']:.1f}, p = {r['p']:.3f}",
        )
    ax.set_title("Жоден закон таблиці 1.1 не описує заміряну затримку", fontsize=11)
    ax.set_xlabel("час сортування, с")
    ax.set_ylabel("кількість влучень")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_imitation(d, emp, par, par_name, path):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
    bins = np.linspace(
        min(d.min(), emp.min(), par.min()), max(d.max(), emp.max(), par.max()), rng.BINS + 1
    )
    a1.hist(
        d,
        bins=bins,
        density=True,
        histtype="stepfilled",
        alpha=0.45,
        label=f"заміряні ({len(d)})",
        color="#4c78a8",
        edgecolor="#2c4a6a",
        linewidth=1.2,
    )
    a1.hist(
        emp,
        bins=bins,
        density=True,
        histtype="step",
        lw=2,
        label=f"емпіричний ({len(emp)})",
        color=OK,
    )
    a1.hist(
        par,
        bins=bins,
        density=True,
        histtype="step",
        lw=2,
        label=f"параметричний: {par_name}",
        color=NO,
    )
    a1.set_title("Заміряна затримка проти імітованої", fontsize=10)
    a1.set_xlabel("час сортування, с")
    a1.set_ylabel("щільність")
    a1.legend(fontsize=8)

    q = np.linspace(0.005, 0.995, 200)
    a2.plot(np.quantile(d, q), np.quantile(emp, q), color=OK, lw=2, label="емпіричний")
    a2.plot(
        np.quantile(d, q), np.quantile(par, q), color=NO, lw=2, label=f"параметричний ({par_name})"
    )
    lim = [d.min(), np.quantile(d, 0.995)]
    a2.plot(lim, lim, "k--", lw=1, label="ідеальний збіг")
    a2.set_xlim(lim)
    a2.set_ylim(lim)
    a2.set_title("Квантиль-квантиль: збіг форми розподілу", fontsize=10)
    a2.set_xlabel("квантилі заміряних, с")
    a2.set_ylabel("квантилі імітованих, с")
    a2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    if "--measure" in sys.argv or not TIMES.exists():
        print(f"Замір: {SAMPLES} сортувань колекції з {N_OBJECTS:,} об'єктів".replace(",", " "))
        t0 = time.perf_counter()
        TIMES.write_text(json.dumps(measure()), encoding="utf-8")
        print(f"  зайняло {time.perf_counter() - t0:.1f} с")
    d = np.array(json.loads(TIMES.read_text(encoding="utf-8")))
    st = rng.describe(d)
    print(
        f"\nЗамірів {st['n']}:  середнє {st['mean']:.6f} с,  СКВ {st['std']:.6f} с,  "
        f"мін {st['min']:.6f},  макс {st['max']:.6f}"
    )
    print(
        f"  коефіцієнт варіації {st['std'] / st['mean']:.4f},  "
        f"скіс {stats.skew(d):.2f},  ексцес {stats.kurtosis(d):.1f}"
    )
    counts, _ = np.histogram(d, bins=rng.BINS)
    print(f"  влучення по 20 інтервалах: {counts.tolist()}")

    cut = float(np.quantile(d, 0.95))
    plot_data(d, cut, OUT / "04_sort_timing.png")

    print("\nІДЕНТИФІКАЦІЯ ЗАКОНУ (увесь діапазон)")
    rows = rng.identify(d)
    for r in rows:
        print(
            f"  [{'+' if r['passed'] else '-'}] {r['law']:<16} χ² = {r['chi2']:9.2f}  "
            f"кр = {r['critical']:6.2f}  p = {r['p']:.4f}"
        )
    plot_laws(d, rows, OUT / "05_identification.png")

    print(
        f"\nДІАГНОСТИКА: базова компонента, t <= {cut:.5f} с "
        f"({(d <= cut).sum()} з {len(d)} вимірювань)"
    )
    for r in rng.identify(d[d <= cut])[:3]:
        print(
            f"  [{'+' if r['passed'] else '-'}] {r['law']:<16} χ² = {r['chi2']:9.2f}  "
            f"кр = {r['critical']:6.2f}  p = {r['p']:.4f}"
        )

    print("\nІМІТАЦІЯ ЗАТРИМКИ")
    r = np.random.default_rng(777)
    best = rows[0]
    n_imit = 10_000
    emp = rng.empirical_sample(d, n_imit, r)
    par = best["dist"].rvs(size=n_imit, random_state=r)
    acc = []
    for name, sample in (("емпіричний", emp), (f"параметричний ({best['law']})", par)):
        ks = stats.ks_2samp(d, sample)
        em = abs(sample.mean() - d.mean()) / d.mean() * 100
        es = abs(sample.std() - d.std()) / d.std() * 100
        print(
            f"  {name:<32} похибка середнього {em:5.2f} %   похибка СКВ {es:5.2f} %   "
            f"КС: D = {ks.statistic:.4f}, p = {ks.pvalue:.4f}"
        )
        acc.append(
            {
                "generator": name,
                "err_mean_pct": em,
                "err_std_pct": es,
                "ks_D": float(ks.statistic),
                "ks_p": float(ks.pvalue),
            }
        )
    plot_imitation(d, emp, par, best["law"], OUT / "06_imitation.png")

    (OUT / "part2.json").write_text(
        json.dumps(
            {
                "n_objects": N_OBJECTS,
                "stats": st,
                "cutoff_95": cut,
                "identification": [{k: v for k, v in r.items() if k != "dist"} for r in rows],
                "accuracy": acc,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nГрафіки та результати -> {OUT}")


if __name__ == "__main__":
    main()
