"""Стохастичні мережі Петрі паралельного множення матриць: стрічковий алгоритм і Фокса."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

from petriobj import simulate  # noqa: E402
from pnml import Net  # noqa: E402

N = 8
ROW = 1.0  # одиниця часу – обчислення одного рядка C: n² множень-додавань
NEW = 0.1  # створення і запуск одного потоку
SUBMIT = 0.01  # передача однієї задачі в пул
T_MOD = 100.0  # мережа зупиняється на «кінець», далі лише накопичується середнє


def striped(k: int, m: int, with_cores: bool = True) -> Net:
    rows = N // k
    net = Net(f"striped_k{k}_m{m}" + ("" if with_cores else "_nocores"))
    h = 170
    y0 = 90
    yc = y0 + h * (k - 1) / 2
    main = net.place("main", 40, yc, mark=1)
    cores = net.place("cores", 560, y0 + h * k - 30, mark=m)
    start = net.transition("new+start", 170, yc, delay=NEW * k)
    net.inp(main, start)
    net.loop(cores, start)
    wait = net.place("main чекає", 170, y0 + h * k + 60)
    net.out(start, wait)

    done = net.place("завершено", 960, yc)
    for i in range(1, k + 1):
        y = y0 + h * (i - 1)
        todo = net.place(f"рядки {i}", 330, y)
        ready = net.place(f"потік {i}", 400, y + 70)
        row = net.transition(f"рядок {i}", 470, y, delay=ROW)
        computed = net.place(f"обчислено {i}", 620, y)
        end = net.transition(f"run}} {i}", 770, y)
        net.out(start, todo, rows)
        net.out(start, ready)
        net.inp(todo, row)
        net.loop(ready, row)
        if with_cores:
            net.loop(cores, row)
        net.out(row, computed)
        net.inp(computed, end, rows)
        net.inp(ready, end)
        net.out(end, done)

    join = net.transition("join", 1090, yc)
    finish = net.place("кінець", 1220, yc)
    net.inp(done, join, k)
    net.inp(wait, join)
    net.out(join, finish)
    return net


def fox(q: int, m: int) -> Net:
    tasks = q * q
    block = ROW * (N // q) ** 3 / N**2
    net = Net(f"fox_q{q}_m{m}")
    cores = net.place("cores", 560, 420, mark=m)
    main0 = net.place("main", 40, 200, mark=1)
    pool = net.transition("newFixedThreadPool", 160, 200, delay=NEW * tasks)
    net.inp(main0, pool)
    net.loop(cores, pool)
    threads = net.place("потоки пулу", 700, 60)
    net.out(pool, threads, tasks)
    main = net.place("main готовий", 290, 200)
    net.out(pool, main)

    left = net.place("фаз залишилось", 420, 60, mark=q)
    submit = net.transition("execute ×q²", 420, 200, delay=SUBMIT * tasks)
    net.inp(main, submit)
    net.inp(left, submit)
    net.loop(cores, submit)
    queue = net.place("задачі", 560, 200)
    net.out(submit, queue, tasks)
    wait = net.place("main чекає", 560, 320)
    net.out(submit, wait)

    blk = net.transition("блок", 700, 200, delay=block)
    net.inp(queue, blk)
    net.loop(threads, blk)
    net.loop(cores, blk)
    finished = net.place("виконано", 840, 200)
    net.out(blk, finished)

    latch = net.transition("latch.await", 840, 320)
    net.inp(finished, latch, tasks)
    net.inp(wait, latch)
    phases = net.place("фаз виконано", 980, 320)
    net.out(latch, phases)
    net.out(latch, main)

    end = net.transition("кінець фаз", 980, 440)
    finish = net.place("кінець", 1110, 440)
    net.inp(main, end)
    net.inp(phases, end, q)
    net.out(end, finish)
    return net


def exec_time(mean_end: float) -> float:
    return T_MOD * (1 - mean_end)


def main() -> None:
    out = HERE / "out"
    figs = {HERE / "striped.pnml": striped(4, 2), HERE / "fox.pnml": fox(2, 2)}
    for path, net in figs.items():
        net.write(path)

    series = {}
    for k in (1, 2, 4, 8):
        for m in (1, 2, 4):
            series[("striped", k, m)] = striped(k, m)
    series[("striped без cores", 8, 2)] = striped(8, 2, with_cores=False)
    for q in (1, 2, 4):
        for m in (1, 2, 4):
            series[("fox", q, m)] = fox(q, m)
    paths = {}
    for key, net in series.items():
        p = out / f"{net.name}.pnml"
        net.write(p)
        paths[key] = p
    res = simulate(list(paths.values()), T_MOD, 1)

    t_seq = N * ROW
    print(f"n = {N}, рядок = {ROW}, T_посл = {t_seq}")
    print("алгоритм            потоки  ядра   T_пар   S      U_ядер")
    for (alg, a, m), p in paths.items():
        r = res[p]
        t = exec_time(r.mean["кінець"][0])
        busy = m - r.mean["cores"][0] * T_MOD / t + m * (T_MOD - t) / t
        threads = a * a if alg == "fox" else a
        print(f"{alg:18}  {threads:6}  {m:4}  {t:6.2f}  {t_seq / t:5.2f}  {busy / m:5.2f}")


if __name__ == "__main__":
    main()
