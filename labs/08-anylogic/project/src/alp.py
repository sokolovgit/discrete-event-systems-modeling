"""Генератор файлів моделей AnyLogic (.alp, AnyLogic 8.9) з описів на Python."""

# ruff: noqa: E501 – елементи XML записано таблицями в один рядок, як у файлах AnyLogic

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from pathlib import Path as FsPath
from xml.sax.saxutils import escape

PML = "com.anylogic.libraries.processmodeling"

# AnyLogic зберігає ці теги в CDATA; інші – звичайним текстом
CDATA = {
    "Action", "ClassName", "Code", "CommandLineArguments", "Condition", "ExecutionMode",
    "Expression", "FillColorCode", "FinalDate", "FinalTime", "GenericParameterLabel",
    "InitialDate", "InitialTime", "ItemName", "JavaPackageName", "LibraryName", "MessageType",
    "ModelTimeUnit", "Name", "PackageName", "StopOption", "Text", "TextCode", "Title", "Type",
    "Unit", "VmArgs",
}  # fmt: skip

_ids = itertools.count(1763800000000)


def new_id() -> int:
    return next(_ids)


class X:
    """Вузол XML: X("Tag", child1, child2, attr=...) або X("Tag", "text")."""

    def __init__(self, tag: str, *children: X | str | int | float | bool | None, **attrs: str):
        self.tag = tag
        self.attrs = attrs
        self.children = [c for c in children if c is not None]

    def render(self, out: list[str]) -> None:
        attrs = "".join(f' {k}="{escape(v)}"' for k, v in self.attrs.items())
        if not self.children:
            out.append(f"<{self.tag}{attrs}/>")
            return
        if len(self.children) == 1 and not isinstance(self.children[0], X):
            v = self.children[0]
            text = str(v).lower() if isinstance(v, bool) else str(v)
            body = f"<![CDATA[{text}]]>" if self.tag in CDATA else escape(text)
            out.append(f"<{self.tag}{attrs}>{body}</{self.tag}>")
            return
        out.append(f"<{self.tag}{attrs}>")
        for c in self.children:
            assert isinstance(c, X), (self.tag, c)
            c.render(out)
        out.append(f"</{self.tag}>")
        out.append("\n" if self.tag in {"ActiveObjectClass", "EmbeddedObject", "Connector"} else "")


def code(v: str | float | int | bool) -> X:
    return X("Code", str(v).lower() if isinstance(v, bool) else str(v))


def code_value(v, unit: str | None = None, unit_class: str = "TimeUnits") -> X:
    if unit is None:
        return X("Value", code(v), Class="CodeValue")
    return X("Value", code(v), X("Unit", unit, Class=unit_class), Class="CodeUnitValue")


def element_head(name: str, x: float, y: float, show_label: bool = True, label=(0, -20)) -> list[X]:
    return [
        X("Id", new_id()),
        X("Name", name),
        X("X", x),
        X("Y", y),
        X("Label", X("X", label[0]), X("Y", label[1])),
        X("PublicFlag", False),
        X("PresentationFlag", True),
        X("ShowLabel", show_label),
    ]


