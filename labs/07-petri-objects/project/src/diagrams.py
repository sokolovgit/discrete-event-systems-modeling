"""Схеми для звіту у форматі draw.io: мережа МО в нотації СМО і діаграми зв'язків Петрі-об'єктів.

Файли .drawio лягають у out/diagrams/ і їх можна правити руками; PNG експортує `drawio -x`.
Діаграма зв'язків звіряється з out/*_structure.json, який пише сама модель.
"""

import json
import math
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "out"
R = 18
BAR_W, BAR_H = 8, 40
FONT = "fontFamily=Helvetica;fontSize=13;fontColor=#1a1a1a;"
LINE = "strokeColor=#1a1a1a;strokeWidth=1.5;"


def darker(color: str) -> str:
    rgb = [int(color[i : i + 2], 16) * 0.65 for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c):02x}" for c in rgb)


class Diagram:
    def __init__(self, name: str):
        self.name = name
        self.cells: list[str] = []
        self.frames: list[str] = []
        self.shapes: dict[str, tuple] = {}
        self.owner: dict[str, str] = {}
        self.sharers: dict[str, set[str]] = {}
        self.names: dict[str, str] = {}
        self.n = 2

    def _id(self) -> str:
        self.n += 1
        return f"c{self.n}"

    def _vertex(
        self,
        style: str,
        x: float,
        y: float,
        w: float,
        h: float,
        value: str = "",
        front: bool = True,
    ) -> None:
        cell = (
            f'<mxCell id="{self._id()}" value="{escape(value, {chr(34): "&quot;"})}" '
            f'style="{style}" vertex="1" parent="1"><mxGeometry x="{x:g}" y="{y:g}" '
            f'width="{w:g}" height="{h:g}" as="geometry"/></mxCell>'
        )
        (self.cells if front else self.frames).append(cell)

    def text(
        self,
        x: float,
        y: float,
        value: str,
        align: str = "center",
        valign: str = "middle",
        size: int = 13,
    ) -> None:
        # (x, y) – точка прив'язки: align/valign кажуть, яким краєм текст до неї притиснуто
        w, h = 160, 40
        x0 = {"left": x, "center": x - w / 2, "right": x - w}[align]
        y0 = {"top": y, "middle": y - h / 2, "bottom": y - h}[valign]
        style = (
            f"text;html=1;whiteSpace=nowrap;align={align};verticalAlign={valign};"
            f"{FONT}fontSize={size};"
        )
        self._vertex(style, x0, y0, w, h, value.replace("\n", "<br>"))

    def place(self, key: str, x: float, y: float, tokens: int = 0) -> None:
        self.shapes[key] = ("circle", x, y, R)
        style = f"ellipse;html=1;fillColor=#ffffff;{LINE}{FONT}"
        self._vertex(style, x - R, y - R, 2 * R, 2 * R, str(tokens) if tokens else "")

    def transition(self, key: str, x: float, y: float, horizontal: bool = False) -> None:
        w, h = (BAR_H, BAR_W) if horizontal else (BAR_W, BAR_H)
        self.shapes[key] = ("rect", x, y, w / 2, h / 2)
        self._vertex(
            "rounded=0;html=1;fillColor=#1a1a1a;strokeColor=none;", x - w / 2, y - h / 2, w, h
        )

    def box(
        self, key: str, x: float, y: float, w: float, h: float, style: str, value: str = ""
    ) -> None:
        self.shapes[key] = ("rect", x, y, w / 2, h / 2)
        self._vertex(style, x - w / 2, y - h / 2, w, h, value)

    def circle(self, key: str, x: float, y: float, r: float, value: str) -> None:
        self.shapes[key] = ("circle", x, y, r)
        self._vertex(
            f"ellipse;html=1;fillColor=#ffffff;{LINE}{FONT}", x - r, y - r, 2 * r, 2 * r, value
        )

    def frame(
        self,
        name: str,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        color: str,
        label: tuple[float, float, str, str],
    ) -> None:
        style = (
            f"rounded=0;html=1;fillColor={color};fillOpacity=30;strokeColor={darker(color)};"
            "strokeWidth=1.2;"
        )
        self._vertex(style, x0, y0, x1 - x0, y1 - y0, front=False)
        lx, ly, align, valign = label
        self.text(lx, ly, name.upper(), align, valign, size=12)

    def region(
        self,
        name: str,
        pts: list[tuple[float, float]],
        color: str,
        label: tuple[float, float, str, str] | None,
    ) -> None:
        """Рамка об'єкта ортогональної форми: у перекриття мають потрапити лише спільні позиції."""
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
        coords = ",".join(f"[{(x - x0) / w:.4f},{(y - y0) / h:.4f}]" for x, y in pts)
        style = (
            f"shape=mxgraph.basic.polygon;polyCoords=[{coords}];polyline=0;html=1;"
            f"fillColor={color};fillOpacity=30;strokeColor={darker(color)};strokeWidth=1.2;"
        )
        self._vertex(style, x0, y0, w, h, front=False)
        if label:
            lx, ly, align, valign = label
            self.text(lx, ly, name.upper(), align, valign, size=12)

    def share(self, place: str, owner: str, *sharers: str, name: str | None = None) -> None:
        self.owner[place] = owner
        self.sharers[place] = set(sharers)
        self.names[place] = name or place.split(".")[-1]

    def _end(self, key, toward: tuple[float, float]) -> tuple[float, float]:
        """Точка на межі фігури key, з якої відрізок по осі йде до точки toward."""
        if isinstance(key, tuple):
            return key
        kind, cx, cy, *size = self.shapes[key]
        tx, ty = toward
        vertical = abs(tx - cx) < abs(ty - cy)
        if kind == "circle":
            r = size[0]
            if vertical:
                return tx, cy + math.copysign(math.sqrt(max(r * r - (tx - cx) ** 2, 0)), ty - cy)
            return cx + math.copysign(math.sqrt(max(r * r - (ty - cy) ** 2, 0)), tx - cx), ty
        hw, hh = size
        if vertical:
            return tx, cy + math.copysign(hh, ty - cy)
        return cx + math.copysign(hw, tx - cx), ty

    def _center(self, key) -> tuple[float, float]:
        return key if isinstance(key, tuple) else self.shapes[key][1:3]

    def arc(self, a, b, via=(), off: float = 0, arrow: bool = True, dashed: bool = False) -> None:
        """Дуга з відрізків по осях; off зсуває пряму дугу вбік (пара зустрічних дуг)."""
        ca, cb = self._center(a), self._center(b)
        pts = list(via)
        if pts:
            ta, tb = pts[0], pts[-1]
        elif abs(ca[0] - cb[0]) < abs(ca[1] - cb[1]):
            ta, tb = (cb[0] + off, cb[1]), (ca[0] + off, ca[1])
        else:
            ta, tb = (cb[0], cb[1] + off), (ca[0], ca[1] + off)
        p0, p1 = self._end(a, ta), self._end(b, tb)
        end = "endArrow=block;endFill=1;endSize=7;" if arrow else "endArrow=none;"
        style = f"html=1;rounded=0;{LINE}{end}" + ("dashed=1;" if dashed else "")
        points = "".join(f'<mxPoint x="{x:g}" y="{y:g}"/>' for x, y in pts)
        self.cells.append(
            f'<mxCell id="{self._id()}" style="{style}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{p0[0]:g}" y="{p0[1]:g}" as="sourcePoint"/>'
            f'<mxPoint x="{p1[0]:g}" y="{p1[1]:g}" as="targetPoint"/>'
            f'<Array as="points">{points}</Array></mxGeometry></mxCell>'
        )

    def line(self, *pts: tuple[float, float]) -> None:
        self.arc(pts[0], pts[-1], via=pts[1:-1], arrow=False)

    def check(self, structure: str, focus: str | None = None) -> None:
        """Спільні позиції схеми = спільні позиції моделі (з focus – лише його)."""
        data = json.loads((OUT / structure).read_text())
        want = {
            k.split("|")[0] + "." + k.split("|")[1]: set(v)
            for k, v in data["shared"].items()
            if focus is None or focus == k.split("|")[0] or focus in v
        }
        have = {f"{self.owner[p]}.{self.names[p]}": s for p, s in self.sharers.items()}
        if want != have:
            sys.exit(
                f"{self.name}: схема не збігається з {structure}\n  модель: {want}\n  схема: {have}"
            )

    def save(self) -> Path:
        body = "".join(self.frames + self.cells)
        xml = (
            '<mxfile><diagram name="1"><mxGraphModel grid="0" page="0" math="0" shadow="0">'
            f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root>'
            "</mxGraphModel></diagram></mxfile>\n"
        )
        path = OUT / "diagrams" / f"{self.name}.drawio"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(xml, encoding="utf-8")
        return path


