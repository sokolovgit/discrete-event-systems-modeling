import math

import numpy as np
import pandas as pd
from conveyor import ConveyorParams, replications, run_all
from report.latex import macro, num, table

from experiments.experiments import (
    DURATION,
    RUNS,
    SEED,
    WARMUP,
    difference,
    duration,
    trajectories,
    transient,
    windowed,
)
from experiments.publish import GENERATED, OUT, _cached, _write

SOURCE = "experiments.proposals"

VARIANTS = {
    "Base": ConveyorParams(),
    "One": ConveyorParams(buffers=(0, 1, 1, 1, 7)),
    "Two": ConveyorParams.uniform(6),
    "Three": ConveyorParams(buffers=(0, 1, 1, 1, 2)),
    "Four": ConveyorParams(buffers=(0, 1, 1, 1, 1, 1)),
}
LOADS = {"A": 4.0, "B": 4.5}
PILOT_UNTIL = {"A": 60_000.0, "B": 150_000.0}
QUANTILE = 0.95
ORDINALS = {1: "першого", 2: "другого", 3: "третього", 4: "четвертого", 5: "п'ятого",
            6: "шостого"}  # fmt: skip
TITLES = {"Base": "Базовий", "One": "П1", "Two": "П2", "Three": "П3", "Four": "П4"}


def _params(name: str, load: str) -> ConveyorParams:
    return ConveyorParams(buffers=VARIANTS[name].buffers, lam=LOADS[load])


def conditions() -> pd.DataFrame:
    traj = pd.concat(
        trajectories({f"{v} {load}": _params(v, load) for v in VARIANTS}, PILOT_UNTIL[load])
        for load in LOADS
    )
    rows = []
    for name in traj.config.unique():
        t = traj[traj.config == name]
        variant, load = name.split()
        rows.append({"variant": variant, "load": load, "T": duration(t, "W"),
                     "warm": transient(windowed(t, "W"))})  # fmt: skip
    return pd.DataFrame(rows)


def settings(cond: pd.DataFrame, load: str) -> tuple[float, float]:
    c = cond[cond.load == load]
    warmup = max(WARMUP, 2 * c.warm.max())
    observe = max(DURATION, math.ceil((c["T"].max() - warmup) / 1000) * 1000)
    return warmup, observe


def _series(name: str, load: str, warmup: float, observe: float) -> pd.DataFrame:
    params = _params(name, load)
    results = run_all(replications(params, runs=RUNS, warmup=warmup, duration=observe, seed=SEED,
                                   keep_sojourn=True))  # fmt: skip
    rows = []
    for k, r in enumerate(results):
        row = r.row()
        n = params.n
        rows.append({"variant": name, "load": load, "seed": SEED + k, "n": n,
                     "places": sum(params.buffers), "Q": row["throughput"],
                     "W": row["sojourn_mean"], "W95": float(np.quantile(r.sojourn, QUANTILE)),
                     "R": row["returns_mean"],
                     "U": max(row[f"utilization_{i}"] for i in range(1, n + 1)),
                     "U1": row["utilization_1"],
                     "Ulast": row[f"utilization_{n}"],
                     "Uarg": max(range(1, n + 1), key=lambda i: row[f"utilization_{i}"]),
                     "B": sum(row[f"queue_mean_{i}"] for i in range(1, n + 1))})  # fmt: skip
    return pd.DataFrame(rows)


def proposals(cond: pd.DataFrame) -> pd.DataFrame:
    return pd.concat(
        [_series(v, x, *settings(cond, x)) for x in LOADS for v in VARIANTS], ignore_index=True
    )


def _table(frame: pd.DataFrame) -> str:
    mean = frame.groupby(["load", "variant"]).mean(numeric_only=True)
    rows = []
    for load, lam in LOADS.items():
        lam_tex = macro(num(lam, 1))
        rows.append(
            [rf"\multicolumn{{{len(VARIANTS) + 1}}}{{|l|}}{{$\lambda = {lam_tex}$~дет./хв}}"]
        )
        for title, col, digits in (
            (r"Вихідний потік $Q$, дет./хв", "Q", 3),
            (r"Середній час перебування $\overline{W}$, хв", "W", 2),
            (r"Час, за який обробляється 95~\% деталей, хв", "W95", 1),
            (r"Середня кількість повернень деталі $\overline{R}$", "R", 3),
            ("Найбільше завантаження пристрою", "U", 3),
            (r"Середня кількість деталей у буферах, дет.", "B", 2),
        ):
            rows.append([title] + [num(mean.loc[(load, v), col], digits) for v in VARIANTS])
    return table(
        "|L{7.3cm}|L{2.0cm}|" + "L{1.45cm}|" * (len(VARIANTS) - 1),
        "Характеристики конвеєра за пробного запуску запропонованих змін",
        "tab:prop",
        ["Характеристика", *(TITLES[v] for v in VARIANTS)],
        rows,
        source=SOURCE,
    )


