import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qn"))
from drawio import block, device, edge, queue, save, text

Y = 130
B = 430


def group(x, names, t, bus_l, bus_r):
    ys = [Y - 75, Y, Y + 75]
    edge((bus_l, ys[0]), (bus_l, ys[-1]), arrow=False)
    edge((bus_r, ys[0]), (bus_r, ys[-1]), arrow=False)
    for n, yy in zip(names, ys, strict=True):
        edge((bus_l, yy), (x - 32, yy), arrow=False)
        device(x, yy, n)
        edge((x + 32, yy), (bus_r, yy), arrow=False)
    text(x, ys[-1] + 50, t, w=110)


queue(170, Y, "резерв (1)")
edge((212, Y), (330, Y))
block(260, Y, 590, Y - 107, lx=425, ly=-12, level=5)
group(400, ["З₁", "З₂", "З₃"], "t = 0,5", 330, 470)
edge((470, Y), (520, Y), arrow=False)
group(590, ["Р₁", "Р₂", "Р₃"], "t = exp(30)", 520, 660)
edge((660, Y), (740, Y), (740, B), (632, B))

queue(590, B, "черга на ТО")
edge((548, B), (432, B), arrow=False)
device(400, B, "М")
text(400, B + 52, "t = exp(15)", w=110)
edge((368, B), (60, B), (60, Y), (128, Y))
save(Path(__file__).with_name("robots.drawio"))
