"""Задача 2: мережа Петрі роботизованої виробничої системи, два варіанти закріплення роботів."""

from dataclasses import dataclass

from pnml import Net, Place, Transition

ARRIVAL = 40.0
GRAB = (8.0, 1.0)
SLOTS = 3
MACHINE1 = (60.0, 10.0)
MACHINE2 = 100.0
POSITION = {"П": 0, "В1": 6, "В2": 13, "С": 18}
ROUTES = [("П", "В1"), ("В1", "В2"), ("В2", "С")]
# у варіанті 2 вільний робот чекає там, де поклав деталь
PARKING = ["В1", "В2", "С"]

STEP = 118
ROW_A, ROW_B = 260, 700


def distance(a: str, b: str) -> float:
    return float(abs(POSITION[a] - POSITION[b]))


@dataclass
class Leg:
    """Один шлях: деталь чекає робота → [роботи] → робот везе деталь → деталь на місці."""

    k: int
    src: str
    dst: str
    waiting: Place
    loaded: Place
    carry: Transition
    take: Place | None
    give: Place | None
    xs: list[float]
    y: float


def build(variant: int) -> Net:
    net = Net(f"robots_v{variant}")
    if variant == 1:
        own_robots(net, skeleton(net, ordered=False, robot_cols=1))
    else:
        shared_robots(net, skeleton(net, ordered=True, robot_cols=2))
    for e in [*net.places, *net.transitions]:
        if e.name in LAYOUT[variant]:
            e.x, e.y = LAYOUT[variant][e.name]
    return net


def skeleton(net: Net, ordered: bool, robot_cols: int) -> list[Leg]:
    """Шлях деталі, спільний для обох варіантів; роботи додаються окремо.

    ordered – місце на верстаті бронює окрема заявка, щойно деталь готова (варіант 2);
    інакше його займає сам робот у момент захоплення (варіант 1).
    robot_cols – скільки позицій ряду лишити для переходів і позицій роботів.
    """
    o = 2 if ordered else 0
    leg_cols = o + robot_cols + 2
    # змійка: ряд A зліва направо до верстата 1, ряд B справа наліво до складу
    na = 3 + leg_cols + 3
    nb = leg_cols + 3 + (robot_cols + 2) + 1
    xa = [60.0 + STEP * i for i in range(na)]
    xb = [60.0 + STEP * (nb - 1 - i) for i in range(nb)]
    gen = net.place("генератор деталей", xa[0], ROW_A, mark=1)
    arrive = net.transition("надходження", xa[1], ROW_A, delay=ARRIVAL, dist="exp")
    queue = net.place("деталі в П", xa[2], ROW_A)
    net.loop(gen, arrive)
    net.out(arrive, queue)

    # місце на верстаті займається до переміщення деталі на нього і звільняється,
    # коли наступний робот деталь з верстата забрав
    slots1 = net.place("вільні місця В1", 0, 0, mark=SLOTS)
    slots2 = net.place("вільні місця В2", 0, 0, mark=SLOTS)

    i = 3 + leg_cols
    on1 = net.place("деталь на В1", xa[i], ROW_A)
    work1 = net.transition(
        "обробка В1", xa[i + 1], ROW_A, delay=MACHINE1[0], dev=MACHINE1[1], dist="norm"
    )
    done1 = net.place("оброблена на В1", xa[i + 2], ROW_A)
    on2 = net.place("деталь на В2", xb[leg_cols], ROW_B)
    work2 = net.transition("обробка В2", xb[leg_cols + 1], ROW_B, delay=MACHINE2, dist="exp")
    done2 = net.place("оброблена на В2", xb[leg_cols + 2], ROW_B)
    store = net.place("склад", xb[nb - 1], ROW_B)
    for on, work, done in ((on1, work1, done1), (on2, work2, done2)):
        net.inp(on, work)
        net.out(work, done)

    plan = [
        (queue, slots1, None, on1, xa[3 : 3 + leg_cols], ROW_A),
        (done1, slots2, slots1, on2, xb[0:leg_cols], ROW_B),
        (done2, None, slots2, store, xb[leg_cols + 3 : nb - 1], ROW_B),
    ]
    legs = []
    for k, ((src, dst), (part, take, give, target, xs, y)) in enumerate(
        zip(ROUTES, plan, strict=True), start=1
    ):
        if ordered and take is not None:
            order = net.transition(f"заявка {src}", xs[0], y)
            waiting = net.place(f"чекає робота {src}", xs[1], y)
            net.inp(part, order)
            net.inp(take, order)
            net.out(order, waiting)
            xs = xs[2:]
        else:
            waiting = part
            if ordered:
                xs = xs[: robot_cols + 2]
        loaded = net.place(f"робот везе {src}→{dst}", xs[robot_cols], y)
        # переїзд сталої тривалості разом із вивільненням 8±1 – рівномірний на зсунутому відрізку
        carry = net.transition(
            f"доставка {src}→{dst}",
            xs[robot_cols + 1],
            y,
            delay=distance(src, dst) + GRAB[0],
            dev=GRAB[1],
            dist="unif",
        )
        net.inp(loaded, carry)
        net.out(carry, target)
        take_now = None if ordered else take
        legs.append(Leg(k, src, dst, waiting, loaded, carry, take_now, give, xs[:robot_cols], y))
    return legs


