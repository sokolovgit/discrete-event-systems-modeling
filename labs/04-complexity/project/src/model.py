"""Цикл імітації за принципом найближчої події."""

from collections import Counter
from collections.abc import Callable

from elements import INF, Create, Element, Process


class Model:
    def __init__(
        self,
        elements: list[Element],
        on_event: Callable[["Model"], None] | None = None,
    ):
        self.elements = elements
        self.on_event = on_event
        self.processes = [e for e in elements if isinstance(e, Process)]
        self.tcurr = 0.0
        self.mean_in_system = 0.0
        self.counters = Counter()
        self.events = 0

    def simulate(self, time: float) -> dict:
        tcurr = 0.0
        for e in self.elements:
            e.tcurr = tcurr
        while tcurr < time:
            tnext = min(e.tnext for e in self.elements)
            if tnext == INF:
                break
            tnext = min(tnext, time)
            # Статистика за інтервал – ДО просування часу, інакше delta = 0.
            for e in self.elements:
                e.do_statistics(tnext - tcurr)
            self.mean_in_system += self._in_system() * (tnext - tcurr)
            tcurr = self.tcurr = tnext
            for e in self.elements:
                e.tcurr = tcurr
            while event := next((e for e in self.elements if e.tnext == tcurr), None):
                event.out_act()
                self.events += 1
            if self.on_event:
                self.on_event(self)
        self.tcurr = tcurr
        return self.results()

    def _in_system(self) -> int:
        return sum(len(p.queue) + p.state for p in self.processes)

    def results(self) -> dict:
        t = self.tcurr
        return {
            "time": t,
            "created": sum(e.quantity for e in self.elements if isinstance(e, Create)),
            "failed": sum(p.failure for p in self.processes),
            "mean_in_system": self.mean_in_system / t,
            "counters": dict(self.counters),
            "events": self.events,
            "elements": {e.name: e.result(t) for e in self.elements},
        }
