"""Позначки на знімках AnyLogic для звіту: червоні рамки навколо важливого.

Координати рамок – у точках екрана відносно знімка (знімки Retina, 2 пікселі на точку).
Вхід – out/shots/<ім'я>.png, вихід – out/shots/<ім'я>_marked.png.
"""

from pathlib import Path

from PIL import Image, ImageDraw

SHOTS = Path(__file__).resolve().parents[1] / "out" / "shots"
RED = (229, 57, 53)

# (x0, y0, x1, y1) у точках
MARKS: dict[str, list[tuple[float, float, float, float]]] = {
    "p2_service_props": [(800, 216, 1130, 242), (800, 302, 1248, 344), (800, 432, 1130, 458)],
    "p2_select_props": [(800, 214, 1245, 240)],
    "p2_experiment_props": [(800, 260, 1110, 300), (1005, 338, 1148, 362)],
    "p2_experiment_params": [(18, 205, 288, 300), (18, 395, 288, 440)],
    "p4_inspect_all": [
        (1038, 273, 1160, 288),
        (1038, 324, 1188, 339),
        (316, 464, 454, 480),
        (311, 323, 466, 351),
    ],
}
SCALE = {"p4_inspect_all": 1.0}  # вікно моделі знято з тінню: координати – у пікселях 1600-знімка


def opaque(name: str) -> Image.Image:
    """Знімок вікна без прозорої тіні навколо."""
    img = Image.open(SHOTS / f"{name}.png")
    if img.mode == "RGBA":
        alpha = img.getchannel("A").point(lambda a: 255 if a == 255 else 0)
        img = img.crop(alpha.getbbox())
    return img.convert("RGB")


def mark(name: str) -> None:
    img = Image.open(SHOTS / f"{name}.png").convert("RGB")
    k = 2.0 if name not in SCALE else img.width / 1600
    draw = ImageDraw.Draw(img)
    width = max(4, int(img.width / 500))
    for x0, y0, x1, y1 in MARKS[name]:
        draw.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), outline=RED, width=width)
    img.save(SHOTS / f"{name}_marked.png")
    if name in SCALE:
        rgba = Image.open(SHOTS / f"{name}.png")
        box = rgba.getchannel("A").point(lambda a: 255 if a == 255 else 0).getbbox()
        img.crop(box).save(SHOTS / f"{name}_marked.png")


def palette() -> None:
    """Палітра Process Modeling Library: розділ Blocks, рамки навколо використаних блоків."""
    img = Image.open(SHOTS / "raw_palette.png").convert("RGB")
    used = [
        "Source",
        "Delay",
        "Queue",
        "Select Output",
        "Resource Pool",
        "Service",
        "Enter",
        "Time Measure Start",
        "Time Measure End",
    ]
    rows = {
        "Source": 215,
        "Delay": 255,
        "Queue": 275,
        "Select Output": 295,
        "Resource Pool": 455,
        "Service": 515,
        "Enter": 635,
        "Time Measure Start": 795,
        "Time Measure End": 815,
    }
    draw = ImageDraw.Draw(img)
    for name in used:
        y = rows[name] * 2
        draw.rectangle((84, y - 20, 420, y + 20), outline=RED, width=4)
    img.crop((70, 382, 620, 1660)).save(SHOTS / "p1_palette.png")


if __name__ == "__main__":
    palette()
    for n in MARKS:
        mark(n)
    for n in ("p2_run_final", "p3_hier_run", "p5_animation"):
        opaque(n).save(SHOTS / f"{n}_trim.png")
    # фрагменти без порожнього поля: (x0, y0, x1, y1) у пікселях знімка
    crops = {
        "p3_device_type": ("p3_device_type", (500, 360, 1280, 1260)),
        "p3_hier_top": ("p3_hier_run_trim", (76, 132, 2233, 814)),
        "p4_console_crop": ("p4_console", (676, 836, 1552, 1200)),
    }
    for out, (src, box) in crops.items():
        Image.open(SHOTS / f"{src}.png").convert("RGB").crop(box).save(
            SHOTS / f"{out}_crop.png" if out == src else SHOTS / f"{out}.png"
        )
    print("позначки нанесено")
