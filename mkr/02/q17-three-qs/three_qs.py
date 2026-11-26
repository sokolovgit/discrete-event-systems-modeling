"""Питання 17 МКР2: три послідовні СМО з блокуванням виходу першої та відмовами в третій."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

from petriobj import ci95, simulate  # noqa: E402
from pnml import Net  # noqa: E402

T0, T1, T2, T3 = 1.0, 2.5, 0.8, 1.5  # для перевірки, у моделі – символи


def build() -> Net:
    net = Net("three_qs")
    y = 260
    gen = net.place("ген", 40, y, mark=1)
    arrive = net.transition("надходження (t0)", 140, y, delay=T0, dist="exp")
    net.loop(gen, arrive)
    q1 = net.place("черга 1", 240, y)
    net.out(arrive, q1)

    ch1 = net.place("вільні канали 1", 400, y - 120, mark=3)
    s1 = net.transition("обслуговування 1 (t1)", 350, y, delay=T1, dist="exp")
    net.inp(q1, s1)
    net.inp(ch1, s1)
    done1 = net.place("обслужено в СМО1", 460, y)
    net.out(s1, done1)

    seats2 = net.place("місця в черзі 2", 680, y - 120, mark=3)
    exit1 = net.transition("вихід з СМО1", 570, y)
    net.inp(done1, exit1)
    net.inp(seats2, exit1)
    net.out(exit1, ch1)
    q2 = net.place("черга 2", 680, y)
    net.out(exit1, q2)

    ch2 = net.place("канал 2 вільний", 900, y - 120, mark=1)
    start2 = net.transition("почати 2", 790, y)
    net.inp(q2, start2)
    net.inp(ch2, start2)
    net.out(start2, seats2)
    in2 = net.place("у каналі 2", 900, y)
    net.out(start2, in2)

    s2 = net.transition("обслуговування 2 (t2)", 1010, y, delay=T2, dist="exp")
    net.inp(in2, s2)
    net.out(s2, ch2)
    to3 = net.place("до СМО3", 1120, y)
    net.out(s2, to3)

    ch3 = net.place("вільні канали 3", 1250, y - 120, mark=2)
    s3 = net.transition("обслуговування 3 (t3)", 1250, y, delay=T3, dist="exp", priority=1)
    net.inp(to3, s3)
    net.loop(ch3, s3)
    served = net.place("обслужено", 1380, y)
    net.out(s3, served)
    refuse = net.transition("відмова", 1250, y + 120)
    net.inp(to3, refuse)
    refused = net.place("відмови", 1380, y + 120)
    net.out(refuse, refused)
    for e in net.places + net.transitions:
        e.x *= 1.18
    return net


def main() -> None:
    path = HERE / "three_qs.pnml"
    build().write(path)
    t = 100_000.0
    r = simulate([path], t, 20)[path]
    served, refused = r.mark["обслужено"], r.mark["відмови"]
    p = refused / (served + refused)
    print(f"t0..t3 = {T0, T1, T2, T3}, T_мод = {t:.0f}, 20 прогонів")
    print(f"ймовірність відмови в СМО3 = {p.mean():.4f} ± {ci95(p):.4f}")
    for name in ("черга 1", "черга 2", "обслужено в СМО1"):
        print(f"середнє {name} = {r.mean[name].mean():.3f}")
    print(f"зайнято каналів СМО1 = {3 - r.mean['вільні канали 1'].mean():.3f}")


if __name__ == "__main__":
    main()
