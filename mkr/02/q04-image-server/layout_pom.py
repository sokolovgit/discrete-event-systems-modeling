"""Розставляє елементи Петрі-об'єктів у pom.pnml всередині їхніх рамок."""

import sys
from xml.etree import ElementTree as ET

NS = "http://www.pnml.org/version-2009/grammar/pnml"
Q = f"{{{NS}}}"
FRAMES = {
    "Camera ×600": (
        (40, 40, 520, 290),
        {"камера": (110, 180), "пакет": (280, 180), "буфер": (450, 180)},
    ),
    "Server": (
        (620, 40, 780, 290),
        {
            "буфер": (690, 210),
            "вільні канали": (850, 110),
            "обробка": (850, 210),
            "оброблено": (1000, 210),
            "запис у БД": (1150, 210),
            "збережено": (1310, 210),
        },
    ),
}

ET.register_namespace("", NS)
tree = ET.parse(sys.argv[1])
for page in tree.iter(f"{Q}page"):
    name = page.find(f"{Q}name/{Q}text").text
    (x, y, w, h), pos = FRAMES[name]
    obj = page.find(f"{Q}toolspecific/{Q}petriObject")
    obj.attrib.update(x=str(x), y=str(y), width=str(w), height=str(h))
    for el in page:
        label = el.find(f"{Q}name/{Q}text")
        p = el.find(f"{Q}graphics/{Q}position")
        if label is not None and p is not None:
            px, py = pos[label.text]
            p.attrib.update(x=str(px), y=str(py))
tree.write(sys.argv[1], encoding="UTF-8", xml_declaration=True)
