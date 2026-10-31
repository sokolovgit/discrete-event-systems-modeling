"""Задача 3: багатопотокова обробка запитів головним і допоміжним сервером зі спільною БД."""

from common import Net

ARRIVAL = 10.0
P_AUX = 0.3
QUEUE = 1000
DB = 20.0
CONNECTIONS = 4
# потоки, ядра і середній час обчислень, мс
SERVERS = {
    "main": {"threads": 8, "cores": 4, "compute": 40.0},
    "aux": {"threads": 4, "cores": 2, "compute": 50.0},
}
NAMES = {
    key: {
        "route": f"на {who}",
        "to": f"до {gen}",
        "enqueue": f"у чергу {gen}",
        "reject": f"відмова {gen}",
        "rejected": f"відмовлено {ins}",
        "slots": f"місця в черзі {gen}",
        "queue": f"черга {gen}",
        "take": f"потік {gen}",
        "threads": f"вільні потоки {gen}",
        "cpu_wait": f"очікує ядро {gen}",
        "cores": f"вільні ядра {gen}",
        "compute": f"обчислення {ins}",
        "db_wait": f"очікує БД {gen}",
        "write": f"запис у БД {gen}",
        "done": f"відповідь {gen}",
    }
    for key, who, gen, ins in (
        ("main", "головний", "головного", "головним"),
        ("aux", "допоміжний", "допоміжного", "допоміжним"),
    )
}
DB_POOL = "з'єднання БД"


# координати елементів на полотні редактора
ROW = ("route", "to", "enqueue", "queue", "take", "cpu_wait", "compute", "db_wait", "write", "done")
LAYOUT = {
    "gen": (20, 900),
    "arrive": (160, 900),
    "request": (300, 900),
    "pool": (2240, 620),
    "main": dict(zip(ROW, ((x, 900) for x in range(490, 2200, 180)), strict=True))
    | {"reject": (820, 760), "rejected": (960, 760), "slots": (560, 1080)}
    | {"threads": (800, 1150), "cores": (1760, 780)},
    "aux": dict(
        zip(
            ROW,
            ((x, 380) for x in (1020, 1180, 1380, 1560, 1740, 1920, 2100, 2340, 2580, 2760)),
            strict=True,
        )
    )
    | {"reject": (1330, 240), "rejected": (1480, 240), "slots": (1040, 560)}
    | {"threads": (1320, 620), "cores": (2260, 280)},
}


def _snake(sx: int, y1: int, y2: int) -> dict:
    row1 = {"route": 300, "to": 470, "enqueue": 660, "queue": 840, "take": 1020, "threads": 1380}
    row2 = {"cpu_wait": 440, "compute": 660, "db_wait": 840, "write": 1020, "done": 1220}
    extra = {"reject": (640, y1 - 150), "rejected": (810, y1 - 150)}
    extra |= {"slots": (400, y1 + 140), "cores": (340, y2 + 140)}
    xy = {k: (x, y1) for k, x in row1.items()} | {k: (x, y2) for k, x in row2.items()} | extra
    return {k: (x + sx, y) for k, (x, y) in xy.items()}


# компактна розстановка «змійкою» для рисунка у звіті: кожен сервер у два ряди
COMPACT = {
    "gen": (-460, 1000),
    "arrive": (-320, 1000),
    "request": (-180, 1000),
    "pool": (1650, 760),
    "main": _snake(0, 300, 600),
    "aux": _snake(-300, 1000, 1300),
}


def build(
    arrival: float = ARRIVAL,
    p_aux: float = P_AUX,
    queue: int = QUEUE,
    db: float = DB,
    connections: int = CONNECTIONS,
    main: dict | None = None,
    aux: dict | None = None,
    layout: dict = LAYOUT,
) -> Net:
    params = {"main": SERVERS["main"] | (main or {}), "aux": SERVERS["aux"] | (aux or {})}
    xy = layout
    net = Net("servers")
    gen = net.place("генератор", *xy["gen"], mark=1)
    arrive = net.transition("надходження", *xy["arrive"], delay=arrival, dist="exp")
    request = net.place("запит", *xy["request"])
    net.loop(gen, arrive)
    net.out(arrive, request)
    pool = net.place(DB_POOL, *xy["pool"], mark=connections)

    # рушій розігрує ймовірності серед усіх активних переходів найвищого пріоритету, а в мить
    # надходження активний і генератор; власний пріоритет лишає в розіграші тільки цю пару.
    # Пріоритет 1 у «у чергу» над «відмовою» відмовляє лише тоді, коли місць у черзі немає
    for key, prob in (("main", round(1 - p_aux, 2)), ("aux", p_aux)):
        n, p, at = NAMES[key], params[key], layout[key]
        route = net.transition(n["route"], *at["route"], probability=prob, priority=2)
        to = net.place(n["to"], *at["to"])
        enqueue = net.transition(n["enqueue"], *at["enqueue"], priority=1)
        reject = net.transition(n["reject"], *at["reject"])
        rejected = net.place(n["rejected"], *at["rejected"])
        slots = net.place(n["slots"], *at["slots"], mark=queue)
        q = net.place(n["queue"], *at["queue"])
        take = net.transition(n["take"], *at["take"])
        threads = net.place(n["threads"], *at["threads"], mark=p["threads"])
        cpu_wait = net.place(n["cpu_wait"], *at["cpu_wait"])
        compute = net.transition(n["compute"], *at["compute"], delay=p["compute"], dist="exp")
        cores = net.place(n["cores"], *at["cores"], mark=p["cores"])
        db_wait = net.place(n["db_wait"], *at["db_wait"])
        write = net.transition(n["write"], *at["write"], delay=db, dist="exp" if db else None)
        done = net.place(n["done"], *at["done"])

        net.inp(request, route)
        net.out(route, to)
        net.inp(to, enqueue)
        net.inp(slots, enqueue)
        net.out(enqueue, q)
        net.inp(to, reject)
        net.out(reject, rejected)
        net.inp(q, take)
        net.inp(threads, take)
        net.out(take, slots)
        net.out(take, cpu_wait)
        net.inp(cpu_wait, compute)
        net.loop(cores, compute)
        net.out(compute, db_wait)
        net.inp(db_wait, write)
        net.loop(pool, write)
        net.out(write, threads)
        net.out(write, done)
    return net