@dataclass
class Block:
    """Блок бібліотеки (EmbeddedObject). params: ім'я → код або (код, одиниця[, клас одиниці])."""

    name: str
    cls: str
    x: float
    y: float
    params: dict[str, object] = field(default_factory=dict)
    package: str = PML
    agent: Agent | None = None  # власний тип агента (ієрархічний блок)
    show_label: bool = True

    def xml(self) -> X:
        ps = []
        for k, v in self.params.items():
            if isinstance(v, Entity):
                value = v.xml()
            elif isinstance(v, tuple):
                value = code_value(*v)
            else:
                value = code_value(v)
            ps.append(X("Parameter", X("Name", k), value))
        generic = None
        if self.agent is not None:
            ref = X("GenericParameterSubstitute", X("GenericParameterSubstituteReference", X("PackageName", self.package), X("ClassName", self.cls), X("ItemName", str(self.agent.generic_id))))  # fmt: skip
            generic = ref
        return X(
            "EmbeddedObject",
            *element_head(self.name, self.x, self.y, show_label=self.show_label),
            X("ActiveObjectClass", X("PackageName", self.package), X("ClassName", self.cls)),
            generic,
            X("Parameters", *ps),
            X("ReplicationFlag", False),
            X("Replication", code(100), Class="CodeValue"),
            X("CollectionType", "ARRAY_LIST_BASED"),
            X("InitialSpeedCode", code(10), X("Unit", "MPS", Class="SpeedUnits"), Class="CodeUnitValue"),
            X("InitialLocationType", "AT_ANIMATION_POSITION"),
            *[X(t, code(0), Class="CodeValue") for t in ("XCode", "YCode", "ZCode", "ColumnCode", "RowCode", "LatitudeCode", "LongitudeCode")],
            X("LocationNameCode", code('""'), Class="CodeValue"),
            X("InitializationType", "SPECIFIED_NUMBER"),
            X("InitializationDatabaseTableQuery", X("TableReference")),
            X("InitializationDatabaseType", "ONE_AGENT_PER_DATABASE_RECORD"),
            X("QuantityColumn"),
        )  # fmt: skip


def _embedded_tail(init: str = "SPECIFIED_NUMBER", replication: bool = False) -> list[X]:
    return [
        X("ReplicationFlag", replication),
        X("Replication", code(100), Class="CodeValue"),
        X("CollectionType", "ARRAY_LIST_BASED"),
        X("InitialSpeedCode", code(10), X("Unit", "MPS", Class="SpeedUnits"), Class="CodeUnitValue"),
        X("InitialLocationType", "AT_ANIMATION_POSITION"),
        *[X(t, code(0), Class="CodeValue") for t in ("XCode", "YCode", "ZCode", "ColumnCode", "RowCode", "LatitudeCode", "LongitudeCode")],
        X("LocationNameCode", code('""'), Class="CodeValue"),
        X("InitializationType", init),
        X("InitializationDatabaseTableQuery", X("TableReference")),
        X("InitializationDatabaseType", "ONE_AGENT_PER_DATABASE_RECORD"),
        X("QuantityColumn"),
    ]  # fmt: skip


@dataclass
class Entity:
    """Значення параметра newEntity блока Source: агент власного типу."""

    package: str
    cls: str

    def xml(self) -> X:
        return X(
            "Value",
            X("IsAgentEntity", True),
            X(
                "EntityEmbeddedObject",
                X("ActiveObjectClass", X("PackageName", self.package), X("ClassName", self.cls)),
                X("Parameters"),
                *_embedded_tail("LOAD_FROM_DATABASE", replication=True),
            ),
            Class="EntityCodeValue",
        )


@dataclass
class Port:
    """Порт типу агента: через нього агенти входять у підмодель і виходять з неї."""

    name: str
    x: float
    y: float
    id: int = field(default_factory=new_id)

    def xml(self) -> X:
        head = element_head(self.name, self.x, self.y, show_label=False, label=(10, 0))
        head[0] = X("Id", self.id)
        head[5] = X("PublicFlag", True)
        return X(
            "Port",
            *head,
            X("IncomingMessageType", "Object"),
            X("OutgoingMessageType", "Object"),
            X("CustomPort", False),
        )


@dataclass
class Param:
    """Параметр типу агента (задається для кожного екземпляра)."""

    name: str
    type: str
    default: str
    x: float = 0
    y: float = 0

    def xml(self) -> X:
        return X(
            "Variable",
            *element_head(self.name, self.x, self.y, label=(10, 0)),
            X(
                "Properties",
                X("Type", self.type),
                X("UnitType", "NONE"),
                X("SdArray", False),
                X("DefaultValue", code(self.default), Class="CodeValue"),
                X(
                    "ParameterEditor",
                    X("Id", new_id()),
                    X("Label", self.name),
                    X("EditorContolType", "TEXT_BOX"),
                    X("MinSliderValue", 0),
                    X("MaxSliderValue", 100),
                    X("DelimeterType", "NO_DELIMETER"),
                ),
                SaveInSnapshot="true",
                ModificatorType="STATIC",
            ),
            Class="Parameter",
        )


