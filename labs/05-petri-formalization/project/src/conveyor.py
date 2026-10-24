"""Задача 1: мережа Петрі конвеєра з п'ятьма пристроями без місць очікування."""

from pnml import Net

DEVICES = 5
ARRIVAL = 0.25
SERVICE = 1.0
MOVE = 1.0
RETURN = 5.0
STEP = 240
X0 = 380
LINE = 300


def build(
    arrival: float = ARRIVAL, service: float = SERVICE, travel: float = MOVE, ret: float = RETURN
) -> Net:
    net = Net("conveyor")
    gen = net.place("генератор", 40, LINE, mark=1)
    arrive = net.transition("надходження", 140, LINE, delay=arrival)
    net.loop(gen, arrive)

    at = [net.place(f"біля пристрою {i}", X0 + STEP * (i - 1), LINE) for i in range(1, DEVICES + 1)]
    net.out(arrive, at[0])
    for i, here in enumerate(at, start=1):
        x = X0 + STEP * (i - 1)
        # обробка виграє конфлікт у переїзду, тож деталь іде далі лише коли пристрій зайнятий
        serve = net.transition(
            f"обробка {i}", x + 40, LINE + 150, delay=service, dist="exp", priority=1
        )
        free = net.place(f"пристрій {i} вільний", x - 80, LINE + 180, mark=1)
        done = net.place(f"оброблено {i}", x + 170, LINE + 275)
        net.inp(here, serve)
        net.loop(free, serve)
        net.out(serve, done)
        if i < DEVICES:
            move = net.transition(f"переїзд {i}→{i + 1}", x + STEP / 2, LINE, delay=travel)
            net.inp(here, move)
            net.out(move, at[i])

    back = net.transition("переїзд до 1-го", X0 + STEP * (DEVICES - 1) + 200, LINE - 150, delay=ret)
    returned = net.place("повернута деталь", X0 + 40, LINE - 150)
    to_belt = net.transition("на стрічку", X0 - 140, LINE - 90)
    net.inp(at[-1], back)
    net.out(back, returned)
    net.inp(returned, to_belt)
    net.out(to_belt, at[0])
    return net
