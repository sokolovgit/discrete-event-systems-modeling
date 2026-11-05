"""Перевірка мережі розділу 2 незалежними засобами, без опори на практикуми.

1. Ту саму PNML проганяє рушій PetriObjModelPaint (Стеценко) — середні маркування, і з них
   Q, U_i, K, B_i, R та W за формулою Літтла.
2. Ті самі конфігурації проганяє пряма подієва модель conveyor_des.py (не мережа Петрі).
3. Граничний випадок λ → 0: усе обробляє перший пристрій, W → t_об, R → 0.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from conveyor_des import run as des_run
from conveyor_net import build

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "check"
JAR = os.environ.get(
    "PETRIOBJ_JAR",
    str(Path.home() / "sdk/petriobjmodelpaint/petri-swing-ui-2.3.0-macos/petri-swing-ui-macos.jar"),
)

CASES = [
    ("база", 5, [0] * 5, 4.0, 1.0),
    ("буфери по 1", 5, [1] * 5, 4.0, 1.0),
    ("10 перед 5-м", 5, [0, 0, 0, 0, 10], 4.0, 1.0),
    ("n = 6", 6, [0] * 6, 4.0, 1.0),
    ("λ = 0,2", 5, [0] * 5, 0.2, 1.0),
]
T = 60000.0
REPS = 3


def petriobj(path: Path) -> list[dict]:
    res = subprocess.run(
        [
            "java",
            "-cp",
            JAR,
            str(ROOT / "petriobj" / "src" / "PetriRun.java"),
            str(T),
            str(REPS),
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)[str(path)]


def metrics(run: dict, n: int, lam: float) -> dict:
    p, t = run["p"], run["t"]
    done = sum(p[f"N{i}"][1] for i in range(1, n + 1))
    in_system = (
        p["A0"][0]
        + sum(p[f"A{i}"][0] + p[f"B{i}"][0] for i in range(1, n + 1))
        + sum(v[0] for k, v in t.items() if k.startswith(("Обробка", "Переїзд", "Повернення")))
    )
    q = done / T
    return {
        "Q": q,
        "W": in_system / q,
        "R": p["R"][1] / done,
        "K": n - sum(p[f"F{i}"][0] for i in range(1, n + 1)),
        "U1": 1 - p["F1"][0],
        "B": sum(p[f"B{i}"][0] for i in range(1, n + 1)),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, n, b, lam, t_ob in CASES:
        path = OUT / f"{name.replace(' ', '_').replace(',', '')}.pnml"
        build(n, b, lam, t_ob).write(path)
        runs = [metrics(r, n, lam) for r in petriobj(path)]
        po = {k: sum(r[k] for r in runs) / len(runs) for k in runs[0]}
        d = des_run(lam, t_ob, n=n, b=b, T=T, warm=T / 10, seed=7)
        rows.append((name, po, d))
        print(
            f"{name:14} PetriObj: Q={po['Q']:.3f} W={po['W']:.2f} R={po['R']:.3f} "
            f"K={po['K']:.3f} U1={po['U1']:.3f} | DES: Q={d['Q']:.3f} W={d['W']:.2f} "
            f"R={d['R']:.3f} K={d['K']:.3f}",
            flush=True,
        )
    (OUT / "check.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