def qn_classic() -> Diagram:
    """Мережа МО в нотації СМО: черга – заштрихований прямокутник, канал – коло."""
    d = Diagram("part1_qn")
    y0, xs, xbus = 100, 520, 140
    rows = {2: 210, 3: 310, 4: 430}
    probs = {2: "0,15", 3: "0,13", 4: "0,30"}

    def queue(key: str, x: float, y: float, open_left: bool) -> None:
        side = "left=0;" if open_left else "right=0;"
        d.box(key, x, y, 54, 34, f"shape=partialRectangle;html=1;fillColor=none;{side}{LINE}")
        for i in range(1, 6):
            lx = x - 27 + i * 9
            d.line((lx, y - 17), (lx, y + 17))

    d.arc((40, y0), (xbus, y0), arrow=False)
    d.text(50, y0 - 8, "t<sub>0</sub> = 2", "left", "bottom")
    queue("Q1", 210, y0, open_left=True)
    d.arc((xbus, y0), "Q1")
    d.circle("K1", 300, y0, 20, "K<sub>1</sub>")
    d.arc("Q1", "K1")
    d.text(300, y0 + 26, "t<sub>1</sub> = 0,6", "center", "top")
    d.arc("K1", (640, y0))
    d.text(632, y0 - 8, "0,42", "right", "bottom")
    d.line((xs, y0), (xs, rows[4]))

    for k in (2, 3):
        y = rows[k]
        queue(f"Q{k}", 440, y, open_left=False)
        d.arc((xs, y), f"Q{k}")
        d.text(xs - 12, y - 8, probs[k], "right", "bottom")
        d.circle(f"K{k}", 350, y, 20, f"K<sub>{k}</sub>")
        d.arc(f"Q{k}", f"K{k}")
        d.text(350, y + 26, f"t<sub>{k}</sub> = {'0,3' if k == 2 else '0,4'}", "center", "top")
        d.arc(f"K{k}", (xbus, y), arrow=False)

    y = rows[4]
    queue("Q4", 440, y, open_left=False)
    d.arc((xs, y), "Q4")
    d.text(xs - 12, y - 8, probs[4], "right", "bottom")
    split, join = 395, 300
    d.line((413, y), (split, y))
    d.line((split, y - 30), (split, y + 30))
    for dy in (-30, 30):
        d.circle(f"K4{dy}", 350, y + dy, 20, "K<sub>4</sub>")
        d.arc((split, y + dy), f"K4{dy}")
        d.arc(f"K4{dy}", (join, y + dy), arrow=False)
    d.line((join, y - 30), (join, y + 30))
    d.text(350, y + 56, "t<sub>4</sub> = 0,1", "center", "top")
    d.arc((join, y), (xbus, y), arrow=False)
    d.line((xbus, y), (xbus, y0))
    return d


