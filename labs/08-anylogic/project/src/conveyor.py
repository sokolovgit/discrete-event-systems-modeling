"""Конвеєр з п'яти пристроїв (задача 1 практикуму 5) як моделі AnyLogic.

Пласка модель (п.2, п.5): надходження → TimeMeasureStart → для кожного пристрою SelectOutput
«вільний?»: так – Service з власним ResourcePool місткості 1, ні – Delay переїзду до наступного.
Від п'ятого пристрою деталь повертається до першого за 5 хв.

Ієрархічна модель (п.3): ту саму логіку пристрою винесено в тип агента Device з портами
in / next / done, у Main – п'ять його екземплярів.

PLE створює не більше 50 000 агентів за прогін, а за 10⁶ хв надходить 4·10⁶ деталей. Тому
деталі беруться із запасу агентів (store): Source створює POOL агентів на старті, подія
arrive кожні ARRIVAL хв бере агента зі store і вводить у систему через Enter, а оброблена
деталь повертається у store.
"""

import sys
from pathlib import Path as FsPath

from alp import (
    Agent,
    Area,
    Block,
    Entity,
    Event,
    Experiment,
    Link,
    Network,
    Oval,
    Param,
    Path,
    Port,
    Rect,
    Series,
    Text,
    TimePlot,
    Var,
    model,
    rgb,
    save,
)

ROOT = FsPath(__file__).resolve().parents[1]
N = 5
BATCH = 20_000
BATCHES = 50
WARMUP = 1_000
TIME = WARMUP + BATCH * BATCHES + 1
POOL = 500
ANIM_TIME = 240

GREEN, RED, GREY, BLUE, ORANGE = (
    rgb(76, 175, 80),
    rgb(229, 57, 53),
    rgb(120, 120, 120),
    rgb(30, 136, 229),
    rgb(251, 140, 0),
)

COLS = [
    "time_in_system",
    *[f"load{i}" for i in range(1, N + 1)],
    "busy",
    "returns_per_part",
    "processed_per_min",
    "waited_share",
]

# Параметри задачі (хв): у властивостях Main і в розділі Parameters експерименту
TASK_PARAMS = [
    ("ARRIVAL", "0.25"),  # інтервал надходження
    ("SERVICE", "1"),  # середній час обробки
    ("MOVE", "1"),  # переїзд до наступного пристрою
    ("RETURN", "5"),  # повернення від п'ятого до першого
]


def task_params(x: float, y: float) -> list[Param]:
    return [Param(n, "double", v, x, y + 25 * k) for k, (n, v) in enumerate(TASK_PARAMS)]


PARAMS = [
    Var("BATCH", "double", str(BATCH)),
    Var("BATCHES", "int", str(BATCHES)),
    Var("T975", "double", "2.0096"),
    Var("POOL", "int", str(POOL)),
    Var("nDone", "long", "0"),
    Var("nWaited", "long", "0"),
    Var("waitedAt", "long", "0"),
    Var("doneAt", "long", "0"),
    Var("retAt", "long", "0"),
    Var("k", "int", "0"),
    Var("res", "double[][]", f"new double[{BATCHES}][{len(COLS)}]"),
]

WARMUP_ACTION = """
timeEnd.distribution.reset();
%RESET%
doneAt = nDone;
retAt = %RETURNS%;
waitedAt = nWaited;
"""