@dataclass
class Link:
    """З'єднання src.src_port → dst.dst_port; кінцем може бути і порт самого агента."""

    src: Block | Port
    src_port: str
    dst: Block | Port
    dst_port: str
    via: list[tuple[float, float]] = field(default_factory=list)  # проміжні точки (абсолютні)


@dataclass
class Var:
    name: str
    type: str
    init: str
    x: float = 0
    y: float = 0


@dataclass
class Event:
    name: str
    action: str
    at: str  # момент (once) або перше спрацювання (cyclic), хв
    every: str | None = None  # період для циклічної події, хв
    x: float = 0
    y: float = 0


@dataclass
class Text:
    name: str
    x: float
    y: float
    text: str = ""
    dynamic: str | None = None  # Java-вираз, що обчислюється під час прогону
    size: int = 14
    bold: bool = False
    color: int = -16777216
    icon: bool = False


def rgb(r: int, g: int, b: int) -> int:
    """Колір AnyLogic: ARGB як знакове 32-бітне ціле."""
    v = (0xFF << 24) | (r << 16) | (g << 8) | b
    return v - (1 << 32)


def _shape_head(name: str, x: float, y: float, icon: bool = False) -> list[X]:
    head = element_head(name, x, y, show_label=False, label=(10, 0))
    head[5] = X("PublicFlag", True)
    return [*head, X("DrawMode", "SHAPE_DRAW_2D3D"), X("EmbeddedIcon", icon)]


def _fill(fill: int | None, fill_code: str | None) -> list[X]:
    out = [X("FillColor", fill) if fill is not None else X("FillColor")]
    if fill_code:
        out.append(X("FillColorCode", fill_code))
    return out


@dataclass
class Rect:
    name: str
    x: float
    y: float
    w: float
    h: float
    fill: int | None = None
    fill_code: str | None = None
    line: int = -16777216
    line_width: int = 1
    dashed: bool = False
    icon: bool = False

    def xml(self) -> X:
        return X(
            "Rectangle",
            *_shape_head(self.name, self.x, self.y, self.icon),
            X("Z", 0), X("ZHeight", 10), X("LineWidth", self.line_width), X("LineColor", self.line),
            X("LineMaterial", "null"), X("LineStyle", "DASHED" if self.dashed else "SOLID"),
            X("Width", self.w), X("Height", self.h), X("Rotation", 0.0),
            *_fill(self.fill, self.fill_code),
            X("FillMaterial", "null"),
        )  # fmt: skip


@dataclass
class Oval:
    name: str
    x: float
    y: float
    r: float
    fill: int | None = None
    fill_code: str | None = None
    line: int = -16777216
    icon: bool = False

    def xml(self) -> X:
        return X(
            "Oval",
            *_shape_head(self.name, self.x, self.y, self.icon),
            X("Z", 0), X("ZHeight", 10), X("LineWidth", 1), X("LineColor", self.line),
            X("LineMaterial", "null"), X("LineStyle", "SOLID"),
            X("RadiusX", self.r), X("RadiusY", self.r), X("Rotation", 0.0),
            *_fill(self.fill, self.fill_code),
            X("FillMaterial", "null"),
        )  # fmt: skip


@dataclass
class Path:
    """Шлях мережі розмітки: агенти Delay рухаються ним протягом затримки."""

    name: str
    points: list[tuple[float, float]]  # абсолютні координати
    color: int = -14774017
    width: int = 2

    def xml(self) -> X:
        x0, y0 = self.points[0]
        pts = []
        for x, y in self.points:
            pts += [X("Point", X("X", x - x0), X("Y", y - y0), X("Z", 0))] * 3
        return X(
            "Path",
            *_shape_head(self.name, x0, y0)[:-1],
            X("Z", 0), X("LineColor", self.color), X("LineMaterial", "null"), X("LineWidth", self.width),
            X("PathType", "line"),
            X("Width", X("Value", "1", Class="Double"), X("Unit", "METER", Class="LengthUnits"), Class="UnitValue"),
            X("Points", *pts),
            X("Bidirectional", True),
            X("SpeedLimit", False),
            X("SpeedLimitValue", code("10.0"), X("Unit", "MPS", Class="SpeedUnits"), Class="CodeUnitValue"),
            X("LimitNumberOfTransporters", False),
            X("LimitNumberOfTransportersValue", 10),
        )  # fmt: skip


