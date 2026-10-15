"""Мережа МО з трьох СМО у draw.io (білий фон, лекційна нотація)."""

from pathlib import Path
from xml.sax.saxutils import escape

FONT = "fontFamily=Times New Roman;fontSize=16;"
cells: list[str] = []


def _id() -> str:
    return f"c{len(cells) + 2}"


def vertex(x, y, w, h, style, value=""):
    cells.append(
        f'<mxCell id="{_id()}" value="{escape(value)}" style="{style}" vertex="1" parent="1">'
        f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
    )


def edge(*pts, arrow=True, dashed=False):
    style = "endArrow=block;endFill=1;" if arrow else "endArrow=none;"
    style += "dashed=1;" if dashed else ""
    style += "html=1;rounded=0;strokeColor=#000000;strokeWidth=1.5;"
    (sx, sy), *mid, (tx, ty) = pts
    way = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in mid)
    cells.append(
        f'<mxCell id="{_id()}" style="{style}" edge="1" parent="1">'
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{sx}" y="{sy}" as="sourcePoint"/>'
        f'<mxPoint x="{tx}" y="{ty}" as="targetPoint"/><Array as="points">{way}</Array>'
        f"</mxGeometry></mxCell>"
    )


def text(x, y, s, w=60):
    vertex(x - w / 2, y - 12, w, 24, f"text;html=1;align=center;verticalAlign=middle;{FONT}", s)


def queue(x, y, label):
    vertex(
        x - 42,
        y - 35,
        84,
        70,
        "rounded=0;html=1;strokeColor=#000000;strokeWidth=1.5;fillColor=#FFFFFF;",
    )
    for i in range(1, 10):
        xi = x - 42 + 84 * i / 10
        edge((xi, y - 28), (xi, y + 28), arrow=False)
    text(x, y + 52, label)


def device(x, y, label):
    vertex(
        x - 32,
        y - 32,
        64,
        64,
        f"ellipse;html=1;strokeColor=#000000;strokeWidth=1.5;fillColor=#FFFFFF;{FONT}",
        label,
    )


def refusal(x, y):
    edge((x, y), (x - 20, y + 80), dashed=True)
    text(x - 22, y + 98, "відмова", w=80)


Y = 240
edge((30, Y), (138, Y))
text(60, Y + 26, "λ")
queue(180, Y, "l = ∞")
edge((222, Y), (288, Y), arrow=False)
device(320, Y, "K₁")
text(320, Y + 52, "μ₁")

edge((352, Y), (458, Y))
refusal(405, Y)
queue(500, Y, "l = 2")
edge((542, Y), (595, Y), arrow=False)
edge((595, 130), (595, 330), arrow=False)
edge((770, 130), (770, 330), arrow=False)
for yy in (130, Y, 330):
    edge((595, yy), (651, yy), arrow=False)
    device(683, yy, "K₂")
    edge((715, yy), (770, yy), arrow=False)
text(683, 385, "μ₂")

edge((770, Y), (905, Y), arrow=False)
edge((830, Y), (830, 60), (420, 60), (420, 222), (458, 222))
text(855, 100, "0,2")
text(866, 222, "0,8")
refusal(882, Y)
edge((905, 175), (905, 290), arrow=False)
edge((1085, 175), (1085, 290), arrow=False)
for yy in (175, 290):
    edge((905, yy), (963, yy), arrow=False)
    device(995, yy, "K₃")
    edge((1027, yy), (1085, yy), arrow=False)
text(995, 345, "μ₃")
edge((1085, Y), (1175, Y))

xml = (
    '<mxfile><diagram name="СМО"><mxGraphModel background="#FFFFFF" grid="0"><root>'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>'
    + "".join(cells)
    + "</root></mxGraphModel></diagram></mxfile>"
)
Path(__file__).with_name("three_qs.drawio").write_text(xml, encoding="utf-8")