BATCH_ACTION = r"""
long done = nDone - doneAt;
double[] row = res[k];
row[0] = timeEnd.distribution.mean();
%LOADS%
row[%BUSY%] = busy;
row[%BUSY% + 1] = (double) (%RETURNS% - retAt) / done;
row[%BUSY% + 2] = done / BATCH;
row[%BUSY% + 3] = (double) (nWaited - waitedAt) / done;
k++;
if (k < BATCHES) {
    timeEnd.distribution.reset();
    %RESET%
    doneAt = nDone;
    retAt = %RETURNS%;
    waitedAt = nWaited;
    return;
}

String[] names = { %NAMES% };
StringBuilder sb = new StringBuilder();
sb.append("metric,mean,half_width\n");
for (int c = 0; c < names.length; c++) {
    double s = 0, s2 = 0;
    for (int b = 0; b < BATCHES; b++) { s += res[b][c]; }
    double m = s / BATCHES;
    for (int b = 0; b < BATCHES; b++) { s2 += (res[b][c] - m) * (res[b][c] - m); }
    double hw = T975 * Math.sqrt(s2 / (BATCHES - 1) / BATCHES);
    sb.append(String.format(java.util.Locale.ROOT, "%s,%.5f,%.5f%n", names[c], m, hw));
}
StringBuilder rows = new StringBuilder("batch," + String.join(",", names) + "\n");
for (int b = 0; b < BATCHES; b++) {
    rows.append(b + 1);
    for (double v : res[b]) rows.append(String.format(java.util.Locale.ROOT, ",%.5f", v));
    rows.append("\n");
}
traceln(sb.toString());
try {
    java.nio.file.Path dir = java.nio.file.Paths.get("%OUT%");
    java.nio.file.Files.createDirectories(dir);
    java.nio.file.Files.writeString(dir.resolve("%NAME%_summary.csv"), sb.toString());
    java.nio.file.Files.writeString(dir.resolve("%NAME%_batches.csv"), rows.toString());
} catch (Exception e) {
    traceln("не вдалося записати результати: " + e);
}
finishSimulation();
"""


def free_condition(pool: str) -> str:
    """Пристрій вільний, якщо його ресурс не захоплено."""
    return f"{pool}.idle() > 0"


def statistics(a: Agent, name: str, pool: str, returns: str) -> None:
    """Розгін, 50 груп по BATCH хв і запис середніх з 95 % ДІ (метод групових середніх)."""
    loads = "double busy = 0;\n" + "\n".join(
        f"row[{i}] = {pool.format(i=i)}.utilization(); busy += row[{i}];" for i in range(1, N + 1)
    )
    reset = " ".join(f"{pool.format(i=i)}.resetStats();" for i in range(1, N + 1))
    batch = (
        BATCH_ACTION.replace("%LOADS%", loads)
        .replace("%RESET%", reset)
        .replace("%RETURNS%", returns)
        .replace("%BUSY%", str(N + 1))
        .replace("%NAMES%", ", ".join(f'"{c}"' for c in COLS))
        .replace("%OUT%", (ROOT / "out").as_posix())
        .replace("%NAME%", name)
    )
    warmup = WARMUP_ACTION.replace("%RESET%", reset).replace("%RETURNS%", returns)
    a.events += [
        Event("warmup", warmup, str(WARMUP), x=40, y=1010),
        Event("batch", batch, str(WARMUP + BATCH), every=str(BATCH), x=40, y=1040),
    ]


def arrivals(
    a: Agent,
    package: str,
    y: float,
    store_location: str | None = None,
    store_xy: tuple[float, float] = (140, 400),
) -> tuple[Block, Block, Block, Block]:
    """Запас агентів-деталей і їх надходження кожні ARRIVAL хв."""
    source = Block(
        "source",
        "Source",
        store_xy[0] - 80,
        store_xy[1],
        {"arrivalType": "self.MANUAL", "newEntity": Entity(package, "Part")},
    )
    store = Block(
        "store",
        "Queue",
        store_xy[0],
        store_xy[1],
        {"maximumCapacity": True, **({"entityLocation": store_location} if store_location else {})},
    )
    enter = Block("enter", "Enter", 40, y, {"onEnter": "((Part) agent).laps = 0;"})
    start = Block("timeStart", "TimeMeasureStart", 110, y)
    a.blocks += [source, store, enter, start]
    a.links += [Link(source, "out", store, "in"), Link(enter, "out", start, "in")]
    a.events += [
        Event("seed", "source.inject(POOL);", "0", x=200, y=1010),
        Event(
            "arrive", "enter.take(store.removeFirst());", "ARRIVAL", every="ARRIVAL", x=200, y=1040
        ),
    ]
    return source, store, enter, start