def qn_objects() -> Diagram:
    """Діаграма зв'язків Петрі-об'єктів мережі МО."""
    d = Diagram("part1_objects")
    y0, xq, xf, trunk, xt = 300, 240, 440, 500, 560
    rows = {"СМО2": 100, "СМО3": 300, "exit": 420, "СМО4": 560}
    service = {"СМО2": "0,3", "СМО3": "0,4", "СМО4": "0,1"}
    channels = {"СМО2": 1, "СМО3": 1, "СМО4": 2}
    probs = {"СМО2": "0,15", "СМО3": "0,13", "exit": "0,42", "СМО4": "0,30"}

    d.frame("Генератор", 90, 160, 262, 370, "#9e9e9e", (96, 166, "left", "top"))
    d.frame("СМО1", 216, 150, 466, 352, "#b07cc6", (330, 156, "center", "top"))
    d.frame("Розгалуження", 414, 40, 712, 620, "#7fd3e6", (420, 615, "left", "bottom"))
    frames = {
        "СМО2": (-2, 142, "#8fd694"),
        "СМО3": (198, 342, "#f4a6a6"),
        "СМО4": (440, 602, "#f2d16b"),
    }
    for name, (fy0, fy1, color) in frames.items():
        d.frame(name, 654, fy0, 846, fy1, color, (840, fy0 + 4, "right", "top"))

    d.place("Генератор.P1", 140, 210, tokens=1)
    d.transition("Генератор.T1", 140, y0)
    d.arc("Генератор.P1", "Генератор.T1", off=-6)
    d.arc("Генератор.T1", "Генератор.P1", off=6)
    d.text(140, y0 + 24, "exp(2)", "center", "top")

    d.place("СМО1.P1", xq, y0)
    d.share("СМО1.P1", "СМО1", "Генератор", "СМО2", "СМО3", "СМО4")
    d.arc("Генератор.T1", "СМО1.P1")
    d.text(xq + 18, y0 - 20, "черга\nСМО1", "left", "bottom")
    d.place("СМО1.P2", 340, 210, tokens=1)
    d.transition("СМО1.T1", 340, y0)
    d.arc("СМО1.P1", "СМО1.T1")
    d.arc("СМО1.P2", "СМО1.T1", off=-6)
    d.arc("СМО1.T1", "СМО1.P2", off=6)
    d.text(362, 210, "канал", "left", "middle")
    d.text(340, y0 + 24, "0,6", "center", "top")

    d.place("Розгалуження.P1", xf, y0)
    d.share("Розгалуження.P1", "Розгалуження", "СМО1")
    d.arc("СМО1.T1", "Розгалуження.P1")
    for key, y in rows.items():
        t = f"Розгалуження.{key}"
        d.transition(t, xt, y)
        via = [(trunk, y0), (trunk, y)] if y != y0 else []
        d.arc("Розгалуження.P1", t, via=via)
        d.text(xt, y - 22, probs[key], "center", "bottom")

    d.place("Розгалуження.P5", 640, rows["exit"])
    d.arc("Розгалуження.exit", "Розгалуження.P5")
    d.text(640, rows["exit"] + 22, "вихід", "center", "top")

    xq2, xt2 = 680, 760
    tops = {"СМО2": (880, -40), "СМО3": (920, -80)}
    for name in ("СМО2", "СМО3", "СМО4"):
        y = rows[name]
        q, t, ch = f"{name}.P1", f"{name}.T1", f"{name}.P2"
        d.place(q, xq2, y)
        d.share(q, name, "Розгалуження")
        d.arc(f"Розгалуження.{name}", q)
        d.transition(t, xt2, y)
        d.arc(q, t)
        d.place(ch, xt2, y - 70, tokens=channels[name])
        d.arc(ch, t, off=-6)
        d.arc(t, ch, off=6)
        d.text(xt2, y + 24, service[name], "center", "top")
        if name in tops:
            x, top = tops[name]
            d.arc(t, "СМО1.P1", via=[(x, y), (x, top), (xq, top)])
        else:
            d.arc(t, "СМО1.P1", via=[(880, y), (880, 660), (xq, 660)])
    d.check("part1_structure.json")
    return d