@dataclass
class Area:
    """Прямокутний вузол мережі розмітки: місце, де агенти стоять під час обслуговування."""

    name: str
    x: float
    y: float
    w: float
    h: float
    color: int = -14774017

    def xml(self) -> X:
        return X(
            "RectangleNode",
            *_shape_head(self.name, self.x, self.y)[:-1],
            X("Z", 0),
            X(
                "EmbeddedObject",
                X("Id", new_id()),
                X("ActiveObjectClass", X("PackageName", "com.anylogic.libraries.modules.markup_descriptors"), X("ClassName", "AreaNodeDescriptor")),
                X("Parameters"),
                *_embedded_tail(),
            ),
            X("LineColor", self.color), X("FillColor"), X("LineWidth", 1),
            X("LineMaterial", "null"), X("FillMaterial", "null"), X("LineStyle", "DASHED"),
            X("AttractorsLayout", "random"), X("Sloped", False),
            X("Width", self.w), X("Height", self.h), X("Rotation", 0.0),
        )  # fmt: skip


@dataclass
class Network:
    items: list[Path | Area]

    def xml(self) -> X:
        return X(
            "Network",
            *_shape_head("network", 0, 0)[:-1],
            X("Presentation", *[i.xml() for i in self.items]),
        )


@dataclass
class Series:
    title: str
    expr: str
    color: int


@dataclass
class TimePlot:
    name: str
    x: float
    y: float
    series: list[Series]
    window: float = 60
    w: float = 520
    h: float = 240
    step: float = 0.1

    def xml(self) -> X:
        unit = lambda tag, v: X(  # noqa: E731
            tag, code(v), X("Unit", "MINUTE", Class="TimeUnits"), Class="CodeUnitValue"
        )
        return X(
            "TimePlot",
            *element_head(self.name, self.x, self.y, show_label=False, label=(10, 0))[:5],
            X("PublicFlag", True), X("PresentationFlag", True), X("ShowLabel", False),
            X("AutoUpdate", True), X("OccurrenceAtTime", True), X("OccurrenceDate", 1763800000000),
            unit("OccurrenceTime", 0), unit("RecurrenceCode", self.step),
            X("EmbeddedIcon", False), X("Width", self.w), X("Height", self.h),
            X("BackgroundColor"), X("BorderColor"),
            X("ChartArea", X("XOffset", 50), X("YOffset", 30), X("Width", self.w - 70), X("Height", self.h - 90),
              X("BackgroundColor", -1), X("BorderColor", -16777216), X("GridColor", -12566464)),
            X("Legend", X("Place", "SOUTH"), X("TextColor", -16777216), X("Size", 30)),
            X("Labels", X("HorLabelsPosition", "DEFAULT"), X("VerLabelsPosition", "DEFAULT"), X("TextColor", -12566464)),
            X("ShowLegend", True), X("TimeWindowsMovementType", "MOVEMENT_WITH_DATA"),
            X("TimeWindowUnits", "MODEL_TIME_UNIT"),
            X("VerScaleFromExpression", "0"), X("VerScaleToExpression", "1"), X("VerScaleType", "AUTO"),
            X("DrawLine", True), X("Interpolation", "STEP"),
            *[
                X("DatasetExpression", X("Title", s.title), X("Expression", f"{self.name}_ds{k}"), X("Color", s.color),
                  X("Expression2", s.expr), X("Expression2Flag", True), X("PointStyle", "NONE"), X("LineWidth", 1.5))
                for k, s in enumerate(self.series)
            ],
            X("SamplesToKeep", int(self.window / self.step) + 10),
            X("TimeWindowExpression", str(self.window)),
            X("FillAreaUnderLine", False), X("LabelFormat", "MODEL_TIME_UNITS"),
        )  # fmt: skip