def part(visible: bool = True) -> Agent:
    shapes = (
        [Oval("body", 0, 0, 5, fill=-1, fill_code="laps == 0 ? dodgerBlue : orange")]
        if visible
        else []
    )
    return Agent(
        "Part",
        variables=[Var("laps", "int", "0", 40, 60), Var("tIn", "double", "0", 40, 85)],
        shapes=shapes,
    )


def end_block(x: float, y: float) -> Block:
    return Block(
        "timeEnd", "TimeMeasureEnd", x, y, {"startObjects": "{ timeStart }", "onEnter": "nDone++;"}
    )


# Анімація пласкої моделі: стрічка, пристрої, шлях повернення
AX0, AY, ADX = 160, 540, 200


def device_x(i: int) -> float:
    return AX0 + ADX * (i - 1)


def animation(a: Agent) -> None:
    items: list[Path | Area] = []
    for i in range(1, N + 1):
        x = device_x(i)
        a.shapes += [
            Rect(
                f"devBody{i}",
                x - 35,
                AY - 95,
                70,
                50,
                fill=-1,
                fill_code=f"pool{i}.idle() > 0 ? limeGreen : tomato",
                line_width=2,
            ),
        ]
        a.texts += [
            Text(f"devName{i}", x - 35, AY - 120, f"Пристрій {i}", size=13, bold=True),
            Text(
                f"devLoad{i}",
                x - 35,
                AY - 40,
                dynamic=f'String.format("завант. %.2f", pool{i}.utilization())',
                size=11,
            ),
        ]
        items.append(Area(f"devArea{i}", x - 30, AY - 90, 60, 40, color=GREY))
        if i < N:
            items.append(Path(f"belt{i}", [(x, AY), (device_x(i + 1), AY)], color=GREY, width=6))
    x5, x1 = device_x(N), device_x(1)
    items.append(
        Path(
            "beltBack",
            [
                (x5, AY),
                (x5 + 60, AY),
                (x5 + 60, AY + 90),
                (x1 - 60, AY + 90),
                (x1 - 60, AY),
                (x1, AY),
            ],
            color=ORANGE,
            width=3,
        )
    )
    items.append(Area("storeArea", x5 + 120, AY - 90, 140, 180, color=GREY))
    a.shapes += [
        Rect("animFrame", 40, AY - 200, 1260, 390, line=GREY, dashed=True),
        Network(items),
        TimePlot(
            "plot",
            1000,
            20,
            [
                Series(
                    "зайнято пристроїв", " + ".join(f"pool{i}.busy()" for i in range(1, N + 1)), RED
                ),
                Series(
                    "деталей на стрічці",
                    " + ".join(f"move{i}.size()" for i in range(1, N + 1)),
                    BLUE,
                ),
            ],
            window=60,
            w=380,
            h=230,
        ),
    ]
    a.texts += [
        Text(
            "animTitle",
            50,
            AY - 190,
            "Анімація: синя деталь – перше коло, помаранчева – повернулась від п'ятого пристрою",
            size=13,
            bold=True,
        ),
        Text(
            "legend",
            50,
            AY - 165,
            "Пристрій зелений – вільний, червоний – обробляє деталь. "
            "Склад праворуч – агенти, що чекають повторного використання",
            size=11,
            color=GREY,
        ),
        Text(
            "clock",
            860,
            AY + 110,
            dynamic='String.format("t = %.1f хв", time())',
            size=13,
            bold=True,
        ),
        Text(
            "inSys", 860, AY + 132, dynamic='"деталей у системі: " + (POOL - store.size())', size=12
        ),
        Text(
            "meanW",
            860,
            AY + 152,
            dynamic='String.format("середній час у системі: %.2f хв", timeEnd.distribution.mean())',
            size=12,
        ),
        Text("doneTxt", 1120, AY + 132, dynamic='"оброблено деталей: " + nDone', size=12),
    ]


