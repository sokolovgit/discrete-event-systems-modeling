"""Запуск PNML-мереж рушієм PetriObjModelPaint (Java) і збір статистики позицій."""

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

JAR = Path(
    os.environ.get(
        "PETRIOBJ_JAR",
        Path.home() / "sdk/petriobjmodelpaint/petri-swing-ui-2.3.0-macos/petri-swing-ui-macos.jar",
    )
)
RUNNER = Path(__file__).with_name("PetriRun.java")
# пріоритет дописано до підпису переходу (pnml.label), у статистиці він не потрібен
PRIORITY = re.compile(r" \(p=\d+\)$")


@dataclass
class Runs:
    """Статистика по прогонах, кожне значення – масив довжиною reps.

    mean/mark – середнє за часом і кінцеве маркування позицій;
    busy/active – середня за часом і кінцева кількість зайнятих каналів переходів.
    """

    mean: dict[str, np.ndarray]
    mark: dict[str, np.ndarray]
    busy: dict[str, np.ndarray]
    active: dict[str, np.ndarray]


def simulate(files: list[Path], time: float, reps: int) -> dict[Path, Runs]:
    cmd = ["java", "-Djava.awt.headless=true", "-cp", str(JAR), str(RUNNER), str(time), str(reps)]
    raw = json.loads(
        subprocess.run([*cmd, *map(str, files)], capture_output=True, text=True, check=True).stdout
    )

    def column(runs: list[dict], kind: str, i: int) -> dict[str, np.ndarray]:
        return {PRIORITY.sub("", n): np.array([r[kind][n][i] for r in runs]) for n in runs[0][kind]}

    return {
        f: Runs(
            column(raw[str(f)], "p", 0),
            column(raw[str(f)], "p", 1),
            column(raw[str(f)], "t", 0),
            column(raw[str(f)], "t", 1),
        )
        for f in files
    }


def ci95(x: np.ndarray) -> float:
    return float(1.96 * x.std(ddof=1) / np.sqrt(len(x)))