@dataclass
class Agent:
    name: str
    blocks: list[Block] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    variables: list[Var] = field(default_factory=list)
    params: list[Param] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    ports: list[Port] = field(default_factory=list)
    texts: list[Text] = field(default_factory=list)
    shapes: list = field(default_factory=list)  # Rect, Oval, TimePlot, Network
    id: int = field(default_factory=new_id)
    generic_id: int = field(default_factory=new_id)


def _endpoint(side: str, package: str, owner: str, end: Block | Port, port: str) -> list[X]:
    if isinstance(end, Port):
        return [X(f"{side}Id", end.id)]
    return [
        X(f"{side}EmbeddedObjectReference", X("PackageName", package), X("ClassName", owner), X("ItemName", end.name)),
        X(f"{side}ConnectableItemReference", X("PackageName", end.package), X("ClassName", end.cls), X("ItemName", port)),
    ]  # fmt: skip


def _connector(package: str, owner: str, link: Link) -> X:
    s, d = link.src, link.dst
    pts = [(s.x, s.y), *link.via, (d.x, d.y)]
    return X(
        "Connector",
        *element_head(f"c{new_id()}", s.x, s.y, show_label=False, label=(10, 0)),
        *_endpoint("Source", package, owner, s, link.src_port),
        *_endpoint("Target", package, owner, d, link.dst_port),
        X("Points", *[X("Point", X("X", x - s.x), X("Y", y - s.y)) for x, y in pts]),
    )


def _variable(v: Var) -> X:
    return X(
        "Variable",
        *element_head(v.name, v.x, v.y, label=(10, 0)),
        X(
            "Properties",
            X("Type", v.type),
            X("InitialValue", code(v.init), Class="CodeValue"),
            SaveInSnapshot="true", Constant="false", AccessType="public", StaticVariable="false",
        ),
        Class="PlainVariable",
    )  # fmt: skip


def _event(e: Event) -> X:
    def t(tag: str, v: str) -> X:
        return X(tag, code(v), X("Unit", "MINUTE", Class="TimeUnits"), Class="CodeUnitValue")

    return X(
        "Event",
        *element_head(e.name, e.x, e.y, label=(10, 0)),
        X(
            "Properties",
            t("Timeout", e.at),
            X("Rate", code(1), X("Unit", "PER_MINUTE", Class="RateUnits"), Class="CodeUnitValue"),
            X("OccurrenceAtTime", True),
            X("OccurrenceDate", 1763800000000),
            t("OccurrenceTime", e.at),
            t("RecurrenceCode", e.every or e.at),
            X("Condition", "false"),
            TriggerType="timeout", Mode="cyclic" if e.every else "occuresOnce",
        ),
        X("Action", e.action),
    )  # fmt: skip


def _text(t: Text) -> X:
    return X(
        "Text",
        *_shape_head(t.name, t.x, t.y, t.icon)[:-2],
        X("DrawMode", "SHAPE_DRAW_2D3D"),
        X("EmbeddedIcon", t.icon),
        X("Z", 0),
        X("Rotation", 0.0),
        X("Color", t.color),
        X("Text", t.text),
        *([X("TextCode", t.dynamic)] if t.dynamic else []),
        X("Font", X("Name", "SansSerif"), X("Size", t.size), X("Style", 1 if t.bold else 0)),
        X("Alignment", "LEFT"),
    )


