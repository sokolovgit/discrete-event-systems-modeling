"""Примітиви мереж МО для draw.io: черга, пристрій, лінії, відмова, блокування."""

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


def block(x, y, sx, sy, label="B(S,t)", lx=None, ly=None, below=False, level=None):
    vertex(x - 9, y - 11, 18, 22, "triangle;html=1;fillColor=#808080;strokeColor=#000000;")
    d = 40 if below else -40
    via = level if level is not None else y + d
    edge((sx, sy), (sx, via), (x, via), (x, y + d / 40 * 12), dashed=True)
    text(lx or x - 60, ly or y - 55, label, w=80)


def save(path, export=True):
    import subprocess

    xml = (
        '<mxfile><diagram name="СМО"><mxGraphModel background="#FFFFFF" grid="0"><root>'
        '<mxCell id="0"/><mxCell id="1" parent="0"/>'
        + "".join(cells)
        + "</root></mxGraphModel></diagram></mxfile>"
    )
    path = Path(path)
    path.write_text(xml, encoding="utf-8")
    if export:
        subprocess.run(
            [
                "/Applications/draw.io.app/Contents/MacOS/draw.io",
                "-x",
                "-f",
                "png",
                "--scale",
                "2",
                "--border",
                "20",
                "-o",
                str(path.with_suffix(".png")),
                str(path),
            ],
            check=True,
            capture_output=True,
        )
