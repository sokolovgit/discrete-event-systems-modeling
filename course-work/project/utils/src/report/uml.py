import subprocess
from html import escape
from pathlib import Path

from report.paths import MEDIA

DRAWIO = "/Applications/draw.io.app/Contents/MacOS/draw.io"
FONT = "fontFamily=Times New Roman;fontSize=12;fontColor=#000000;"
LINE = 15

KIND = {
    "gen": "endArrow=block;endFill=0;endSize=10;",
    "real": "endArrow=block;endFill=0;endSize=10;dashed=1;",
    "assoc": "endArrow=open;endFill=0;",
    "comp": "startArrow=diamondThin;startFill=1;startSize=12;endArrow=open;endFill=0;",
    "aggr": "startArrow=diamondThin;startFill=0;startSize=12;endArrow=open;endFill=0;",
    "dep": "endArrow=open;endFill=0;dashed=1;",
}

Box = tuple[float, float, float, float]


class Diagram:
    def __init__(self) -> None:
        self.cells: list[str] = []
        self.boxes: dict[str, Box] = {}

    def _id(self) -> str:
        return f"c{len(self.cells)}"

    def frame(self, name: str, x: float, y: float, w: float, h: float) -> None:
        style = (
            "shape=folder;tabWidth=80;tabHeight=20;tabPosition=left;html=1;whiteSpace=wrap;"
            "verticalAlign=top;align=left;spacingLeft=8;fillColor=none;" + FONT
        )
        self.cells.append(
            f'<mxCell id="{self._id()}" value="&lt;b&gt;{name}&lt;/b&gt;" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
            'as="geometry"/></mxCell>'
        )

    def box(
        self,
        name: str,
        x: float,
        y: float,
        w: float,
        fields: list[str] | None = None,
        methods: list[str] | None = None,
        stereo: str | None = None,
        stub: bool = False,
        static: bool = False,
    ) -> None:
        head = (f"«{stereo}»<br/>" if stereo else "") + f"<b>{escape(name)}</b>"
        parts = [f'<p style="margin:4px 0 0 0;text-align:center">{head}</p>']
        h = 10 + LINE * (2 if stereo else 1)
        for group, underline in ((fields, False), (methods, static)):
            if group is not None:
                lines = (
                    f"<u>{escape(s.removeprefix('§'))}</u>"
                    if underline or s.startswith("§")
                    else escape(s)
                    for s in group
                )
                body = "<br/>".join(lines)
                parts.append(f'<hr size="1"/><p style="margin:0 0 0 5px">{body}</p>')
                h += 14 + LINE * len(group)
        fill = "#eeeeee" if stub else "#ffffff"
        style = f"verticalAlign=top;align=left;overflow=fill;html=1;fillColor={fill};" + FONT
        self.cells.append(
            f'<mxCell id="{self._id()}" value="{escape("".join(parts))}" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
            'as="geometry"/></mxCell>'
        )
        self.boxes[name] = (x, y, w, h)

    def edge(
        self,
        kind: str,
        pts: list[tuple[float, float]],
        label: str = "",
        at: tuple[float, float] | None = None,
    ) -> None:
        style = "html=1;rounded=0;" + KIND[kind] + FONT
        (sx, sy), *mid, (tx, ty) = pts
        way = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in mid)
        self.cells.append(
            f'<mxCell id="{self._id()}" value="" style="{style}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{sx}" y="{sy}" '
            f'as="sourcePoint"/><mxPoint x="{tx}" y="{ty}" as="targetPoint"/>'
            f'<Array as="points">{way}</Array></mxGeometry></mxCell>'
        )
        if label:
            (px, py), (lx, ly) = pts[-2], pts[-1]
            if at is not None:
                lx, ly = at
            elif ly < py:
                lx, ly = lx + 4, ly + 2
            elif lx > px:
                lx, ly = lx - 64, ly - 18
            elif lx < px:
                lx, ly = lx + 12, ly - 21
            else:
                lx, ly = lx + 4, ly - 22
            self.cells.append(
                f'<mxCell id="{self._id()}" value="{escape(label)}" style="text;html=1;'
                f'fillColor=none;align=left;{FONT}" vertex="1" parent="1"><mxGeometry '
                f'x="{lx}" y="{ly}" width="{7 * len(label)}" height="16" as="geometry"/></mxCell>'
            )

    def left(self, n: str) -> float:
        return self.boxes[n][0]

    def right(self, n: str) -> float:
        x, _, w, _ = self.boxes[n]
        return x + w

    def top(self, n: str) -> float:
        return self.boxes[n][1]

    def bottom(self, n: str) -> float:
        _, y, _, h = self.boxes[n]
        return y + h

    def write(self, path: Path) -> None:
        body = "\n".join(self.cells)
        path.write_text(
            '<mxfile host="drawio"><diagram name="classes" id="classes"><mxGraphModel grid="0" '
            'page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>\n'
            f"{body}\n</root></mxGraphModel></diagram></mxfile>\n"
        )