COLORS = ["#9e9e9e", "#b07cc6", "#7fd3e6", "#8fd694", "#f4a6a6", "#f2d16b", "#a9b8f0"]


def robots_v1() -> Diagram:
    """Діаграма зв'язків Петрі-об'єктів виробничої системи, варіант 1 (два ряди змійкою)."""
    d = Diagram("part2_objects_v1")
    ya, yb = 150, 380

    d.frame("Надходження", 10, 40, 160, 205, COLORS[0], (14, 44, "left", "top"))
    d.region(
        "Робот 1",
        [(120, 30), (480, 30), (480, 205), (565, 205), (565, 265), (120, 265)],
        COLORS[1],
        (124, 34, "left", "top"),
    )
    d.region(
        "Верстат В1",
        [
            (440, 100),
            (640, 100),
            (640, 205),
            (565, 205),
            (565, 268),
            (515, 268),
            (515, 205),
            (440, 205),
        ],
        COLORS[2],
        (540, 104, "center", "top"),
    )
    d.region(
        "Робот 2",
        [
            (600, 30),
            (600, 205),
            (515, 205),
            (515, 265),
            (620, 265),
            (620, 205),
            (835, 205),
            (835, 245),
            (755, 245),
            (755, 295),
            (835, 295),
            (835, 400),
            (900, 400),
            (900, 30),
        ],
        COLORS[3],
        (604, 34, "left", "top"),
    )
    d.region(
        "Верстат В2",
        [
            (755, 248),
            (805, 248),
            (805, 340),
            (880, 340),
            (880, 425),
            (680, 425),
            (680, 340),
            (755, 340),
        ],
        COLORS[4],
        (780, 421, "center", "bottom"),
    )
    d.region(
        "Робот 3",
        [
            (360, 330),
            (700, 330),
            (700, 250),
            (805, 250),
            (805, 335),
            (725, 335),
            (725, 510),
            (360, 510),
        ],
        COLORS[5],
        (364, 506, "left", "bottom"),
    )

    d.place("Надходження.генератор", 60, 88, tokens=1)
    d.transition("Надходження.T", 60, ya)
    d.arc("Надходження.генератор", "Надходження.T", off=-6)
    d.arc("Надходження.T", "Надходження.генератор", off=6)
    d.text(60, ya + 24, "exp(40)", "center", "top")
    d.place("П", 140, ya)
    d.share("П", "Надходження", "Робот 1", name="деталі в П")
    d.arc("Надходження.T", "П")
    d.text(140, ya - 22, "деталі в П", "center", "bottom")

    def robot(
        k: int, xs: tuple[float, float, float], y: float, loop_y: float, idle_delay: str
    ) -> None:
        g, l, c = (f"Робот {k}.{e}" for e in ("захоплення", "везе", "доставка"))
        free, back, idle = (f"Робот {k}.{e}" for e in ("вільний", "повертається", "холостий"))
        d.transition(g, xs[0], y)
        d.place(l, xs[1], y)
        d.transition(c, xs[2], y)
        d.arc(g, l)
        d.arc(l, c)
        d.place(free, xs[0], loop_y, tokens=1)
        d.transition(idle, xs[1], loop_y)
        d.place(back, xs[2], loop_y)
        d.arc(free, g)
        d.arc(c, back)
        d.arc(back, idle)
        d.arc(idle, free)
        above = loop_y < y
        d.text(
            xs[1],
            loop_y + (-22 if above else 22),
            idle_delay,
            "center",
            "bottom" if above else "top",
        )

    robot(1, (220, 300, 380), ya, 60, "6")
    robot(2, (700, 780, 860), ya, 60, "7")
    robot(3, (620, 540, 460), yb, 470, "5")
    d.text(228, ya + 22, "8±1", "left", "top")
    d.text(714, ya + 22, "8±1", "left", "top")
    d.text(628, yb + 22, "8±1", "left", "top")
    d.text(380, ya + 22, "14±1", "center", "top")
    d.text(852, ya + 22, "15±1", "right", "top")
    d.text(460, yb - 22, "13±1", "center", "bottom")
    d.arc("П", "Робот 1.захоплення")

    d.place("на В1", 460, ya)
    d.share("на В1", "Верстат В1", "Робот 1", name="деталь на В1")
    d.arc("Робот 1.доставка", "на В1")
    d.text(460, ya - 22, "деталь\nна В1", "center", "bottom")
    d.transition("Верстат В1.обробка", 540, ya)
    d.arc("на В1", "Верстат В1.обробка")
    d.text(540, ya + 24, "N(60; 10)", "center", "top")
    d.place("оброблена на В1", 620, ya)
    d.share("оброблена на В1", "Верстат В1", "Робот 2")
    d.arc("Верстат В1.обробка", "оброблена на В1")
    d.text(620, ya - 22, "оброблена\nна В1", "center", "bottom")
    d.arc("оброблена на В1", "Робот 2.захоплення")

    d.place("вільні місця В1", 540, 240, tokens=3)
    d.share("вільні місця В1", "Верстат В1", "Робот 1", "Робот 2")
    d.text(540, 262, "вільні місця В1", "center", "top")
    d.arc("вільні місця В1", "Робот 1.захоплення", via=[(220, 240)])
    d.arc("Робот 2.захоплення", "вільні місця В1", via=[(694, 240)])

    d.place("на В2", 860, yb)
    d.share("на В2", "Верстат В2", "Робот 2", name="деталь на В2")
    d.arc("Робот 2.доставка", "на В2")
    d.text(860, yb + 22, "деталь\nна В2", "center", "top")
    d.transition("Верстат В2.обробка", 780, yb)
    d.arc("на В2", "Верстат В2.обробка")
    d.text(780, yb - 22, "exp(100)", "center", "bottom")
    d.place("оброблена на В2", 700, yb)
    d.share("оброблена на В2", "Верстат В2", "Робот 3")
    d.arc("Верстат В2.обробка", "оброблена на В2")
    d.text(700, yb + 22, "оброблена\nна В2", "center", "top")
    d.arc("оброблена на В2", "Робот 3.захоплення")

    d.place("вільні місця В2", 780, 270, tokens=3)
    d.share("вільні місця В2", "Верстат В2", "Робот 2", "Робот 3")
    d.text(780, 248, "вільні місця В2", "center", "bottom")
    d.arc("вільні місця В2", "Робот 2.захоплення", via=[(706, 270)])
    d.arc("Робот 3.захоплення", "вільні місця В2", via=[(620, 320), (780, 320)])

    d.place("склад", 380, yb)
    d.arc("Робот 3.доставка", "склад")
    d.text(380, yb + 22, "склад", "center", "top")
    d.check("part2_structure_v1.json")
    return d