def flat(animated: bool = True) -> str:
    pkg = "conveyor_flat" if animated else "conveyor_plain"
    a = Agent(
        "Main",
        params=task_params(40, 760),
        variables=[
            Var(v.name, v.type, v.init, 40, 1080 + 25 * k)
            for k, v in enumerate([*PARAMS, Var("nReturns", "long", "0")])
        ],
    )
    _, store, _, start = arrivals(
        a, pkg, 90, store_location="storeArea" if animated else None, store_xy=(1040, 310)
    )
    end = end_block(140 * N + 200, 90)
    a.blocks.append(end)
    a.links.append(Link(end, "out", store, "in"))

    checks, moves = [], []
    for i in range(1, N + 1):
        x = 70 + 140 * i
        last = i == N
        pool = Block(
            f"pool{i}",
            "ResourcePool",
            x,
            260,
            {"type": "self.RESOURCE_STATIC", "capacity": 1, "forceStatisticsCollection": True},
        )
        check = Block(
            f"free{i}",
            "SelectOutput",
            x,
            90,
            {
                "conditionIsProbabilistic": False,
                "condition": free_condition(f"pool{i}"),
            },
        )
        device = Block(
            f"device{i}",
            "Service",
            x,
            150,
            {
                "seizeFromOnePool": True,
                "resourcePool": f"pool{i}",
                "maximumCapacity": True,
                "delayTime": ("exponential( 1 / SERVICE )", "MINUTE"),
                "forceStatisticsCollection": True,
                **({"entityLocationDelay": f"devArea{i}"} if animated else {}),
                "onEnter": "((Part) agent).tIn = time();",
                "onEnterDelay": "if (time() > ((Part) agent).tIn) nWaited++;",
            },
        )
        move = Block(
            f"move{i}",
            "Delay",
            x + 70,
            40 if not last else 210,
            {
                "delayTime": ("RETURN" if last else "MOVE", "MINUTE"),
                "maximumCapacity": True,
                **({"entityLocation": "beltBack" if last else f"belt{i}"} if animated else {}),
                **({"onEnter": "nReturns++; ((Part) agent).laps++;"} if last else {}),
            },
        )
        a.blocks += [pool, check, device, move]
        a.links += [
            Link(check, "outT", device, "in"),
            Link(check, "outF", move, "in"),
            Link(device, "out", end, "in", via=[(x + 30, 185), (870, 185), (870, 90)]),
        ]
        checks.append(check)
        moves.append(move)
    a.links.append(Link(start, "out", checks[0], "in"))
    for i, move in enumerate(moves):
        back = [(move.x + 30, 235), (180, 235), (180, 90)] if i == N - 1 else []
        a.links.append(Link(move, "out", checks[(i + 1) % N], "in", via=back))

    statistics(a, "flat" if animated else "plain", "pool{i}", "nReturns")
    if not animated:
        return model(
            "Конвеєр (пласка модель без анімації)",
            pkg,
            [a, part(visible=False)],
            [Experiment("Simulation", TIME)],
        )
    animation(a)
    return model(
        "Конвеєр (пласка модель)",
        pkg,
        [a, part()],
        [
            Experiment("Simulation", TIME),
            Experiment("Animation", ANIM_TIME, realtime=True, scale=1.0),
        ],
    )


