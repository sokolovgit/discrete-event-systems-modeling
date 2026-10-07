"""Мережі з N СМО: послідовний ланцюжок і паралельні гілки."""

import funrand
from elements import Create, Dispose, Process
from model import Model

ARRIVAL = 1.0
SERVICE = 0.5


def chain(n: int) -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(ARRIVAL))
    stations = [Process(f"СМО{i}", lambda job: funrand.exp(SERVICE)) for i in range(1, n + 1)]
    out = Dispose("Вихід")
    arrivals.set_next(stations[0])
    for current, following in zip(stations, [*stations[1:], out], strict=True):
        current.set_next(following)
    return Model([arrivals, *stations, out])


def parallel(n: int) -> Model:
    arrivals = Create("Надходження", lambda job: funrand.exp(ARRIVAL))
    stations = [Process(f"СМО{i}", lambda job: funrand.exp(SERVICE)) for i in range(1, n + 1)]
    out = Dispose("Вихід")
    arrivals.set_routes([(s, 1 / n) for s in stations])
    for s in stations:
        s.set_next(out)
    return Model([arrivals, *stations, out])