def engine() -> Diagram:
    d = Diagram()
    d.box("Simulator", 20, 30, 260,
          ["+t: float", "+rng: Random", "-_order: Random",
           "-_calendar: (float, int, Transition, Part)[*]", "-_seq: int"],
          ["+run(until: float)", "-_advance(t: float)", "-_exit_due(): Place[*]",
           "-_exit(tr, part)", "-_enter_all(candidates)", "-_enter(tr)"])  # fmt: skip
    d.box("Net", 320, 30, 175, None, ["+place(name): Place", "+transition(name): Transition"])
    d.box("Observer", 525, 30, 165, None,
          ["+advance(t0, t1)", "+entered(tr, part, t)", "+exited(tr, part, t)",
           "+released(part, t)"])  # fmt: skip
    d.box("Tracer", 525, 200, 165, ["+places: Place[*]"], ["+lines()"])
    d.box("TraceRecord", 525, 330, 165, ["+t: float", "+kind: str", "+transition: str",
                                         "+part: Part", "+marking: int[*]"])  # fmt: skip
    d.box("Place", 20, 330, 180,
          ["+name: str", "+count: int", "+typed: bool", "+/consumers: Transition[*]",
           "-_parts: Part[*]"],
          ["+put(part)", "+take(): Part"])  # fmt: skip
    d.box("Transition", 300, 330, 190,
          ["+name: str", "+priority: int", "+active: int", "+releases_part: bool"],
          ["+enabled(): bool"])  # fmt: skip
    d.box("PartSource", 20, 580, 190, None, ["+__call__(t, rng): Part"], stereo="interface")
    d.box("Part", 20, 710, 150, ["+t_in: float", "+tau: float"])
    d.box("Delay", 325, 580, 200, None, ["+sample(part, rng): float"], stereo="interface")
    d.box("Constant", 230, 710, 120, ["+value: float"])
    d.box("Exponential", 360, 710, 120, ["+mean: float"])
    d.box("FromPart", 490, 710, 120)

    d.edge("assoc", [(d.right("Simulator"), 60), (d.left("Net"), 60)], "+net", at=(286, 36))
    d.edge("assoc", [(125, d.top("Simulator")), (125, 12), (607, 12), (607, d.top("Observer"))],
           "-_observers 0..*", at=(612, 12))  # fmt: skip
    d.edge("gen", [(607, d.top("Tracer")), (607, d.bottom("Observer"))])
    d.edge("comp", [(607, d.bottom("Tracer")), (607, d.top("TraceRecord"))], "+records 0..*",
           at=(612, d.top("TraceRecord") - 18))  # fmt: skip
    d.edge("aggr", [(350, d.bottom("Net")), (350, 312), (110, 312), (110, d.top("Place"))],
           "+places 1..*", at=(115, 313))  # fmt: skip
    d.edge("aggr", [(420, d.bottom("Net")), (420, d.top("Transition"))], "+transitions 1..*",
           at=(425, 314))  # fmt: skip
    d.edge("assoc", [(d.left("Transition"), 365), (d.right("Place"), 365)], "+inputs 1..*",
           at=(206, 343))  # fmt: skip
    d.edge("assoc", [(d.left("Transition"), 410), (d.right("Place"), 410)], "+outputs 1..*",
           at=(206, 388))  # fmt: skip
    d.edge("assoc", [(420, d.bottom("Transition")), (420, d.top("Delay"))], "+delay",
           at=(425, d.top("Delay") - 18))  # fmt: skip
    d.edge("assoc", [(310, d.bottom("Transition")), (310, 610), (d.right("PartSource"), 610)],
           "+source 0..1", at=(216, 592))  # fmt: skip
    d.edge("dep", [(95, d.bottom("PartSource")), (95, d.top("Part"))], "«create»")
    trunk = d.bottom("Delay") + 22
    for name in ("Constant", "Exponential", "FromPart"):
        cx = d.left(name) + 60
        d.edge("real", [(cx, d.top(name)), (cx, trunk), (410, trunk), (410, d.bottom("Delay"))])
    return d