def grab(net: Net, leg: Leg, robot: Place, x: float) -> Transition:
    t = net.transition(f"захоплення {leg.k}", x, leg.y, delay=GRAB[0], dev=GRAB[1], dist="unif")
    net.inp(robot, t)
    net.out(t, leg.loaded)
    if leg.give is not None:
        net.out(t, leg.give)
    return t


def own_robots(net: Net, legs: list[Leg]) -> None:
    """Варіант 1: у кожного шляху свій робот, після доставки він одразу повертається."""
    for leg in legs:
        top = leg.y == ROW_A
        lane = leg.y - 170 if top else leg.y + 170
        side = 1 if top else -1
        free = net.place(f"робот {leg.k} вільний", leg.xs[0] - 60 * side, lane, mark=1)
        t = grab(net, leg, free, leg.xs[0])
        net.inp(leg.waiting, t)
        if leg.take is not None:
            net.inp(leg.take, t)
        back = net.place(f"робот {leg.k} повертається", leg.carry.x + 60 * side, lane)
        idle = net.transition(
            f"холостий хід {leg.dst}→{leg.src}",
            (leg.xs[0] + leg.carry.x) / 2,
            lane,
            delay=distance(leg.src, leg.dst),
        )
        net.out(leg.carry, back)
        net.inp(back, idle)
        net.out(idle, free)


def shared_robots(net: Net, legs: list[Leg]) -> None:
    """Варіант 2: будь-який вільний робот на будь-якому шляху, викликається найближчий."""
    parked = {}
    coming = {}
    for leg in legs:
        parked[leg.dst] = net.place(f"вільний робот біля {leg.dst}", 0, 0, mark=1)
        net.out(leg.carry, parked[leg.dst])
        coming[leg.k] = net.place(f"робот їде до {leg.src}", leg.xs[0], leg.y)
        grab(net, leg, coming[leg.k], leg.xs[1])
    for leg in legs:
        for where in PARKING:
            d = distance(where, leg.src)
            # чим ближчий вільний робот, тим вищий пріоритет його виклику
            call = net.transition(
                f"виклик з {where} до {leg.src}",
                leg.xs[0] - STEP / 2,
                leg.y,
                delay=d,
                priority=int(100 - d),
            )
            net.inp(leg.waiting, call)
            net.inp(parked[where], call)
            net.out(call, coming[leg.k])


LAYOUT: dict[int, dict[str, tuple[float, float]]] = {
    1: {"вільні місця В1": (1000, 520), "вільні місця В2": (640, 420)},
    # розкладку варіанта 2 підібрано відпалом: кожна заявка з'єднана з кожною стоянкою (K3,3),
    # тож без перетинів дуг цю мережу не намалювати
    2: {
        "виклик з В1 до В1": (1366, 550),
        "виклик з В1 до В2": (610, 560),
        "виклик з В1 до П": (604, 350),
        "виклик з В2 до В1": (1316, 640),
        "виклик з В2 до В2": (720, 540),
        "виклик з В2 до П": (492, 420),
        "виклик з С до В1": (1440, 470),
        "виклик з С до В2": (540, 670),
        "виклик з С до П": (280, 470),
        "вільний робот біля В1": (920, 430),
        "вільний робот біля В2": (860, 600),
        "вільний робот біля С": (120, 580),
        "вільні місця В1": (920, 330),
        "вільні місця В2": (1000, 880),
        "робот їде до В1": (1216, 570),
        "робот їде до В2": (430, 580),
        "робот їде до П": (712, 430),
    },
}