def robots_v2() -> Diagram:
    """Варіант 2: мережа «Переміщення 2» повністю, інші переміщення – лише рамками.

    Кожну позицію «робот біля X» ділять усі три переміщення, тож повна мережа містить K3,3
    і без перетинів не малюється.
    """
    d = Diagram("part2_objects_v2")
    y, xc, fin, fout = 220, 280, 230, 420
    calls = {"В2": (100, "7"), "В1": (220, "0"), "С": (340, "12")}
    parking = {"В2": (350, 40), "В1": (350, 160), "С": (350, 390)}
    owners = {"В1": "Переміщення 1", "В2": "Переміщення 2", "С": "Переміщення 3"}

    d.frame("Переміщення 2", 30, -40, 755, 500, COLORS[3], (34, -36, "left", "top"))
    d.region(
        "Верстат В1",
        [(20, 190), (100, 190), (100, 490), (20, 490)],
        COLORS[2],
        (60, 330, "center", "middle"),
    )
    d.region(
        "Верстат В2",
        [(660, -30), (750, -30), (750, 250), (660, 250)],
        COLORS[4],
        (705, 120, "center", "middle"),
    )
    d.region(
        "Переміщення 1",
        [
            (320, 15),
            (380, 15),
            (380, 440),
            (390, 440),
            (390, 490),
            (15, 490),
            (15, 440),
            (320, 440),
        ],
        COLORS[1],
        (200, 486, "center", "bottom"),
    )
    d.region(
        "Переміщення 3",
        [(320, -30), (750, -30), (750, 25), (380, 25), (380, 430), (320, 430)],
        COLORS[5],
        (540, -26, "center", "top"),
    )

    d.place("оброблена на В1", 60, y)
    d.share("оброблена на В1", "Верстат В1", "Переміщення 2")
    d.text(60, y - 22, "оброблена\nна В1", "center", "bottom")
    d.transition("заявка", 140, y)
    d.arc("оброблена на В1", "заявка")
    d.place("чекає", 200, y)
    d.arc("заявка", "чекає")
    d.text(200, y + 22, "чекає", "center", "top")

    d.place("їде", 470, y)
    d.text(470, y + 22, "робот\nїде", "center", "top")
    for where, (cy, delay) in calls.items():
        t = f"виклик з {where}"
        d.transition(t, xc, cy)
        d.arc("чекає", t, via=[(fin, y), (fin, cy)] if cy != y else [])
        d.arc(t, "їде", via=[(fout, cy), (fout, y)] if cy != y else [])
        d.text(xc - 8, cy + 6, f"з {where}\n{delay}", "right", "top", size=12)
        px, py = parking[where]
        key = f"робот біля {where}"
        d.place(key, px, py, tokens=1)
        others = {"Переміщення 1", "Переміщення 2", "Переміщення 3"} - {owners[where]}
        d.share(key, owners[where], *others)
        d.text(px, py + 22, f"біля {where}", "center", "top", size=12)
        d.arc(key, t, via=[(xc, py)])

    d.transition("захоплення", 540, y)
    d.arc("їде", "захоплення")
    d.text(548, y + 22, "8±1", "left", "top")
    d.place("везе", 600, y)
    d.arc("захоплення", "везе")
    d.transition("доставка", 640, y)
    d.arc("везе", "доставка")
    d.text(640, y + 22, "15±1", "center", "top")
    d.place("деталь на В2", 705, y)
    d.share("деталь на В2", "Верстат В2", "Переміщення 2")
    d.arc("доставка", "деталь на В2")
    d.text(705, y + 22, "деталь\nна В2", "center", "top")
    d.arc("доставка", "робот біля В2", via=[(640, 40)])

    d.place("вільні місця В1", 60, 460, tokens=3)
    d.share("вільні місця В1", "Верстат В1", "Переміщення 1", "Переміщення 2")
    d.text(60, 438, "вільні місця В1", "left", "bottom", size=12)
    d.arc("захоплення", "вільні місця В1", via=[(540, 460)])
    d.place("вільні місця В2", 705, 0, tokens=3)
    d.share("вільні місця В2", "Верстат В2", "Переміщення 2", "Переміщення 3")
    d.text(705, 22, "вільні місця В2", "center", "top", size=12)
    d.arc("вільні місця В2", "заявка", via=[(140, 0)])
    d.check("part2_structure_v2.json", focus="Переміщення 2")
    return d


