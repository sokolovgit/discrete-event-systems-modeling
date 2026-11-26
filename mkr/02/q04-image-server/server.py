"""Питання 4 МКР2: ПОМ клієнт-серверного застосування обробки зображень з 600 камер."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "labs/05-petri-formalization/project/src"))

from petriobj import ci95, simulate  # noqa: E402
from pnml import Net  # noqa: E402

CAMERAS = 600
CHANNELS = 100


def build(cameras_mark: int) -> Net:
    net = Net("image_server")
    cam = net.place("камери", 60, 260, mark=cameras_mark)
    packet = net.transition("пакет", 220, 260, delay=3600.0, dist="exp")
    net.loop(cam, packet)
    buf = net.place("буфер", 400, 260)
    net.out(packet, buf, 10)

    free = net.place("вільні канали", 560, 100, mark=CHANNELS)
    proc = net.transition("обробка", 560, 260, delay=2.0, dist="exp")
    net.inp(buf, proc)
    net.inp(free, proc)
    done = net.place("оброблено", 720, 260)
    net.out(proc, done)

    db = net.transition("запис у БД", 880, 260, delay=0.01)
    net.inp(done, db)
    net.out(db, free)
    saved = net.place("збережено", 1040, 260)
    net.out(db, saved)
    return net


def camera_net() -> Net:
    net = Net("Camera")
    cam = net.place("камера", 60, 200, mark=1)
    packet = net.transition("пакет", 220, 200, delay=3600.0, dist="exp")
    net.loop(cam, packet)
    buf = net.place("буфер", 400, 200)
    net.out(packet, buf, 10)
    return net


def server_net() -> Net:
    net = Net("Server")
    buf = net.place("буфер", 60, 260)
    free = net.place("вільні канали", 220, 100, mark=CHANNELS)
    proc = net.transition("обробка", 220, 260, delay=2.0, dist="exp")
    net.inp(buf, proc)
    net.inp(free, proc)
    done = net.place("оброблено", 380, 260)
    net.out(proc, done)
    db = net.transition("запис у БД", 540, 260, delay=0.01)
    net.inp(done, db)
    net.out(db, free)
    saved = net.place("збережено", 700, 260)
    net.out(db, saved)
    return net


def main() -> None:
    camera_net().write(HERE / "camera.pnml")
    server_net().write(HERE / "server.pnml")
    sim = HERE / "out/server_600.pnml"
    build(CAMERAS).write(sim)
    t = 36_000.0
    r = simulate([sim], t, 20)[sim]
    print(f"T_мод = {t:.0f} c, 20 прогонів")
    print(f"середній буфер L = {r.mean['буфер'].mean():.4f} ± {ci95(r.mean['буфер']):.4f}")
    busy = CHANNELS - r.mean["вільні канали"]
    print(f"зайнято каналів = {busy.mean():.2f}, U = {busy.mean() / CHANNELS:.4f}")
    print(f"пропускна здатність = {r.mark['збережено'].mean() / t:.3f} зобр/с")


if __name__ == "__main__":
    main()
