"""Задача 3: мережа Петрі двох мікроавтобусів між двома кінцевими пунктами."""

from pnml import Net

WIDTH = 1760
ROW = 360
ARRIVAL = (0.5, 0.2)
ROUTE = {"A": (20.0, 5.0), "B": (30.0, 5.0)}
UNLOAD = (5.0, 1.0)
QUEUE_MAX = 30
START = {"A": 1, "B": 2}


def build(n: int) -> Net:
    net = Net(f"minibuses_n{n}")

    def at(city: int, x: float, y: float) -> tuple[float, float]:
        # пункт 2 – дзеркало пункту 1
        return (x + 60 if city == 1 else WIDTH - 60 - x, y)

    def ring(city: int, bus: str, x: float, y: float) -> tuple[float, float]:
        # автобус – кільце: верхній бік – рейс 1→2, нижній – 2→1, тож пункт 2 –
        # поворот пункту 1 на 180°; кільце B – дзеркало кільця A відносно ряду пасажирів
        x, y = at(city, x, y)[0], y if city == 1 else ROW - y
        return x, 2 * ROW - y if bus == "B" else y

    queue = {}
    for c in (1, 2):
        gen = net.place(f"генератор {c}", *at(c, 40, ROW), mark=1)
        arrive = net.transition(
            f"надходження {c}", *at(c, 120, ROW), delay=ARRIVAL[0], dev=ARRIVAL[1], dist="unif"
        )
        passenger = net.place(f"пасажир {c}", *at(c, 200, ROW))
        join = net.transition(f"стати в чергу {c}", *at(c, 280, ROW))
        queue[c] = net.place(f"черга {c}", *at(c, 370, ROW))
        leave = net.transition(f"піти на інший маршрут {c}", *at(c, 280, 230), priority=1)
        lost = net.place(f"втрачені пасажири {c}", *at(c, 160, 130))
        net.loop(gen, arrive)
        net.out(arrive, passenger)
        net.inp(passenger, join)
        net.out(join, queue[c])
        net.inp(passenger, leave)
        net.inp(queue[c], leave, QUEUE_MAX, info=True)
        net.out(leave, lost)

    for bus, (route, route_dev) in ROUTE.items():
        carried = net.place(
            f"перевезено {bus}", WIDTH / 2 + 160, ROW / 2 if bus == "A" else ROW * 3 / 2
        )
        seats, inside, arrived, depart, unload = {}, {}, {}, {}, {}
        for c in (1, 2):
            seats[c] = net.place(
                f"вільні місця {bus} {c}", *ring(c, bus, 560, 300), mark=n if START[bus] == c else 0
            )
            board = net.transition(
                f"посадка в {bus} {c}", *ring(c, bus, 480, 180), priority=1 if bus == "A" else 0
            )
            inside[c] = net.place(f"у салоні {bus} {c}", *ring(c, bus, 560, 60))
            depart[c] = net.transition(
                f"переїзд {bus} {c}→{3 - c}",
                *ring(c, bus, WIDTH / 2 - 60, 60),
                delay=route,
                dev=route_dev,
                dist="unif",
            )
            arrived[c] = net.place(f"прибув {bus} {c}", *ring(c, bus, 720, 300))
            unload[c] = net.transition(
                f"висадка {bus} {c}",
                *ring(c, bus, 640, 300),
                delay=UNLOAD[0],
                dev=UNLOAD[1],
                dist="unif",
            )
            net.inp(queue[c], board)
            net.inp(seats[c], board)
            net.out(board, inside[c])
            net.inp(inside[c], depart[c], n)
            net.out(depart[c], carried, n)
        for c in (1, 2):
            net.out(depart[c], arrived[3 - c])
            net.inp(arrived[c], unload[c])
            net.out(unload[c], seats[c], n)
    return net