def buses() -> Diagram:
    """Маршрут: дві зупинки по боках, кільця мікроавтобусів A (зверху) і B (знизу)."""
    d = Diagram("part3_objects")
    ym, q1, q2, x0, step = 0, 260, 760, 330, 60

    for c, (qx, sign) in {1: (q1, 1), 2: (q2, -1)}.items():
        # зупинка 2 – дзеркальна копія зупинки 1
        gx, px, jx = qx - sign * 210, qx - sign * 140, qx - sign * 70
        name = f"Зупинка {c}"
        outer, inner = qx - sign * 250, qx - sign * 25
        edge = qx + sign * 30
        if c == 1:
            pts = [
                (outer, ym - 115),
                (inner, ym - 115),
                (inner, ym - 30),
                (edge, ym - 30),
                (edge, ym + 115),
                (outer, ym + 115),
            ]
        else:
            pts = [
                (inner, ym - 115),
                (outer, ym - 115),
                (outer, ym + 115),
                (edge, ym + 115),
                (edge, ym - 30),
                (inner, ym - 30),
            ]
        label_x = outer + sign * 4
        d.region(
            name,
            pts,
            COLORS[0] if c == 1 else COLORS[6],
            (label_x, ym - 111, "left" if c == 1 else "right", "top"),
        )
        g, a, pas, j = (f"{name}.{e}" for e in ("генератор", "надходження", "пасажир", "в чергу"))
        d.place(g, gx, ym - 70, tokens=1)
        d.transition(a, gx, ym)
        d.arc(g, a, off=-6)
        d.arc(a, g, off=6)
        d.text(gx, ym + 22, "0,5±0,2", "center", "top", size=12)
        d.place(pas, px, ym)
        d.arc(a, pas)
        d.transition(j, jx, ym)
        d.arc(pas, j)
        q = f"черга {c}"
        d.place(q, qx, ym)
        d.share(q, name, "Мікроавтобус A", "Мікроавтобус B")
        d.arc(j, q)
        d.text(qx, ym - 22, f"черга {c}", "center", "bottom")
        leave, lost = f"{name}.піти", f"{name}.втрачені"
        d.transition(leave, px, ym + 80)
        d.arc(pas, leave)
        d.place(lost, gx, ym + 80)
        d.arc(leave, lost)
        d.text(gx, ym + 102, "втрачені", "center", "top", size=12)
        d.arc(q, leave, via=[(qx, ym + 80)], dashed=True)
        d.text((qx + px) / 2, ym + 76, "30", "center", "bottom", size=12)

    for bus, sign, color, route in (("A", -1, COLORS[3], "20±5"), ("B", 1, COLORS[5], "30±5")):
        near, far = ym + sign * 80, ym + sign * 240
        name = f"Мікроавтобус {bus}"
        edge, tip = ym + sign * 50, ym - sign * 32
        pts = [
            (q1 - 25, ym + sign * 290),
            (q2 + 25, ym + sign * 290),
            (q2 + 25, tip),
            (q2 - 25, tip),
            (q2 - 25, edge),
            (q1 + 25, edge),
            (q1 + 25, tip),
            (q1 - 25, tip),
        ]
        d.region(
            name, pts, color, (q1 - 21, ym + sign * 286, "left", "top" if sign < 0 else "bottom")
        )
        k = lambda e, name=name: f"{name}.{e}"  # noqa: E731
        near_seq = [
            "посадка 1",
            "у салоні 1",
            "рейс 1→2",
            "прибув 2",
            "висадка 2",
            "вільні 2",
            "посадка 2",
        ]
        for i, e in enumerate(near_seq):
            x = x0 + i * step
            (d.transition if e.split()[0] in ("посадка", "рейс", "висадка") else d.place)(
                k(e), x, near
            )
        far_seq = [
            ("у салоні 2", 690),
            ("рейс 2→1", 600),
            ("прибув 1", 510),
            ("висадка 1", 420),
            ("вільні 1", 330),
        ]
        for e, x in far_seq:
            (d.transition if e.split()[0] in ("рейс", "висадка") else d.place)(k(e), x, far)
        start = "вільні 1" if bus == "A" else "вільні 2"
        seq = near_seq + [e for e, _ in far_seq] + ["посадка 1"]
        for a, b in pairwise(seq):
            d.arc(k(a), k(b))
        for e in ("вільні 1", "вільні 2"):
            if e == start:
                d.text(d.shapes[k(e)][1], d.shapes[k(e)][2], "n", "center", "middle")
        d.place(k("перевезено"), 510, ym + sign * 160)
        d.text(
            510, ym + sign * 182, "перевезено", "center", "bottom" if sign < 0 else "top", size=12
        )
        for x in (480, 560):
            d.text(x, ym + sign * 160 - 4, "n", "center", "bottom", size=12)
        for x, yy in ((420, near), (600, near), (645, far), (375, far)):
            outer = yy == near
            dy = -sign * 4 if outer else sign * 4
            d.text(x, yy + dy, "n", "center", "top" if (dy > 0) else "bottom", size=12)
        d.arc(k("рейс 1→2"), k("перевезено"), via=[(450, ym + sign * 160)])
        d.arc(k("рейс 2→1"), k("перевезено"), via=[(600, ym + sign * 160)])
        for e, text in (
            ("рейс 1→2", route),
            ("рейс 2→1", route),
            ("висадка 2", "5±1"),
            ("висадка 1", "5±1"),
        ):
            _, x, yy, *_ = d.shapes[k(e)]
            inward = sign if yy == near else -sign
            d.text(
                x + 8, yy + inward * 22, text, "left", "top" if inward > 0 else "bottom", size=12
            )
        d.arc("черга 1", k("посадка 1"), via=[(x0, ym)])
        d.arc("черга 2", k("посадка 2"), via=[(x0 + 6 * step, ym)])
    d.check("part3_structure.json")
    return d


