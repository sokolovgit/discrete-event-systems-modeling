"""Питання 19 МКР2: 4 потоки обчислюють смуги C = A·B (4n×4n), потік p – рядки np…n(p+1)-1."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

from petriobj import simulate  # noqa: E402
from pnml import Net  # noqa: E402

THREADS = 4
N = 2
CORES = 2
ELEMS = N * 4 * N  # 4n² елементів C на потік
T_ELEM = 1.0  # 4n множень-додавань на один C_ij
T_NEW = 0.5
T_MOD = 1000.0


def build(cores: int = CORES) -> Net:
    net = Net(f"matrix4_m{cores}")
    h = 215
    y0 = 90
    rows = [y0 + h * p for p in range(THREADS)]
    yc = (rows[1] + rows[2]) / 2
    bottom = rows[-1] + 105
    main = net.place("main", 40, yc, mark=1)
    start = net.transition("new + start ×4", 170, yc, delay=T_NEW)
    net.inp(main, start)
    core = net.place("cores (m)", 600, yc, mark=cores)
    net.loop(core, start)
    wait = net.place("main чекає join", 170, bottom)
    net.out(start, wait)
    done = net.place("завершено потоків", 1000, yc)
    for p, y in enumerate(rows):
        todo = net.place(f"C_ij потоку {p}", 330, y)
        side = 55 if p < THREADS / 2 else -55
        thread = net.place(f"потік {p}", 380, y + side, mark=0)
        calc = net.transition(f"обчислити C_ij ({p})", 490, y, delay=T_ELEM)
        ready = net.place(f"обчислено {p}", 690, y)
        end = net.transition(f"run}} {p}", 860, y)
        net.out(start, todo, ELEMS)
        net.out(start, thread)
        net.inp(todo, calc)
        net.loop(thread, calc)
        net.loop(core, calc)
        net.out(calc, ready)
        net.inp(ready, end, ELEMS)
        net.out(end, done)
    join = net.transition("join", 1150, bottom)
    finish = net.place("кінець", 1290, bottom)
    net.inp(done, join, THREADS)
    net.inp(wait, join)
    net.out(join, finish)
    return net


def main() -> None:
    build().write(HERE / "matrix4.pnml")
    out = HERE / "out"
    paths = {}
    for m in (1, 2, 4):
        paths[m] = out / f"matrix4_m{m}.pnml"
        build(m).write(paths[m])
    res = simulate(list(paths.values()), T_MOD, 1)
    t_seq = THREADS * ELEMS * T_ELEM
    print(f"n = {N}, елементів на потік = {ELEMS}, T_посл = {t_seq}")
    for m, p in paths.items():
        t = T_MOD * (1 - res[p].mean["кінець"][0])
        print(f"m = {m}: T_пар = {t:.2f}, S = {t_seq / t:.2f}")


if __name__ == "__main__":
    main()