def _agent_props() -> list[X]:
    unit = lambda tag, v, u, c: X(tag, code(v), X("Unit", u, Class=c), Class="CodeUnitValue")  # noqa: E731
    return [
        X(
            "AgentProperties",
            X("SpaceType", "CONTINUOUS"),
            X("EnvironmentDefinesInitialLocation", True),
            X("RotateAnimationTowardsMovement", True),
            X("RotateAnimationVertically", False),
            unit("VelocityCode", 10, "MPS", "SpeedUnits"),
            *[unit(t, 1, "METER", "LengthUnits") for t in ("PhysicalLength", "PhysicalWidth", "PhysicalHeight")],
        ),
        X(
            "EnvironmentProperties",
            X("EnableSteps", False),
            unit("StepDurationCode", 1.0, "MINUTE", "TimeUnits"),
            X("SpaceType", "CONTINUOUS"),
            X("WidthCode", "500"), X("HeightCode", "500"), X("ZHeightCode", "0"),
            X("ColumnsCountCode", "100"), X("RowsCountCode", "100"),
            X("NeigborhoodType", "MOORE"),
            X("LayoutType", "USER_DEF"), X("LayoutTypeApplyOnStartup", True),
            X("NetworkType", "USER_DEF"), X("NetworkTypeApplyOnStartup", True),
            X("ConnectionsPerAgentCode", "2"), X("ConnectionsRangeCode", "50"),
            X("NeighborLinkFractionCode", "0.95"), X("MCode", "10"),
        ),
        X(
            "DatasetsCreationProperties",
            X("AutoCreate", False),
            X("OccurrenceAtTime", True),
            X("OccurrenceDate", 1763800000000),
            unit("OccurrenceTime", 0, "MINUTE", "TimeUnits"),
            unit("RecurrenceCode", 1, "MINUTE", "TimeUnits"),
        ),
    ]  # fmt: skip


def _agent_class(a: Agent, package: str) -> X:
    level_id = new_id()
    links_id = new_id()
    return X(
        "ActiveObjectClass",
        X("Id", a.id),
        X("Name", a.name),
        X("ClientAreaTopLeft", X("X", 0), X("Y", 0)),
        X("Generic", False),
        X(
            "GenericParameter",
            X("Id", a.generic_id),
            X("Name", f"gp{a.generic_id}"),
            X("GenericParameterValue", code("T extends Agent"), Class="CodeValue"),
            X("GenericParameterLabel", "Generic parameter:"),
        ),
        X("FlowChartsUsage", "ENTITY"),
        X("SamplesToKeep", 100),
        X("LimitNumberOfArrayElements", False),
        X("ElementsLimitValue", 100),
        X("MakeDefaultViewArea", True),
        X("SceneGridColor"),
        X("SceneBackgroundColor"),
        X("SceneSkybox", "null"),
        *_agent_props(),
        X(
            "ScaleRuler",
            *element_head("scale", 0, -150, show_label=False),
            X("DrawMode", "SHAPE_DRAW_2D3D"), X("Length", 100), X("Rotation", 0),
            X("ScaleType", "BASED_ON_LENGTH"), X("ModelLength", 10), X("LengthUnits", "METER"),
            X("Scale", 10), X("InheritedFromParentAgentType", True),
        ),
        X("CurrentLevel", level_id),
        X("ConnectionsId", links_id),
        X("Variables", *[p.xml() for p in a.params], *[_variable(v) for v in a.variables]),
        X("Events", *[_event(e) for e in a.events]),
        X("Ports", *[p.xml() for p in a.ports]),
        X("Connectors", *[_connector(package, a.name, link) for link in a.links]),
        X(
            "AgentLinks",
            X(
                "AgentLink",
                X("Id", links_id),
                *element_head("connections", 50, -50, label=(15, 0))[1:],
                X("HandleReceiveInConnections", False),
                X("AgentLinkType", "COLLECTION_OF_LINKS"),
                X("AgentLinkBidirectional", True),
                X("MessageType", "Object"),
                X("LineStyle", "SOLID"),
                X("LineWidth", 1),
                X("LineColor", -16777216),
                X("LineZOrder", "UNDER_AGENTS"),
                X("LineArrow", "NONE"),
                X("LineArrowPosition", "END"),
            ),
        ),
        X("EmbeddedObjects", *[b.xml() for b in a.blocks]),
        X(
            "Presentation",
            X(
                "Level",
                X("Id", level_id),
                *element_head("level", 0, 0)[1:],
                X("DrawMode", "SHAPE_DRAW_2D3D"), X("Z", 0), X("LevelVisibility", "ALWAYS_SHOW"),
                X("Presentation", *[s.xml() for s in a.shapes], *[_text(t) for t in a.texts]),
            ),
        ),
    )  # fmt: skip


def _time_props(final: float) -> X:
    return X(
        "ModelTimeProperties",
        X("StopOption", "Stop at specified time"),
        X("InitialDate", "1763856000000"),
        X("InitialTime", "0.0"),
        X("FinalDate", "1763856000000"),
        X("FinalTime", str(final)),
    )