def conveyor() -> Diagram:
    """Конвеєр: генератор і п'ять пристроїв у ряд, повернення від п'ятого до першого знизу."""
    d = Diagram("part4_objects")
    y, x1, step = 200, 140, 160
    xs = {i: x1 + (i - 1) * step for i in range(1, 6)}

    d.region(
        "Генератор",
        [(20, 85), (100, 85), (100, 165), (168, 165), (168, 245), (20, 245)],
        COLORS[0],
        (24, 89, "left", "top"),
    )
    for i, x in xs.items():
        right = x + 150 if i == 5 else x + 190
        pts = [
            (x - 30, -10),
            (x + 110, -10),
            (x + 110, 140),
            (right, 140),
            (right, 245),
            (x - 30, 245),
        ]
        if i == 5:
            pts = [
                (x - 30, -10),
                (x + 110, -10),
                (x + 110, 140),
                (x + 150, 140),
                (x + 150, 320),
                (x1 - 30, 320),
                (x1 - 30, 170),
                (x1 + 30, 170),
                (x1 + 30, 270),
                (x - 30, 270),
            ]
        d.region(
            f"Пристрій {i}",
            pts,
            COLORS[1 + (i - 1) % 6] if i < 5 else COLORS[6],
            (x + 106, -6, "right", "top"),
        )

    d.place("Генератор.генератор", 60, 130, tokens=1)
    d.transition("Генератор.надходження", 60, y)
    d.arc("Генератор.генератор", "Генератор.надходження", off=-6)
    d.arc("Генератор.надходження", "Генератор.генератор", off=6)
    d.text(60, y + 22, "0,25", "center", "top", size=12)

    for i, x in xs.items():
        here = f"біля пристрою {i}"
        d.place(here, x, y)
        d.text(x, y + 22, f"біля {i}", "center", "top", size=12)
        serve, free, done, move = (
            f"Пристрій {i}.{e}" for e in ("обробка", "вільний", "оброблено", "переїзд")
        )
        d.transition(serve, x, 100)
        d.place(free, x, 20, tokens=1)
        d.place(done, x + 80, 100)
        d.arc(here, serve)
        d.arc(free, serve, off=-6)
        d.arc(serve, free, off=6)
        d.arc(serve, done)
        d.text(x + 8, 122, "exp(1)", "left", "top", size=12)
        d.transition(move, x + 80, y)
        d.arc(here, move)
        d.text(x + 80, y + 22, "5" if i == 5 else "1", "center", "top", size=12)
    d.arc("Генератор.надходження", "біля пристрою 1")
    for i in range(1, 5):
        d.arc(f"Пристрій {i}.переїзд", f"біля пристрою {i + 1}")
    d.arc(
        "Пристрій 5.переїзд",
        "біля пристрою 1",
        via=[(xs[5] + 130, y), (xs[5] + 130, 295), (x1, 295)],
    )
    d.share("біля пристрою 1", "Пристрій 1", "Генератор", "Пристрій 5")
    for i in range(2, 6):
        d.share(f"біля пристрою {i}", f"Пристрій {i}", f"Пристрій {i - 1}")
    d.check("part4_structure.json")
    return d


def export(path: Path) -> None:
    png = path.with_suffix(".png")
    subprocess.run(
        ["drawio", "-x", "-f", "png", "-s", "2", "-b", "16", "-o", str(png), str(path)],
        check=True,
        capture_output=True,
    )
    print(png.relative_to(OUT.parent))


if __name__ == "__main__":
    for build in (qn_classic, qn_objects, robots_v1, robots_v2, buses, conveyor):
        export(build().save())