def _numbers(frame: pd.DataFrame) -> dict[str, str]:
    mean = frame.groupby(["load", "variant"]).mean(numeric_only=True)
    numbers = {"propQuantile": num(100 * QUANTILE, 0)}
    for load in LOADS:
        base = frame[(frame.load == load) & (frame.variant == "Base")].set_index("seed")
        for v in VARIANTS:
            m = mean.loc[(load, v)]
            key = f"{v}{load}"
            numbers |= {f"propW{key}": num(m.W, 2), f"propWq{key}": num(m.W95, 1),
                        f"propR{key}": num(m.R, 1), f"propU{key}": num(m.U, 3),
                        f"propUone{key}": num(m.U1, 3), f"propB{key}": num(m.B, 2)}  # fmt: skip
            devices = frame[(frame.load == load) & (frame.variant == v)].Uarg
            numbers[f"propUarg{key}"] = ORDINALS[int(devices.mode().iloc[0])]
            numbers[f"propUargShare{key}"] = num(
                100 * (devices == devices.mode().iloc[0]).mean(), 0
            )
            if v == "Base":
                continue
            other = frame[(frame.load == load) & (frame.variant == v)].set_index("seed")
            d, eps = difference(base.W, other.W)
            pct = 100 * d / mean.loc[(load, "Base")].W
            numbers |= {f"propGain{key}": num(d, 2), f"propGainEps{key}": num(eps, 2),
                        f"propGainPct{key}": num(pct, 0)}  # fmt: skip
    for v in ("One", "Two", "Three", "Four"):
        p = VARIANTS[v]
        numbers |= {f"propN{v}": str(p.n), f"propPlaces{v}": str(sum(p.buffers))}
    for load in LOADS:
        one = frame[(frame.load == load) & (frame.variant == "One")].set_index("seed")
        four = frame[(frame.load == load) & (frame.variant == "Four")].set_index("seed")
        d, eps = difference(one.W, four.W)
        numbers |= {f"propFourOverOne{load}": num(d, 2), f"propFourOverOneEps{load}": num(eps, 2),
                    f"propFourOverOnePct{load}": num(100 * d / one.W.mean(), 0)}  # fmt: skip
    for load in LOADS:
        eps = [
            difference(
                *(
                    frame[(frame.load == load) & (frame.variant == v)].set_index("seed").W
                    for v in ("Base", w)
                )
            )[1]
            for w in VARIANTS
            if w != "Base"
        ]
        numbers[f"propEpsMax{load}"] = num(math.ceil(max(eps) * 10) / 10, 1)
    numbers |= _context()
    two = frame[(frame.load == "A") & (frame.variant == "Two")]
    numbers["propUlastTwoA"] = num(two.Ulast.mean(), 2)
    numbers["propLamUp"] = num(100 * (LOADS["B"] / LOADS["A"] - 1), 1)
    return numbers


def _context() -> dict[str, str]:
    base = pd.read_csv(OUT / "base.csv")
    dev = pd.read_csv(OUT / "devices.csv").groupby(["n", "b"]).sojourn_mean.mean()
    return {"propBusyBase": num(base.busy_mean.mean(), 1),
            "propUlastBase": num(base.utilization_5.mean(), 3),
            "propUniformW": num(dev[(5, 1)], 2), "propSevenW": num(dev[(7, 0)], 2)}  # fmt: skip


def _conditions_numbers(cond: pd.DataFrame) -> dict[str, str]:
    numbers = {}
    for load in LOADS:
        warmup, observe = settings(cond, load)
        c = cond[cond.load == load]
        longest = c.loc[c.warm.idxmax()]
        who = " і ".join(TITLES[v] for v in c[c.warm == longest.warm].variant)
        numbers |= {f"propWarmup{load}": _int(warmup), f"propObserve{load}": _int(observe),
                    f"propRun{load}": _int(warmup + observe), f"propT{load}": _int(c["T"].max()),
                    f"propTrans{load}": _int(longest.warm),
                    f"propTransWho{load}": who}  # fmt: skip
    return numbers


def _int(x: float) -> str:
    return f"{int(x):,}".replace(",", r"\,") if x >= 10_000 else str(int(x))


def main() -> None:
    cond = _cached("prop-conditions", conditions)
    frame = _cached("proposals", lambda: proposals(cond))
    _write("prop-table", _table(frame))
    numbers = _numbers(frame) | _conditions_numbers(cond)
    (GENERATED / "prop-numbers.tex").write_text(
        "% Згенеровано experiments.proposals — не редагувати вручну.\n"
        + "".join(f"\\newcommand\\{k}{{{macro(v)}}}\n" for k, v in numbers.items())
    )
    print(numbers)


if __name__ == "__main__":
    main()