def device_type() -> Agent:
    """Пристрій: вільний – обробка, зайнятий – переїзд далі (до наступного або повернення)."""
    d = Agent(
        "Device",
        params=[
            Param("moveTime", "double", "1", 40, 260),
            Param("serviceMean", "double", "1", 40, 285),
        ],
        variables=[Var("nMoves", "long", "0", 40, 310)],
    )
    p_in, p_done, p_next = Port("in", 0, 0), Port("done", 140, -15), Port("next", 140, 15)
    d.ports += [p_in, p_done, p_next]
    free = Block(
        "free",
        "SelectOutput",
        40,
        110,
        {"conditionIsProbabilistic": False, "condition": free_condition("pool")},
    )
    service = Block(
        "service",
        "Service",
        150,
        110,
        {
            "seizeFromOnePool": True,
            "resourcePool": "pool",
            "maximumCapacity": True,
            "delayTime": ("exponential( 1 / serviceMean )", "MINUTE"),
            "forceStatisticsCollection": True,
            "onEnter": "((Part) agent).tIn = time();",
            "onEnterDelay": "if (time() > ((Part) agent).tIn) get_Main().nWaited++;",
        },
    )
    move = Block(
        "move",
        "Delay",
        150,
        190,
        {"delayTime": ("moveTime", "MINUTE"), "maximumCapacity": True, "onEnter": "nMoves++;"},
    )
    pool = Block(
        "pool",
        "ResourcePool",
        260,
        110,
        {"type": "self.RESOURCE_STATIC", "capacity": 1, "forceStatisticsCollection": True},
    )
    d.blocks += [free, service, move, pool]
    d.links += [
        Link(p_in, "", free, "in"),
        Link(free, "outT", service, "in"),
        Link(service, "out", p_done, ""),
        Link(free, "outF", move, "in"),
        Link(move, "out", p_next, ""),
    ]
    d.shapes += [
        Rect(
            "iconBody",
            0,
            -30,
            140,
            60,
            fill=-1,
            fill_code="pool.idle() > 0 ? limeGreen : tomato",
            line_width=2,
            icon=True,
        )
    ]
    d.texts += [
        Text("iconName", 6, -28, "Пристрій", size=12, bold=True, icon=True),
        Text(
            "iconLoad",
            6,
            -10,
            dynamic='String.format("завант. %.2f", pool.utilization())',
            size=10,
            icon=True,
        ),
        Text("iconMoves", 6, 6, dynamic='"переїздів далі: " + nMoves', size=10, icon=True),
    ]
    return d


def hierarchical() -> str:
    pkg = "conveyor_hier"
    dev = device_type()
    a = Agent(
        "Main",
        params=task_params(40, 420),
        variables=[Var(v.name, v.type, v.init, 40, 1080 + 25 * k) for k, v in enumerate(PARAMS)],
    )
    _, store, _, start = arrivals(a, pkg, 160, store_xy=(1060, 340))
    end = end_block(1060, 160)
    a.blocks.append(end)
    a.links.append(Link(end, "out", store, "in"))
    devices = []
    for i in range(1, N + 1):
        last = i == N
        b = Block(
            f"device{i}",
            "Device",
            40 + 180 * i,
            220,
            {"moveTime": "RETURN" if last else "MOVE", "serviceMean": "SERVICE"},
            package=pkg,
            agent=dev,
        )
        devices.append(b)
        a.links.append(
            Link(b, "done", end, "in", via=[(b.x + 150, b.y - 15), (b.x + 150, 175), (1040, 175)])
        )
    a.blocks += devices
    a.links.append(Link(start, "out", devices[0], "in"))
    for i, b in enumerate(devices):
        back = (
            [
                (b.x + 160, b.y + 15),
                (b.x + 160, b.y + 90),
                (devices[0].x - 20, b.y + 90),
                (devices[0].x - 20, b.y),
            ]
            if i == N - 1
            else []
        )
        a.links.append(Link(b, "next", devices[(i + 1) % N], "in", via=back))
    a.texts.append(
        Text(
            "title",
            40,
            40,
            "Ієрархічна модель: п'ять екземплярів типу агента Device "
            "(вхід in, вихід done – оброблено, next – переїзд далі)",
            size=13,
            bold=True,
        )
    )
    statistics(a, "hier", "device{i}.pool", f"device{N}.nMoves")
    return model(
        "Конвеєр (ієрархічна модель)",
        pkg,
        [a, dev, part(visible=False)],
        [Experiment("Simulation", TIME)],
    )


if __name__ == "__main__":
    which = sys.argv[1:] or ["flat", "hier"]
    if "plain" in which:
        # пласка модель без анімації – для звірки з ієрархічною (ті самі випадкові числа)
        save(flat(animated=False), ROOT / "models" / "conveyor_plain" / "conveyor_plain.alp")
        print("models/conveyor_plain/conveyor_plain.alp")
    if "flat" in which:
        save(flat(), ROOT / "models" / "conveyor_flat" / "conveyor_flat.alp")
        print("models/conveyor_flat/conveyor_flat.alp")
    if "hier" in which:
        save(hierarchical(), ROOT / "models" / "conveyor_hier" / "conveyor_hier.alp")
        print("models/conveyor_hier/conveyor_hier.alp")
