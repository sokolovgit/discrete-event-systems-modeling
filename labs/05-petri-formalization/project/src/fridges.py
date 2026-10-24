"""Задача 4: мережа Петрі періодичної системи управління запасом холодильників."""

from pnml import Net

DEMAND = 0.2
LEAVE = 0.8
REVIEW = 4.0
LEAD = 3.0
LEVEL = 72
REORDER = 18
START = 72


def build(
    demand: float = DEMAND,
    review: float = REVIEW,
    lead: float = LEAD,
    level: int = LEVEL,
    reorder: int = REORDER,
    start: int = START,
) -> Net:
    net = Net("fridges")
    gen = net.place("генератор покупців", 20, 330, mark=1)
    arrive = net.transition("надходження покупця", 180, 330, delay=demand, dist="exp")
    buyer = net.place("покупець", 320, 330)
    net.loop(gen, arrive)
    net.out(arrive, buyer)

    # контур поповнення: запас → продаж → недостача → доставка → партія → на склад → запас
    stock = net.place("запас", 1000, 120, mark=start)
    sale = net.transition("продаж", 440, 160, priority=2)
    sold = net.place("продано", 300, 90)
    # недостача до контрольного рівня: 72 − (запас + замовлено − відкладений попит)
    gap = net.place(f"недостача до рівня {level}", 520, 560, mark=level - start)
    deliver = net.transition("доставка", 760, 560, delay=lead, priority=1)
    batch = net.place("партія", 1000, 560)
    store = net.transition("на склад", 1100, 340)
    net.inp(stock, sale)
    net.inp(buyer, sale)
    net.out(sale, sold)
    net.out(sale, gap)
    net.inp(gap, deliver)
    net.out(deliver, batch)
    net.inp(batch, store)
    net.out(store, stock)

    # рушій розігрує ймовірності серед усіх активних переходів найвищого пріоритету, а в мить
    # приходу покупця активний і генератор; власний пріоритет лишає в розіграші тільки цю пару
    leave = net.transition("пішов в інший магазин", 220, 500, probability=LEAVE, priority=1)
    lost = net.place("втрачені продажі", 110, 620)
    net.inp(buyer, leave)
    net.out(leave, lost)

    wait = net.transition("чекає партії", 440, 720, probability=round(1 - LEAVE, 2), priority=1)
    backlog = net.place("відкладений попит", 640, 760)
    net.inp(buyer, wait)
    net.out(wait, backlog)
    net.out(wait, gap)

    # відкладений попит забирає холодильники з партії раніше, ніж вона йде на склад
    serve = net.transition("видати відкладене", 860, 720, priority=1)
    served = net.place("відкладені продажі", 1000, 800)
    net.inp(backlog, serve)
    net.inp(batch, serve)
    net.out(serve, served)

    clock = net.place("генератор переглядів", 950, 220, mark=1)
    tick = net.transition("перегляд запасу", 820, 220, delay=review)
    review = net.place("момент перегляду", 720, 320)
    net.loop(clock, tick)
    net.out(tick, review)

    skip = net.transition("не замовляти", 580, 330)
    skipped = net.place("перегляди без замовлення", 660, 210)
    net.inp(review, skip)
    net.out(skip, skipped)

    order = net.transition("замовити", 680, 430, priority=1)
    ordering = net.place("оформлення замовлення", 820, 440)
    net.inp(review, order)
    net.inp(gap, order, level - reorder, info=True)
    net.out(order, ordering)

    # уся недостача по одному маркеру йде в багатоканальну доставку – партія виходить разом
    net.inp(ordering, deliver, info=True)
    done = net.transition("замовлення оформлено", 920, 360)
    orders = net.place("замовлення", 1010, 470)
    net.inp(ordering, done)
    net.out(done, orders)
    return net
