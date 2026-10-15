"""Практичне завдання 3: мережа Петрі для двох послідовних СМО (рис. 5.25 практикуму 5)."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

import pnml  # noqa: E402
from petriobj import ci95, simulate  # noqa: E402
from pnml import Net  # noqa: E402

# пріоритет 2 лише відокремлює ймовірнісний конфлікт у рушії, на рисунку він не потрібен
pnml.label = lambda t: f"{t.name} (p={t.priority})" if t.priority == 1 else t.name

LAMBDA = 0.6
MU1 = 0.2
MU2 = 1.0  # в умові не задано
QUEUE_MAX = 6


def build() -> Net:
    net = Net("two_qs")
    gen = net.place("генератор", 0, 300, mark=1)
    arrive = net.transition("надходження", 190, 300, delay=round(1 / LAMBDA, 2), dist="exp")
    net.loop(gen, arrive)
    req = net.place("запит", 300, 300)
    net.out(arrive, req)

    seats = net.place("місця в черзі 1", 360, 480, mark=QUEUE_MAX)
    enter = net.transition("у чергу 1", 430, 300, priority=1)
    refuse = net.transition("відмова", 190, 440)
    refused = net.place("відмови", 60, 440)
    q1 = net.place("черга 1", 560, 300)
    net.inp(req, enter)
    net.inp(seats, enter)
    net.out(enter, q1)
    net.inp(req, refuse)
    net.out(refuse, refused)

    start = net.transition("почати K1", 690, 300)
    k1_free = net.place("вільні канали K1", 820, 170, mark=2)
    busy = net.place("на K1", 820, 300)
    net.inp(q1, start)
    net.inp(k1_free, start)
    net.out(start, seats)
    net.out(start, busy)

    k1 = net.transition("K1", 950, 300, delay=1 / MU1, dist="exp")
    q2 = net.place("черга 2", 1080, 300)
    net.inp(busy, k1)
    net.out(k1, k1_free)
    net.out(k1, q2)

    k2 = net.transition("K2", 1240, 300, delay=1 / MU2, dist="exp")
    k2_free = net.place("K2 вільний", 1340, 170, mark=1)
    after = net.place("після K2", 1400, 300)
    net.inp(q2, k2)
    net.loop(k2_free, k2)
    net.out(k2, after)

    back = net.transition("назад", 1240, 520, priority=2, probability=0.5)
    leave = net.transition("вихід", 1530, 300, priority=2, probability=0.5)
    done = net.place("обслужено", 1660, 300)
    net.inp(after, back)
    net.out(back, q2)
    net.inp(after, leave)
    net.out(leave, done)
    for e in net.places + net.transitions:
        e.x *= 0.88
    return net


def main() -> None:
    path = HERE / "two_qs.pnml"
    build().write(path)
    r = simulate([path], 10_000.0, 20)[path]
    for name in ("черга 1", "черга 2"):
        print(f"{name}: {r.mean[name].mean():.3f} ± {ci95(r.mean[name]):.3f}")
    print(f"K1 зайнято каналів: {r.busy['K1'].mean():.3f}")


if __name__ == "__main__":
    main()
