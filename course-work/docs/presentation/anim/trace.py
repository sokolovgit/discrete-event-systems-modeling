"""Траєкторії деталей з рушія spn для анімації конвеєра на слайдах.

uv run --package b17-conveyor python anim/trace.py
"""

import argparse
import json
from pathlib import Path

from conveyor import ConveyorParams, ConveyorStats, build
from spn import Observer, Simulator, Transition

OUT = Path(__file__).resolve().parents[1] / "deck" / "conveyor-trace.js"


class Recorder(Observer):
    def __init__(self, model, stats: ConveyorStats, t0: float, t1: float) -> None:
        self.m, self.stats, self.t0, self.t1 = model, stats, t0, t1
        self.moves: list[list[float]] = []
        self.backs: list[list[float]] = []
        self.busy: list[list[float]] = []
        self.queue: list[list[float]] = []
        self.done: list[list[float]] = []
        self.w: list[list[float]] = []
        self._q: tuple[int, ...] = ()

    def _keep(self, tin: float, tout: float) -> bool:
        return tout > self.t0 and tin < self.t1

    def advance(self, t0: float, t1: float) -> None:
        q = tuple(p.count for p in self.m.queues)
        if q != self._q and t1 > self.t0 and t0 < self.t1:
            self.queue.append([round(max(t0, self.t0), 4), *q])
            self._q = q

    def entered(self, tr: Transition, t: float, moment: float) -> None:
        if not self._keep(t, moment):
            return
        if tr in self.m.moves:
            self.moves.append([self.m.moves.index(tr), round(t, 4), round(moment, 4)])
        elif tr is self.m.back:
            self.backs.append([round(t, 4), round(moment, 4)])
        elif tr in self.m.process:
            self.busy.append([self.m.process.index(tr), round(t, 4), round(moment, 4)])

    def exited(self, tr: Transition, t: float, moment: float) -> None:
        if tr in self.m.process:
            s = self.stats
            mean = s._w_sum / max(s._completed, 1)
            if self.t0 - 1 <= t <= self.t1:
                self.done.append([round(t, 4), self.m.process.index(tr)])
                self.w.append([round(t, 4), round(mean, 3)])


def lane(title: str, params: ConveyorParams, seed: int, t0: float, minutes: float) -> dict:
    m = build(params)
    stats = ConveyorStats(m, warmup=200.0)
    rec = Recorder(m, stats, t0, t0 + minutes)
    Simulator(m, seed=seed, observers=[stats, rec]).run(t0 + minutes)
    return {
        "title": title,
        "buffers": list(params.buffers),
        "tMove": params.t_move,
        "tRet": params.t_ret,
        "moves": rec.moves,
        "backs": rec.backs,
        "busy": rec.busy,
        "queue": rec.queue,
        "done": rec.done,
        "w": rec.w,
    }


class Journal(Observer):
    def __init__(self, model, start: float, limit: int) -> None:
        self.m, self.start, self.limit = model, start, limit
        self.index = {tr: k for k, tr in enumerate(model.transitions)}
        self.steps: list[list[float]] = []
        self.initial: dict | None = None

    def _snapshot(self) -> None:
        if self.initial is None:
            self.initial = {
                "marking": [p.count for p in self.m.places],
                "exits": [[round(e, 4) for e in sorted(tr.exits)] for tr in self.m.transitions],
            }

    def advance(self, t0: float, t1: float) -> None:
        if t1 >= self.start:
            self._snapshot()

    def _log(self, kind: int, tr: Transition, t: float, moment: float) -> None:
        if self.initial is not None and len(self.steps) < self.limit:
            self.steps.append([kind, self.index[tr], round(t, 4), round(moment, 4)])

    def exited(self, tr: Transition, t: float, moment: float) -> None:
        self._log(0, tr, t, moment)

    def entered(self, tr: Transition, t: float, moment: float) -> None:
        self._log(1, tr, t, moment)


def petri(seed: int, start: float, limit: int) -> dict:
    m = build(ConveyorParams())
    places = {p: k for k, p in enumerate(m.places)}
    j = Journal(m, start, limit)
    Simulator(m, seed=seed, observers=[j]).run(start + 60.0)
    return {
        "places": [p.name for p in m.places],
        "transitions": [
            {
                "name": tr.name,
                "priority": tr.priority,
                "in": [[places[p], w] for p, w in tr.inputs],
                "out": [[places[p], w] for p, w in tr.outputs],
            }
            for tr in m.transitions
        ],
        "start": start,
        **(j.initial or {}),
        "steps": j.steps,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--start", type=float, default=1000.0)
    ap.add_argument("--minutes", type=float, default=60.0)
    a = ap.parse_args()
    args = (a.seed, a.start, a.minutes)
    data = {
        "t0": a.start,
        "t1": a.start + a.minutes,
        "base": lane("Без буферів (базовий конвеєр)", ConveyorParams(), *args),
        "petri": petri(a.seed, a.start, 240),
        "buf1": lane(
            "Буфер на 1 деталь біля кожного пристрою", ConveyorParams.uniform(5, 1), *args
        ),
    }
    OUT.write_text("window.CONVEYOR_TRACE = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print(f"{OUT.name}: {OUT.stat().st_size / 1e3:.0f} КБ")


if __name__ == "__main__":
    main()
