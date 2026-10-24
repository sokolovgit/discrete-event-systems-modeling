"""Задача 4: мережа Петрі обробки потоку запитів головним і допоміжним сервером."""

from common import Net

ARRIVAL = 1.0
MAIN = 1.0
AUX = 2.0
P_AUX = 0.3
# назви елементів мережі для кожного сервера
NAMES = {
    "main": {
        "route": "на головний",
        "queue": "черга головного",
        "serve": "обробка головним",
        "free": "головний вільний",
        "done": "оброблено головним",
    },
    "aux": {
        "route": "на допоміжний",
        "queue": "черга допоміжного",
        "serve": "обробка допоміжним",
        "free": "допоміжний вільний",
        "done": "оброблено допоміжним",
    },
}


def build(
    arrival: float = ARRIVAL, main: float = MAIN, aux: float = AUX, p_aux: float = P_AUX
) -> Net:
    net = Net("servers")
    gen = net.place("генератор", 40, 300, mark=1)
    arrive = net.transition("надходження", 170, 300, delay=arrival, dist="exp")
    request = net.place("запит", 320, 300)
    net.loop(gen, arrive)
    net.out(arrive, request)

    # рушій розігрує ймовірності серед усіх активних переходів найвищого пріоритету, а в мить
    # надходження активний і генератор; власний пріоритет лишає в розіграші тільки цю пару
    for n, p, delay, y, free_y in (
        (NAMES["main"], round(1 - p_aux, 2), main, 170, 50),
        (NAMES["aux"], p_aux, aux, 430, 310),
    ):
        route = net.transition(n["route"], 470, y, probability=p, priority=1)
        queue = net.place(n["queue"], 640, y)
        serve = net.transition(n["serve"], 820, y, delay=delay, dist="exp")
        free = net.place(n["free"], 1080, free_y, mark=1)
        done = net.place(n["done"], 1080, y)
        net.inp(request, route)
        net.out(route, queue)
        net.inp(queue, serve)
        net.loop(free, serve)
        net.out(serve, done)
    return net
