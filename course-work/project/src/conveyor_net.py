"""Стохастична мережа Петрі конвеєра (розділ 2 записки).

Пристрій i з буфером — обмежена черга на b_i + 1 місце: деталь приймається, якщо пристрій
вільний або в буфері є місце, інакше їде стрічкою далі. Позначення позицій — як у записці.
"""

from pnml import Net

T_MOVE = 1.0
T_RET = 5.0

# Пріоритет розв'язує конфлікт за деталь біля пристрою: прийняття важливіше за переїзд.
# Першість повернутої деталі пріоритетом не задається: вона потрапляє в A1 на етапі виходу
# маркерів, нова — пізніше, через A0 на етапі входу, а з A1 деталі беруться за FIFO.
R_ACCEPT = 1
R_TO_BELT = 0
R_MOVE = 0

X_A, X_ACC, X_Q, X_PROC, X_N = 150, 260, 370, 480, 590
X_RET = 60
ROW0, ROW = 260, 170


def build(n: int = 5, b: list[int] | None = None, lam: float = 4.0, t_ob: float = 1.0) -> Net:
    b = b or [0] * n
    assert len(b) == n
    net = Net(f"conveyor_n{n}")
    gen = net.place("G", X_RET, 70, mark=1)
    arrive = net.transition("Надходження", X_A, 70, delay=1 / lam)
    net.loop(gen, arrive)
    new = net.place("A0", X_A, 140)
    net.out(arrive, new)
    to_belt = net.transition("На стрічку", X_A, 200, priority=R_TO_BELT)
    net.inp(new, to_belt)

    at = []
    for i in range(1, n + 1):
        y = ROW0 + ROW * (i - 1)
        a = net.place(f"A{i}", X_A, y)
        at.append(a)
        acc = net.transition(f"Прийняття {i}", X_ACC, y, priority=R_ACCEPT)
        q = net.place(f"B{i}", X_Q, y)
        free_slots = net.place(f"E{i}", X_Q, y + 70, mark=b[i - 1] + 1)
        proc = net.transition(f"Обробка {i}", X_PROC, y, delay=t_ob, dist="exp")
        free = net.place(f"F{i}", X_PROC + 60, y - 62, mark=1)
        done = net.place(f"N{i}", X_N, y)
        net.inp(a, acc)
        net.inp(free_slots, acc)
        net.out(acc, q)
        net.inp(q, proc)
        net.loop(free, proc)
        net.out(proc, free_slots)
        net.out(proc, done)
    net.out(to_belt, at[0])
    for i in range(n - 1):
        move = net.transition(
            f"Переїзд {i + 1}→{i + 2}", X_A, ROW0 + ROW * i + 85, delay=T_MOVE, priority=R_MOVE
        )
        net.inp(at[i], move)
        net.out(move, at[i + 1])
    ret = net.transition("Повернення", X_RET, ROW0 + ROW / 2, delay=T_RET, priority=R_MOVE)
    returns = net.place("R", X_A - 50, ROW0 + ROW / 2)
    net.inp(at[-1], ret)
    net.out(ret, at[0])
    net.out(ret, returns)
    return net


if __name__ == "__main__":
    import sys
    from pathlib import Path

    out = Path(__file__).resolve().parent.parent / "out"
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    b = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
    net = build(n, b)
    path = out / f"{net.name}{'_b' + ''.join(map(str, b)) if b else ''}.pnml"
    net.write(path)
    print(path)
