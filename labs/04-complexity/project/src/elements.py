"""Елементи мережі масового обслуговування: Job, Create, Process, Dispose."""

import math
from collections import Counter, deque
from collections.abc import Callable
from dataclasses import dataclass

import funrand

INF = math.inf


@dataclass
class Job:
    t_enter: float
    type: int = 1
    origin: int = 1  # тип при надходженні


Delay = Callable[[Job], float]
Router = Callable[[Job], "Element | None"]


class Element:
    def __init__(self, name: str):
        self.name = name
        self.tnext = INF
        self.tcurr = 0.0
        self.quantity = 0
        self.router: Router = lambda job: None
        self.routed = Counter()

    def set_next(self, element: "Element") -> None:
        self.router = lambda job: element

    def set_routes(self, routes: list[tuple["Element | None", float]]) -> None:
        # Залишок до 1 – вихід з мережі.
        targets = [e for e, _ in routes]
        probs = [p for _, p in routes]
        if sum(probs) > 1 + 1e-9:
            raise ValueError(f"{self.name}: сума ймовірностей {sum(probs)} > 1")
        if 1 - sum(probs) > 1e-12:
            targets.append(None)
            probs.append(1 - sum(probs))
        self.router = lambda job: funrand.choice(targets, probs)

    def set_priority(self, targets: list["Process"]) -> None:
        # Якщо всі заблоковані, вимога йде в першу і там отримує відмову.
        self.router = lambda job: next((t for t in targets if t.can_accept()), targets[0])

    def pass_on(self, job: Job) -> None:
        nxt = self.router(job)
        self.routed[nxt.name if nxt else "вихід"] += 1
        if nxt is not None:
            nxt.in_act(job)

    def in_act(self, job: Job) -> None:
        pass

    def out_act(self) -> None:
        self.quantity += 1

    def do_statistics(self, delta: float) -> None:
        pass

    def result(self, time: float) -> dict:
        return {"name": self.name, "quantity": self.quantity}


class Create(Element):
    def __init__(
        self,
        name: str,
        delay: Delay,
        *,
        first: float = 0.0,
        new_job: Callable[[float], Job] = Job,
    ):
        super().__init__(name)
        self.delay = delay
        self.new_job = new_job
        self.tnext = first

    def out_act(self) -> None:
        super().out_act()
        job = self.new_job(self.tcurr)
        self.tnext = self.tcurr + self.delay(job)
        self.pass_on(job)


class Process(Element):
    def __init__(
        self,
        name: str,
        delay: Delay,
        *,
        channels: int | None = 1,
        max_queue: float = INF,
        lifo: bool = False,
        priority: Callable[[Job], float] | None = None,
    ):
        super().__init__(name)
        self.delay = delay
        self.channels = channels
        self.max_queue = max_queue
        self.lifo = lifo
        self.priority = priority
        n = channels or 0
        self.busy_until: list[float] = [INF] * n
        self.jobs: list[Job | None] = [None] * n
        self.queue: deque[Job] = deque()
        self.arrivals = 0
        self.failure = 0
        self.mean_queue = 0.0
        self.busy_time = 0.0
        self.last_arrival: float | None = None
        self.interarrival_sum = 0.0

    @property
    def state(self) -> int:
        return sum(job is not None for job in self.jobs)

    def can_accept(self) -> bool:
        return (
            self.channels is None or self.state < self.channels or len(self.queue) < self.max_queue
        )

    def _start(self, job: Job) -> None:
        free = next((i for i, j in enumerate(self.jobs) if j is None), None)
        if free is None:
            self.jobs.append(None)
            self.busy_until.append(INF)
            free = len(self.jobs) - 1
        self.jobs[free] = job
        self.busy_until[free] = self.tcurr + self.delay(job)

    def _take(self) -> Job:
        key = self.priority
        if key is not None:
            best = min(range(len(self.queue)), key=lambda i: key(self.queue[i]))
            job = self.queue[best]
            del self.queue[best]
            return job
        return self.queue.pop() if self.lifo else self.queue.popleft()

    def _refresh(self) -> None:
        self.tnext = min(self.busy_until, default=INF)

    def preload(self, busy: list[tuple[Job, float]], queue: list[Job]) -> None:
        for i, (job, t_end) in enumerate(busy):
            self.jobs[i] = job
            self.busy_until[i] = t_end
        self.queue.extend(queue)
        self._refresh()

    def in_act(self, job: Job) -> None:
        self.arrivals += 1
        if self.last_arrival is not None:
            self.interarrival_sum += self.tcurr - self.last_arrival
        self.last_arrival = self.tcurr
        if self.channels is None or self.state < self.channels:
            self._start(job)
        elif len(self.queue) < self.max_queue:
            self.queue.append(job)
        else:
            self.failure += 1
        self._refresh()

    def out_act(self) -> None:
        done = []
        for i, t in enumerate(self.busy_until):
            if t == self.tcurr:
                super().out_act()
                job = self.jobs[i]
                assert job is not None
                done.append(job)
                self.jobs[i] = None
                self.busy_until[i] = INF
                if self.queue:
                    self._start(self._take())
        self._refresh()
        # Далі – лише після звільнення каналів: маршрут може вести назад у цю ж СМО.
        for job in done:
            self.pass_on(job)

    def do_statistics(self, delta: float) -> None:
        self.mean_queue += len(self.queue) * delta
        self.busy_time += self.state * delta

    def result(self, time: float) -> dict:
        intervals = self.arrivals - 1
        return {
            "name": self.name,
            "arrivals": self.arrivals,
            "served": self.quantity,
            "failure": self.failure,
            "p_failure": self.failure / self.arrivals if self.arrivals else 0.0,
            "mean_queue": self.mean_queue / time,
            "mean_load": self.busy_time / time,
            "mean_interarrival": self.interarrival_sum / intervals if intervals > 0 else 0.0,
            "routed": dict(self.routed),
        }


class Dispose(Element):
    def __init__(self, name: str):
        super().__init__(name)
        self.times: dict[int, list[float]] = {}
        self.exits: list[float] = []

    def in_act(self, job: Job) -> None:
        self.quantity += 1
        self.times.setdefault(job.origin, []).append(self.tcurr - job.t_enter)
        self.exits.append(self.tcurr)

    def result(self, time: float) -> dict:
        all_times = [t for ts in self.times.values() for t in ts]
        gaps = len(self.exits) - 1
        return {
            "name": self.name,
            "quantity": self.quantity,
            "mean_time": sum(all_times) / len(all_times) if all_times else 0.0,
            "mean_time_by_type": {k: sum(v) / len(v) for k, v in sorted(self.times.items())},
            "mean_exit_interval": (self.exits[-1] - self.exits[0]) / gaps if gaps > 0 else 0.0,
        }
