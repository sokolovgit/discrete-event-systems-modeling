"""Генератори випадкових чисел і перевірка за критерієм згоди χ².

h  = (max − min) / k
χ² = Σ (nᵢ − n·pᵢ)² / (n·pᵢ)
df = k − 1 − r
"""

import numpy as np
from scipy import stats

BINS = 20
ALPHA = 0.05
MIN_COUNT = 5

A, C = 5**13, 2**31


def exponential(lam, n, rng):
    """Зворотне перетворення:  xᵢ = −(1/λ)·ln ξᵢ,  ξᵢ ~ U(0;1)."""
    return -np.log(1.0 - rng.random(n)) / lam


def mcg(n, a=A, c=C, seed=1):
    """Мультиплікативний конгруентний:  zᵢ₊₁ = a·zᵢ mod c,  xᵢ₊₁ = zᵢ₊₁ / c."""
    z, out = seed, np.empty(n)
    for i in range(n):
        z = (a * z) % c
        out[i] = z / c
    return out


def empirical_sample(data, n, rng):
    """Обернена емпірична функція розподілу:  x = F̂⁻¹(ξ)."""
    s = np.sort(data)
    return np.interp(rng.random(n), np.linspace(0, 1, len(s)), s)


def _merge_sparse(obs, exp):
    """Об'єднання сусідніх інтервалів до nᵢ ≥ 5."""
    obs, exp = list(obs), list(exp)
    while len(obs) > 2:
        i = next((i for i in range(len(obs)) if obs[i] < MIN_COUNT or exp[i] < MIN_COUNT), None)
        if i is None:
            break
        j = i + 1 if i + 1 < len(obs) else i - 1
        lo, hi = min(i, j), max(i, j)
        obs[lo] += obs[hi]
        exp[lo] += exp[hi]
        del obs[hi], exp[hi]
    return np.array(obs, float), np.array(exp, float)


def chi2_test(data, dist, n_params=0, bins=BINS, span=None):
    """Критерій згоди:  χ² = Σ (nᵢ − n·pᵢ)² / (n·pᵢ),  df = k − 1 − r."""
    lo, hi = span if span else (data.min(), data.max())
    counts, edges = np.histogram(data, bins=bins, range=(lo, hi))
    p = np.diff(dist.cdf(edges))
    p[0] += dist.cdf(edges[0])
    p[-1] += 1.0 - dist.cdf(edges[-1])
    obs, exp = _merge_sparse(counts, p * len(data))
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    df = len(obs) - 1 - n_params
    if df <= 0:
        return chi2, df, np.nan, np.nan, len(obs)
    return (
        chi2,
        df,
        float(stats.chi2.ppf(1 - ALPHA, df)),
        float(stats.chi2.sf(chi2, df)),
        len(obs),
    )


def serial_correlation(x):
    """Коефіцієнт кореляції між xᵢ та xᵢ₊₁."""
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])


def candidate_laws(d):
    """Закони таблиці 1.1 з параметрами, оціненими за моментами вибірки."""
    m, s = d.mean(), d.std()
    laws = {
        "нормальний": (stats.norm(m, s), 2),
        "експоненційний": (stats.expon(scale=m), 1),
        "рівномірний": (stats.uniform(m - s * np.sqrt(3), 2 * s * np.sqrt(3)), 2),
    }
    if m > 0:
        v = np.log1p((s / m) ** 2)
        laws["логнормальний"] = (stats.lognorm(np.sqrt(v), scale=np.exp(np.log(m) - v / 2)), 2)
        k = max(1, round((m / s) ** 2))
        laws["Ерланга"] = (stats.gamma(k, scale=m / k), 2)
        shape, _, scale = stats.weibull_min.fit(d, floc=0)
        laws["Вейбулла"] = (stats.weibull_min(shape, scale=scale), 2)
    lo, hi = d.min(), d.max()
    mode = 3 * m - lo - hi
    if lo <= mode <= hi:
        laws["трикутний"] = (stats.triang((mode - lo) / (hi - lo), loc=lo, scale=hi - lo), 3)
    return laws


def identify(d, bins=BINS):
    """Перевірка всіх законів, упорядкованих за спаданням p."""
    rows = []
    for name, (dist, k) in candidate_laws(d).items():
        chi2, df, crit, p, nb = chi2_test(d, dist, n_params=k, bins=bins)
        rows.append(
            {
                "law": name,
                "dist": dist,
                "n_params": k,
                "chi2": chi2,
                "df": df,
                "critical": crit,
                "p": p,
                "bins": nb,
                "passed": bool(chi2 < crit),
            }
        )
    return sorted(rows, key=lambda r: (r["passed"], r["p"]), reverse=True)


def describe(d):
    return {
        "n": len(d),
        "mean": float(d.mean()),
        "var": float(d.var()),
        "std": float(d.std()),
        "min": float(d.min()),
        "max": float(d.max()),
    }