@dataclass
class Experiment:
    name: str
    final_time: float
    realtime: bool = False  # False – віртуальний час (найшвидше)
    scale: float = 1.0  # модельних хвилин за секунду в реальному часі
    seed: int = 1

    def xml(self, model_name: str, main: Agent) -> X:
        mode = "realTimeScaled" if self.realtime else "virtualTime"
        return X(
            "SimulationExperiment",
            X("Id", new_id()), X("Name", self.name),
            X("ClientAreaTopLeft", X("X", 0), X("Y", 0)),
            X("CommandLineArguments", ""), X("MaximumMemory", 2048),
            X("RandomNumberGenerationType", "fixedSeed"),
            X("CustomGeneratorCode", "new Random()"),
            X("SeedValue", self.seed),
            X("SelectionModeForSimultaneousEvents", "LIFO"),
            X("VmArgs", ""), X("LoadRootFromSnapshot", False),
            X("Presentation"), X("Parameters"),
            X(
                "PresentationProperties",
                X("EnableZoomAndPanning", True), X("ExecutionMode", mode),
                X("Title", f"{model_name} : {self.name}"),
                X("EnableDeveloperPanel", True), X("ShowDeveloperPanelOnStart", False),
                X("RealTimeScale", str(self.scale)),
            ),
            _time_props(self.final_time),
            X("BypassInitialScreen", True),
            ActiveObjectClassId=str(main.id),
        )  # fmt: skip


def model(name: str, package: str, agents: list[Agent], experiments: list[Experiment]) -> str:
    main = agents[0]
    first = experiments[0]
    mode = "realTimeScaled" if first.realtime else "virtualTime"
    m = X(
        "Model",
        X("Id", new_id()),
        X("Name", name),
        X("EngineVersion", 6),
        X("JavaPackageName", package),
        X("ModelTimeUnit", "Minute"),
        X("ActiveObjectClasses", *[_agent_class(a, package) for a in agents]),
        X("DifferentialEquationsMethod", "EULER"),
        X("MixedEquationsMethod", "RK45_NEWTON"),
        X("AlgebraicEquationsMethod", "MODIFIED_NEWTON"),
        X("AbsoluteAccuracy", "1.0E-5"),
        X("FixedTimeStep", "0.01"),
        X("RelativeAccuracy", "1.0E-5"),
        X("TimeAccuracy", "1.0E-5"),
        X("Frame", X("Width", 1400), X("Height", 800)),
        X("Database", X("Logging", False), X("AutoExport", False), X("ShutdownCompact", False), X("ImportSettings"), X("ExportSettings")),
        X(
            "RunConfiguration",
            X("Id", new_id()), X("Name", "RunConfiguration"), X("MaximumMemory", 2048),
            _time_props(first.final_time),
            X(
                "AnimationProperties",
                X("StopNever", True), X("ExecutionMode", mode), X("RealTimeScale", "1.0"),
                X("EnableZoomAndPanning", True), X("EnableDeveloperPanel", False), X("ShowDeveloperPanelOnStart", False),
            ),
            X("Inputs"), X("Outputs"),
            ActiveObjectClassId=str(main.id),
        ),
        X("Experiments", *[e.xml(name, main) for e in experiments]),
        X("RequiredLibraryReference", X("LibraryName", PML), X("VersionMajor", 8), X("VersionMinor", 0), X("VersionBuild", 5)),
        X("RequiredLibraryReference", X("LibraryName", "com.anylogic.libraries.modules.markup_descriptors"), X("VersionMajor", 1), X("VersionMinor", 0), X("VersionBuild", 0)),
    )  # fmt: skip
    out: list[str] = ['<?xml version="1.0" encoding="UTF-8"?>\n']
    ws = X(
        "AnyLogicWorkspace",
        m,
        WorkspaceVersion="1.9",
        AnyLogicVersion="8.9.10.202609221911",
        AlpVersion="8.9.5",
    )
    ws.render(out)
    return "".join(out) + "\n"


def save(text: str, path: FsPath) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
