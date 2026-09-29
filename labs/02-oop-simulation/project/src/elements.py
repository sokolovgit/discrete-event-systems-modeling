"""Елементи моделі: Element, Create, Process, Dispose — аналог класів методички (§2.3).

Розширення порівняно з Java-лістингом, кожне зворотно сумісне:
  - Process.channels — кілька ідентичних пристроїв (завдання 5);
  - Element.set_routes — вихід у кілька блоків за ймовірностями, з поверненням
    у попередні (завдання 6);
  - Process рахує завантаження (завдання 2) і ймовірність відмови від усіх
    вимог, що надійшли, а не від обслугованих, як у методичці.
"""

import math
from collections import Counter
from collections.abc import Iterable

import funrand

INF = math.inf


class Element:
    _next_id = 0

    def __init__(
        self,
        name: str,
        delay_mean: float = 1.0,
        delay_dev: float = 0.0,
        distribution: str = "exp",
        delays: Iterable[float] | None = None,
    ):
        self.id = Element._next_id
        Element._next_id += 1
        self.name = name
        self.delay_mean = delay_mean
        self.delay_dev = delay_dev
        self.distribution = distribution
        # Задана наперед послідовність затримок — для покрокової траси.
        self._delays = iter(delays) if delays is not None else None
        self.tnext = INF
        self.tcurr = 0.0
        self.quantity = 0
        self.routes: list[tuple[Element | None, float]] = []
        self.routed = Counter()

    def set_next(self, element: "Element") -> None:
        self.routes = [(element, 1.0)]

    def set_routes(self, routes: list[tuple["Element", float]]) -> None:
        """Маршрути за ймовірностями; залишок до 1 — вихід з моделі."""
        total = sum(p for _, p in routes)
        if total > 1 + 1e-9:
            raise ValueError(f"{self.name}: сума ймовірностей {total} > 1")
        self.routes = list(routes)
        if 1 - total > 1e-12:
            self.routes.append((None, 1 - total))

    def next_element(self) -> "Element | None":
        if not self.routes:
            return None
        if len(self.routes) == 1:
            return self.routes[0][0]
        u = funrand.unif(0.0, 1.0)
        acc = 0.0
        for element, p in self.routes:
            acc += p
            if u < acc:
                return element
        return self.routes[-1][0]

    def pass_on(self) -> None:
        nxt = self.next_element()
        self.routed[nxt.name if nxt else "вихід"] += 1
        if nxt is not None:
            nxt.in_act()

    def get_delay(self) -> float:
        if self._delays is not None:
            return next(self._delays, INF)
        match self.distribution:
            case "exp":
                return funrand.exp(self.delay_mean)
            case "unif":
                # Межі інтервалу, а не середнє й відхилення — див. kb/source-errors.md.
                return funrand.unif(
                    self.delay_mean - self.delay_dev, self.delay_mean + self.delay_dev
                )
            case "norm":
                return funrand.norm(self.delay_mean, self.delay_dev)
            case "const":
                return self.delay_mean
        raise ValueError(f"невідомий закон {self.distribution!r}")

    def in_act(self) -> None:
        pass

    def out_act(self) -> None:
        self.quantity += 1

    def do_statistics(self, delta: float) -> None:
        pass

    def result(self, time: float) -> dict:
        return {"name": self.name, "quantity": self.quantity}


class Create(Element):
    """Джерело вимог. Перша вимога — у момент 0, як у методичці."""

    def __init__(self, name: str, delay_mean: float = 1.0, **kwargs):
        super().__init__(name, delay_mean, **kwargs)
        self.tnext = 0.0

    def out_act(self) -> None:
        super().out_act()
        self.tnext = self.tcurr + self.get_delay()
        self.pass_on()


class Process(Element):
    """Пристрій обслуговування з чергою.

    channels > 1 — кілька ідентичних пристроїв: у кожного свій момент
    звільнення, а tnext елемента — найближчий з них. Так зберігається контракт
    циклу імітації «один елемент — одна найближча подія».
    """

    def __init__(
        self,
        name: str,
        delay_mean: float = 1.0,
        *,
        channels: int = 1,
        max_queue: float = INF,
        **kwargs,
    ):
        super().__init__(name, delay_mean, **kwargs)
        self.channels = channels
        self.max_queue = max_queue
        self.busy_until = [INF] * channels
        self.queue = 0
        self.arrivals = 0
        self.failure = 0
        self.mean_queue = 0.0
        self.busy_time = 0.0

    @property
    def state(self) -> int:
        """Кількість зайнятих пристроїв; для одного каналу — 0 або 1, як у методичці."""
        return sum(t < INF for t in self.busy_until)

    def _refresh(self) -> None:
        self.tnext = min(self.busy_until)

    def in_act(self) -> None:
        self.arrivals += 1
        free = next((i for i, t in enumerate(self.busy_until) if t == INF), None)
        if free is not None:
            self.busy_until[free] = self.tcurr + self.get_delay()
        elif self.queue < self.max_queue:
            self.queue += 1
        else:
            self.failure += 1
        self._refresh()

    def out_act(self) -> None:
        done = 0
        for i, t in enumerate(self.busy_until):
            if t == self.tcurr:
                super().out_act()
                done += 1
                self.busy_until[i] = INF
                if self.queue > 0:
                    self.queue -= 1
                    self.busy_until[i] = self.tcurr + self.get_delay()
        self._refresh()
        # Передаємо вимоги далі вже після звільнення: маршрут може вести назад у цей же блок.
        for _ in range(done):
            self.pass_on()

    def do_statistics(self, delta: float) -> None:
        self.mean_queue += self.queue * delta
        self.busy_time += self.state * delta

    def result(self, time: float) -> dict:
        load = self.busy_time / time
        return {
            "name": self.name,
            "arrivals": self.arrivals,
            "served": self.quantity,
            "failure": self.failure,
            "p_failure": self.failure / self.arrivals if self.arrivals else 0.0,
            # Помилка методички: failure / quantity — від обслугованих, а не від усіх, що надійшли.
            "p_failure_manual": self.failure / self.quantity if self.quantity else 0.0,
            "mean_queue": self.mean_queue / time,
            "mean_load": load,
            "utilization": load / self.channels,
            "in_queue": self.queue,
            "in_service": self.state,
            "routed": dict(self.routed),
        }


class Dispose(Element):
    """Вихід з моделі. Лише рахує вимоги, що завершили маршрут."""

    def in_act(self) -> None:
        self.quantity += 1
