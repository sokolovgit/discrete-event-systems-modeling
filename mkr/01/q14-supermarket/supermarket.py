import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qn"))
from drawio import block, device, edge, queue, save, text

Y = 300
edge((30, Y), (138, Y))
text(75, Y + 26, "t = exp(2)", w=90)
queue(180, Y, "")
edge((222, Y), (290, Y), arrow=False)
edge((290, 115), (290, 560), arrow=False)


def group(names, ys, prio, t):
    c = sum(ys) / len(ys)
    edge((290, c), (380, c), arrow=False)
    text(335, c - 16, prio, w=30)
    edge((380, ys[0]), (380, ys[-1]), arrow=False)
    edge((520, ys[0]), (520, ys[-1]), arrow=False)
    for n, yy in zip(names, ys, strict=True):
        edge((380, yy), (418, yy), arrow=False)
        device(450, yy, n)
        edge((482, yy), (520, yy), arrow=False)
    edge((520, c), (600, c), arrow=False)
    text(450, ys[-1] + 48, t, w=110)


group(["D₁", "D₂", "D₃"], [40, 115, 190], "2", "t = exp(10)")
group(["D₄", "D₅", "D₆"], [300, 375, 450], "1", "t = exp(10)")

edge((290, 560), (418, 560))
block(340, 560, 180, Y + 35, lx=260, ly=618, below=True)
device(450, 560, "Dк")
text(450, 608, "t = tк", w=90)
edge((482, 560), (600, 560), arrow=False)

edge((600, 115), (600, 560), arrow=False)
edge((600, Y), (690, Y))
save(Path(__file__).with_name("supermarket.drawio"))
