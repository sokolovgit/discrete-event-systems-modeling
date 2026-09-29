"""Цикл імітації за принципом найближчої події — аналог класу Model методички."""

from elements import INF, Create, Dispose, Element, Process


class Model:
    def __init__(self, elements: list[Element], trace: bool = False):
        self.elements = elements
        self.trace = trace
        self.log: list[dict] = []
        self.tcurr = 0.0

    def simulate(self, time: float) -> dict:
        tcurr = 0.0
        for e in self.elements:
            e.tcurr = tcurr
        while tcurr < time:
            # 1. Найближча подія.
            tnext = min(e.tnext for e in self.elements)
            if tnext == INF:
                break
            event = next(e for e in self.elements if e.tnext == tnext)
            # 2. Статистика за інтервал — ДО просування часу, інакше delta = 0.
            for e in self.elements:
                e.do_statistics(tnext - tcurr)
            # 3. Просунути час.
            tcurr = tnext
            for e in self.elements:
                e.tcurr = tcurr
            # 4. Подія, а за нею 5 — одночасні події в інших елементах.
            event.out_act()
            for e in self.elements:
                if e.tnext == tcurr:
                    e.out_act()
            if self.trace:
                self.log.append(self._snapshot(tcurr, event))
        self.tcurr = tcurr
        return self.results()

    def _snapshot(self, t: float, event: Element) -> dict:
        return {
            "time": t,
            "event": event.name,
            "state": {
                e.name: {"queue": e.queue, "busy": e.state}
                for e in self.elements
                if isinstance(e, Process)
            },
        }

    def results(self) -> dict:
        t = self.tcurr
        created = sum(e.quantity for e in self.elements if isinstance(e, Create))
        processes = [e for e in self.elements if isinstance(e, Process)]
        left = sum(e.quantity for e in self.elements if isinstance(e, Dispose))
        # Вимоги, що вийшли без DISPOSE (маршрут «вихід»), рахуємо з лічильників маршрутів.
        exited = sum(e.routed.get("вихід", 0) for e in self.elements)
        return {
            "time": t,
            "created": created,
            "left": left + exited,
            "failed": sum(p.failure for p in processes),
            "in_system": sum(p.queue + p.state for p in processes),
            "elements": {e.name: e.result(t) for e in self.elements},
        }
