import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from conveyor import ConveyorParams

from petrinet.layout import build

F = "fontFamily=Times New Roman;fontSize=16;fontColor=#000000;"
R = 20
BAR_W, BAR_H = 8, 44
LBL = {
    "below": "labelPosition=center;verticalLabelPosition=bottom;align=center;verticalAlign=top;",
    "above": "labelPosition=center;verticalLabelPosition=top;align=center;verticalAlign=bottom;",
    "left": (
        "labelPosition=left;verticalLabelPosition=middle;align=right;verticalAlign=middle;"
        "spacingRight=3;"
    ),
    "right": (
        "labelPosition=right;verticalLabelPosition=middle;align=left;verticalAlign=middle;"
        "spacingLeft=3;"
    ),
}


def idx(i: int) -> str:
    return "<i>n</i>" if i == 3 else str(i)


def sym(base: str, i: int | None = None) -> str:
    return f"<i>{base}</i><sub>{idx(i)}</sub>" if i is not None else f"<i>{base}</i>"


PLACE_LABEL = {
    "G": (sym("G"), "left"),
    "A0": (sym("A", 0), "left"),
    "R": (sym("R"), "below"),
}
for i in (1, 2, 3):
    PLACE_LABEL |= {
        f"A{i}": (sym("A", i), "aboveright"),
        f"B{i}": (sym("B", i), "above"),
        f"E{i}": (sym("E", i), "right"),
        f"F{i}": (sym("F", i), "right"),
        f"N{i}": (sym("N", i), "right"),
    }
MARK = {"G": "1"}
for i in (1, 2, 3):
    MARK[f"E{i}"] = f"<i>b</i><sub>{idx(i)}</sub>+1"
    MARK[f"F{i}"] = "1"


BASE = ConveyorParams()


