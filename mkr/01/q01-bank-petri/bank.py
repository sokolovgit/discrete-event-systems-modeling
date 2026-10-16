"""Практичне завдання 1: мережа Петрі відділення банку (менеджер, касир, не більше 10 клієнтів)."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

import pnml  # noqa: E402
from petriobj import ci95, simulate  # noqa: E402
from pnml import Net  # noqa: E402

# пріоритет 2 лише відокремлює ймовірнісний конфлікт у рушії, на рисунку він не потрібен
pnml.label = lambda t: f"{t.name} (p={t.priority})" if t.priority == 1 else t.name

# в умові часів немає – прийняті значення, хв
ARRIVAL = 2.0
MANAGER = 1.8
CASHIER = 3.0
CAPACITY = 10
TIME = 10_000.0
REPS = 30


def build() -> Net:
    net = Net("bank")
    gen = net.place("генератор", 0, 300, mark=1)
    arrive = net.transition("надходження клієнта", 190, 300, delay=ARRIVAL, dist="exp")
    net.loop(gen, arrive)
    came = net.place("клієнт прийшов", 300, 300)
    net.out(arrive, came)

    seats = net.place("вільні місця", 683, 557, mark=CAPACITY)
    enter = net.transition("увійти", 430, 300, priority=1)
    postpone = net.transition("відкласти візит", 190, 440)
    postponed = net.place("відкладені візити", 60, 440)
    q_manager = net.place("черга до менеджера", 560, 300)
    net.inp(came, enter)
    net.inp(seats, enter)
    net.out(enter, q_manager)
    net.inp(came, postpone)
    net.out(postpone, postponed)

    manager = net.transition("менеджер", 700, 300, delay=MANAGER, dist="exp")
    manager_free = net.place("менеджер вільний", 850, 180, mark=1)
    after = net.place("після менеджера", 860, 300)
    net.inp(q_manager, manager)
    net.loop(manager_free, manager)
    net.out(manager, after)

    to_cashier = net.transition("до касира", 990, 300, priority=2, probability=0.5)
    leave = net.transition("залишити", 790, 420, priority=2, probability=0.5)
    q_cashier = net.place("черга до касира", 1110, 300)
    net.inp(after, to_cashier)
    net.out(to_cashier, q_cashier)
    net.inp(after, leave)
    net.out(leave, seats)

    cashier = net.transition("касир", 1230, 300, delay=CASHIER, dist="exp")
    cashier_free = net.place("касир вільний", 1380, 180, mark=1)
    net.inp(q_cashier, cashier)
    net.loop(cashier_free, cashier)
    net.out(cashier, seats)
    return net


def main() -> None:
    path = HERE / "bank.pnml"
    build().write(path)
    r = simulate([path], TIME, REPS)[path]
    for name in ("черга до менеджера", "черга до касира"):
        x = r.mean[name]
        print(f"{name}: {x.mean():.3f} ± {ci95(x):.3f}")


if __name__ == "__main__":
    main()