def model() -> Diagram:
    d = Diagram()
    d.frame("spn", 10, 0, 800, 80)
    d.box("PartSource", 145, 30, 110, stub=True)
    d.box("Net", 270, 30, 120, stub=True)
    d.box("Observer", 520, 30, 160, stub=True)
    d.box("Simulator", 700, 30, 100, stub=True)
    d.box("ConveyorParams", 30, 120, 190,
          ["+buffers: int[1..*]", "+lam, t_ob: float", "+t_move, t_ret: float", "+/n: int"],
          ["§+uniform(n, buffer): ConveyorParams"])  # fmt: skip
    d.box("ConveyorNet", 250, 120, 230,
          ["+params: ConveyorParams", "+belt, queues, slots: Place[*]",
           "+free, done: Place[*]", "+returns: Place", "+arrive, to_belt, back: Transition",
           "+accept, process, moves: Transition[*]"])  # fmt: skip
    d.box("ConveyorStats", 500, 120, 210, ["-_m: ConveyorNet", "-_warmup: float"],
          ["+advance(t0, t1)", "+exited(tr, part, t)", "+released(part, t)",
           "+result(): ConveyorResult"])  # fmt: skip
    d.box("Run", 30, 380, 190, ["+seed: int", "+warmup: float", "+duration: float"])
    d.box("conveyor", 270, 380, 210, None,
          ["+build(params): ConveyorNet", "+simulate(params, ...)", "+replications(params, ...)",
           "+run_all(runs, workers)"], stereo="utility", static=True)  # fmt: skip
    d.box("ConveyorResult", 500, 380, 210,
          ["+throughput: float", "+utilization: float[1..*]", "+busy_mean, busy_std: float",
           "+busy_share: float[1..*]", "+queue_mean: float[1..*]",
           "+sojourn_mean, sojourn_std: float", "+returns_mean: float",
           "+in_system_mean: float"],
          ["+row(): dict"])  # fmt: skip
    d.box("NewPart", 30, 590, 190, ["+t_ob: float"], ["+__call__(t, rng): Part"])

    d.edge("assoc", [(330, d.top("ConveyorNet")), (330, d.bottom("Net"))], "+net",
           at=(335, 88))  # fmt: skip
    d.edge("gen", [(600, d.top("ConveyorStats")), (600, d.bottom("Observer"))])
    d.edge("assoc", [(125, d.top("Run")), (125, d.bottom("ConveyorParams"))], "+params",
           at=(130, d.bottom("ConveyorParams") + 4))  # fmt: skip
    d.edge("dep", [(d.left("conveyor"), 420), (d.right("Run"), 420)], "«create»",
           at=(223, 400))  # fmt: skip
    d.edge("dep", [(365, d.top("conveyor")), (365, d.bottom("ConveyorNet"))], "«create»")
    stats_in: list[tuple[float, float]] = [
        (455, d.top("conveyor")),
        (455, 345),
        (540, 345),
        (540, d.bottom("ConveyorStats")),
    ]
    d.edge("dep", stats_in, "«create»")
    d.edge("dep", [(d.right("conveyor"), 450), (d.left("ConveyorResult"), 450)])
    d.edge("dep", [(640, d.bottom("ConveyorStats")), (640, d.top("ConveyorResult"))], "«create»")
    d.edge("dep", [(300, d.bottom("conveyor")), (300, 620), (d.right("NewPart"), 620)], "«create»")
    sim_out = d.bottom("ConveyorResult") + 40
    sim_path = [(430, d.bottom("conveyor")), (430, sim_out), (750, sim_out),
                (750, d.bottom("Simulator"))]  # fmt: skip
    d.edge("dep", sim_path, "«create»", at=(755, d.bottom("Simulator") + 4))
    d.edge("real", [(d.left("NewPart"), 630), (15, 630), (15, 68), (200, 68),
                    (200, d.bottom("PartSource"))])  # fmt: skip
    return d


def export(path: Path) -> None:
    pdf = path.with_suffix(".pdf")
    subprocess.run([DRAWIO, "-x", "-f", "pdf", "--crop", "-o", str(pdf), str(path)],
                   capture_output=True, check=True)  # fmt: skip
    tmp = pdf.with_suffix(".tmp.pdf")
    subprocess.run(["pdftocairo", "-pdf", str(pdf), str(tmp)], check=True)
    tmp.replace(pdf)


if __name__ == "__main__":
    for name, diagram in (("classes-spn", engine()), ("classes-conveyor", model())):
        path = MEDIA / f"{name}.drawio"
        diagram.write(path)
        export(path)
        print(path.with_suffix(".pdf"))