def dec(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def t_label(name: str) -> tuple[str, str, str, str]:
    i = name.split()[1] if name.split()[1:] and name.split()[1].isdigit() else ""
    if name.startswith("Надходження"):
        return "Надходження", dec(1 / BASE.lam), "right", "under_right"
    if name.startswith("На стрічку"):
        return "На стрічку", "0", "left", "under_left"
    if name.startswith("Прийняття"):
        return f"Прийняття {idx(int(i))}", "0<br>1, 1", "above", "belowleft"
    if name.startswith("Обробка"):
        return (
            f"Обробка {idx(int(i))}",
            f"<i>τ</i> ~ exp({dec(BASE.t_ob)})",
            "aboveleft",
            "under_right",
        )
    if name.startswith("Переїзд 2"):
        return "Переїзд 2 → 3", dec(BASE.t_move), "right", "under_right"
    if name.startswith("Переїзд"):
        return "Переїзд 1 → 2", dec(BASE.t_move), "right", "under_right"
    if name.startswith("Повернення"):
        return "Повернення", dec(BASE.t_ret), "left", "under_left"
    return name, "", "right", "right2"


X_A, X_ACC, X_Q, X_PROC, X_F, X_N, X_RET, X_R, X_G = 150, 260, 370, 480, 540, 590, 60, 100, 60
ROWS = {1: 260, 2: 430, 3: 660}


def figure_xy(name: str) -> tuple[float, float]:
    fixed = {"G": (X_G, 70), "Надходження": (X_A, 70), "A0": (X_A, 140), "На стрічку": (X_A, 200),
             "Повернення": (X_RET, ROWS[1] + 85), "R": (X_R, ROWS[1] + 85)}  # fmt: skip
    if name in fixed:
        return fixed[name]
    if name.startswith("Переїзд"):
        return X_A, ROWS[int(name.split()[1].split("→")[0])] + 85
    if name.startswith(("Прийняття", "Обробка")):
        kind, i = name.split()
        return (X_ACC if kind == "Прийняття" else X_PROC), ROWS[int(i)]
    kind, i = name[0], int(name[1:])
    row = ROWS[i]
    return {"A": (X_A, row), "B": (X_Q, row), "E": (X_Q, row + 70), "F": (X_F, row - 62),
            "N": (X_N, row)}[kind]  # fmt: skip


def main(out: Path) -> None:
    net = build(3, [0, 0, 0])
    for x in net.places + net.transitions:
        x.x, x.y = figure_xy(x.name)
    cells: list[str] = []
    ids: dict[str, str] = {}
    pos: dict[str, tuple[float, float, bool]] = {}

    def vertex(cid: str, style: str, x: float, y: float, w: float, h: float, value: str = ""):
        cells.append(
            f'<mxCell id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'as="geometry"/></mxCell>'
        )

    for p in net.places:
        label, side = PLACE_LABEL[p.name]
        pid = f"P_{p.id}"
        ids[p.id] = pid
        pos[p.id] = (p.x, p.y, True)
        vertex(
            pid,
            f"ellipse;html=1;whiteSpace=wrap;fillColor=#ffffff;strokeWidth=1.5;{F}fontSize=13;",
            p.x - R,
            p.y - R,
            2 * R,
            2 * R,
            MARK.get(p.name, ""),
        )
        if label:
            dx, dy, w, h, al = {
                "left": (-R - 52, -10, 48, 20, "right"),
                "right": (R + 4, -10, 48, 20, "left"),
                "below": (-24, R + 2, 48, 20, "center"),
                "above": (-24, -R - 22, 48, 20, "center"),
                "aboveright": (R - 4, -R - 16, 48, 20, "left"),
            }[side]
            vertex(
                f"L_{p.id}",
                f"text;html=1;align={al};verticalAlign=middle;{F}",
                p.x + dx,
                p.y + dy,
                w,
                h,
                label,
            )
    for t in net.transitions:
        tid = f"T_{t.id}"
        ids[t.id] = tid
        horizontal = t.name.startswith(("Переїзд", "На стрічку"))
        w, h = (BAR_H, BAR_W) if horizontal else (BAR_W, BAR_H)
        pos[t.id] = (t.x, t.y, False)
        vertex(
            tid,
            f"rounded=0;html=1;fillColor=#ffffff;strokeColor=#000000;strokeWidth=1.5;{F}",
            t.x - w / 2,
            t.y - h / 2,
            w,
            h,
        )
        name, params, name_at, params_at = t_label(t.name)
        boxes = {
            "above": (t.x - 60, t.y - h / 2 - 22, 120, 20, "center"),
            "aboveleft": (t.x - 122, t.y - 26, 104, 20, "right"),
            "belowleft": (t.x - 64, t.y + h / 2 + 2, 60, 40, "right"),
            "right": (t.x + w / 2 + 6, t.y - 21, 170, 20, "left"),
            "right2": (t.x + w / 2 + 6, t.y - 1, 170, 40, "left"),
            "left": (t.x - w / 2 - 176, t.y - 21, 170, 20, "right"),
            "under_right": (t.x + 5, t.y + h / 2 + 2, 90, 20, "left"),
            "under_left": (t.x - 73, t.y + h / 2 + 2, 68, 20, "right"),
        }
        for key, text, at in (("N", name, name_at), ("D", params, params_at)):
            if not text:
                continue
            x, y, bw, bh, al = boxes[at]
            vertex(
                f"{key}_{t.id}",
                f"text;html=1;align={al};verticalAlign=top;spacing=0;{F}",
                x,
                y,
                bw,
                bh,
                text,
            )

    names = {x.id: x.name for x in net.places + net.transitions}
    for k, a in enumerate(net.arcs):
        style = "html=1;endArrow=block;endFill=1;endSize=6;strokeWidth=1.3;rounded=0;"
        pts = ""
        ns, nd = names[a.source], names[a.target]
        if ns.startswith("F"):
            style += "exitX=0;exitY=0.7;entryX=0;entryY=0.1;"
        elif nd.startswith("F"):
            style += "exitX=1;exitY=0;entryX=0.4;entryY=1;"
        elif ns == "G":
            style += "exitX=1;exitY=0.3;entryX=0;entryY=0.32;"
        elif nd == "G":
            style += "exitX=0;exitY=0.68;entryX=1;entryY=0.7;"
        elif ns == "A3" and nd.startswith("Повернення"):
            style += "edgeStyle=orthogonalEdgeStyle;exitX=0;exitY=0.5;entryX=0.5;entryY=1;"
        elif ns.startswith("Повернення") and nd == "A1":
            style += "edgeStyle=orthogonalEdgeStyle;exitX=0.5;exitY=0;entryX=0;entryY=0.5;"
        elif ns.startswith("Повернення") and nd == "R":
            style += "exitX=1;exitY=0.5;"
        elif ns.startswith("Переїзд 2"):
            style += "dashed=1;dashPattern=4 4;"
        cells.append(
            f'<mxCell id="E{k}" style="{style}" edge="1" parent="1" source="{ids[a.source]}" '
            f'target="{ids[a.target]}"><mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
            f"</mxCell>"
        )
    t23 = next(t for t in net.transitions if t.name.startswith("Переїзд 2"))
    vertex(
        "dots",
        f"text;html=1;align=left;verticalAlign=middle;{F}",
        t23.x + 8,
        t23.y + 42,
        190,
        24,
        "пристрої 3, …, <i>n</i>–1",
    )
    body = "\n".join(cells)
    out.write_text(
        '<mxfile host="drawio"><diagram id="net" name="Мережа"><mxGraphModel grid="1" '
        'gridSize="10" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>\n'
        f"{body}\n</root></mxGraphModel></diagram></mxfile>\n"
    )


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--force"]
    out = Path(args[0])
    if not out.exists() or "--force" in sys.argv:
        main(out)
    if len(args) > 1:
        drawio = "/Applications/draw.io.app/Contents/MacOS/draw.io"
        subprocess.run(
            [
                drawio,
                "-x",
                "-f",
                args[1],
                "--crop",
                "-s",
                "1.4",
                "-o",
                str(out.with_suffix("." + args[1])),
                str(out),
            ],
            capture_output=True,
        )
