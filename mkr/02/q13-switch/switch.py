"""Питання 13 МКР2: стохастична мережа Петрі комутаційного вузла з 4 портами і спільним буфером."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

from petriobj import ci95, simulate  # noqa: E402
from pnml import Net  # noqa: E402

PORTS = 4
BUFFER = 4
T_IN = [2.0, 2.0, 2.0, 2.0]  # t1…t4, для перевірки
T5 = 1.0


ROUTE_ORDER = [
    (0, 3),
    (1, 3),
    (0, 2),
    (1, 2),
    (0, 1),
    (2, 3),
    (2, 1),
    (1, 0),
    (3, 2),
    (2, 0),
    (3, 1),
    (3, 0),
]


def build() -> Net:
    net = Net("switch")
    h = 175
    y0 = 85
    rows = [y0 + h * k for k in range(PORTS)]
    buf = net.place("вільні місця буфера", 770, rows[-1] + 150, mark=BUFFER)
    held = []
    for i in range(PORTS):
        y = rows[i]
        gen = net.place(f"ген {i + 1}", 40, y, mark=1)
        arrive = net.transition(
            f"надходження {i + 1} (t{i + 1})", 150, y, delay=T_IN[i], dist="exp"
        )
        net.loop(gen, arrive)
        pkt = net.place(f"пакет у порту {i + 1}", 260, y)
        net.out(arrive, pkt)
        accept = net.transition(f"прийом {i + 1}", 420, y - 30, priority=1)
        net.inp(pkt, accept)
        net.inp(buf, accept)
        loss = net.transition(f"втрата {i + 1}", 330, y + 70)
        net.inp(pkt, loss)
        net.out(loss, net.place(f"втрачено {i + 1}", 450, y + 70))
        held.append(net.place(f"у буфері від {i + 1}", 540, y))
        net.out(accept, held[i])
    queues = {}
    for j in range(PORTS):
        y = rows[PORTS - 1 - j]
        queues[j] = net.place(f"черга до порту {j + 1}", 1000, y)
        free = net.place(f"порт {j + 1} вільний", 1140, y - 68, mark=1)
        send = net.transition(f"передача {j + 1} (t5)", 1140, y, delay=T5, dist="exp")
        net.inp(queues[j], send)
        net.loop(free, send)
        net.out(send, buf)
        net.out(send, net.place(f"передано {j + 1}", 1270, y))
    top, bottom = rows[0] - 60, rows[-1] + 95
    step = (bottom - top) / (len(ROUTE_ORDER) - 1)
    for k, (i, j) in enumerate(ROUTE_ORDER):
        x = 690 if k % 2 == 0 else 845
        route = net.transition(f"{i + 1}→{j + 1}", x, top + step * k, probability=round(1 / 3, 3))
        net.inp(held[i], route)
        net.out(route, queues[j])
    return net


def main() -> None:
    net = build()
    net.write(HERE / "switch.pnml")
    t = 100_000.0
    r = simulate([HERE / "switch.pnml"], t, 20)[HERE / "switch.pnml"]
    lost = sum(r.mark[f"втрачено {i + 1}"] for i in range(PORTS))
    sent = sum(r.mark[f"передано {j + 1}"] for j in range(PORTS))
    q = lost / (lost + sent)
    print(f"t1..t4 = {T_IN}, t5 = {T5}, T_мод = {t:.0f}, 20 прогонів")
    print(f"частка втрачених q = {q.mean():.4f} ± {ci95(q):.4f}")
    busy = 1 - r.mean["вільні місця буфера"] / BUFFER
    print(f"заповнення буфера = {busy.mean():.3f}")


if __name__ == "__main__":
    main()
