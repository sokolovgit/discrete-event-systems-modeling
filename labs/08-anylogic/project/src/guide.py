"""Знімки-підказки для показу на захисті: рамки з номерами кроків, зменшені копії в docs/defense/.

Координати рамок – у точках відносно знімка (знімки Retina, 2 пікселі на точку).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "out" / "guide"
SHOTS = ROOT / "out" / "shots"
OUT = ROOT.parent / "docs" / "defense"
RED = (229, 57, 53)
WIDTH = 1600  # ширина картинки в шпаргалці, пікселів

Box = tuple[float, float, float, float]

# ім'я файлу → (джерело, масштаб px/pt, [(рамка, номер)])
GUIDES: dict[str, tuple[Path, float, list[tuple[Box, str]]]] = {
    "1_overview": (GUIDE / "g1_overview.png", 2, [
        ((5, 82, 305, 420), "1"),
        ((340, 100, 1470, 430), "2"),
        ((365, 845, 440, 940), "3"),
        ((1497, 52, 1785, 100), "4"),
    ]),
    "2_parameter": (GUIDE / "g2_param.png", 2, [
        ((365, 845, 440, 870), "1"),
        ((1500, 192, 1770, 242), "2"),
    ]),
    "3_experiment": (SHOTS / "p2_experiment_params.png", 2, [
        ((18, 205, 288, 300), "1"),
        ((18, 395, 288, 440), "2"),
    ]),
    "4_device1": (SHOTS / "p2_service_props.png", 2, [
        ((584, 230, 654, 284), "1"),
        ((800, 216, 1130, 242), "2"),
        ((800, 302, 1248, 344), "3"),
    ]),
    "4_free1": (SHOTS / "p2_select_props.png", 2, [
        ((590, 162, 646, 212), "1"),
        ((800, 214, 1245, 240), "2"),
    ]),
    "4_move5": (GUIDE / "g4_move5.png", 2, [
        ((1172, 304, 1220, 346), "1"),
        ((1500, 214, 1790, 242), "2"),
    ]),
    "4_pool1": (GUIDE / "g4_pool1.png", 2, [
        ((542, 352, 590, 382), "1"),
        ((1500, 170, 1790, 252), "2"),
    ]),
    "5_run_menu": (GUIDE / "g5_run_menu.png", 2, [
        ((5, 352, 272, 372), "1"),
        ((95, 655, 240, 685), "2"),
    ]),
    "6_animation": (SHOTS / "p5_animation_trim.png", 2, [
        ((20, 838, 380, 876), "1"),
    ]),
    "7_device5": (GUIDE / "g7_device5.png", 2, [
        ((1272, 312, 1420, 380), "1"),
        ((1500, 190, 1790, 242), "2"),
    ]),
}  # fmt: skip

CROPS: dict[str, Box] = {"7_device5": (0, 0, 1800, 620)}

COPIES = {
    "6_inspect": SHOTS / "p4_inspect_all_marked.png",
    "6_console": SHOTS / "p4_console_crop.png",
    "7_device_type": SHOTS / "p3_device_type_crop.png",
}


def font(size: int) -> ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def badge(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, r: int) -> None:
    draw.ellipse((x - r, y - r, x + r, y + r), fill=RED)
    draw.text((x, y), text, fill="white", font=font(int(r * 1.3)), anchor="mm")


def save(img: Image.Image, name: str) -> None:
    if img.width > WIDTH:
        img = img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.Resampling.LANCZOS)
    img.quantize(256, method=Image.Quantize.MEDIANCUT).save(OUT / f"{name}.png", optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (src, k, marks) in GUIDES.items():
        img = Image.open(src).convert("RGB")
        draw = ImageDraw.Draw(img)
        line = max(5, img.width // 450)
        r = max(18, img.width // 110)
        for (x0, y0, x1, y1), label in marks:
            draw.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), outline=RED, width=line)
            badge(draw, x0 * k, y0 * k, label, r)
        if name in CROPS:
            img = img.crop(tuple(round(v * k) for v in CROPS[name]))
        save(img, name)
    for name, src in COPIES.items():
        save(Image.open(src).convert("RGB"), name)
    print(f"підказок: {len(GUIDES) + len(COPIES)} у {OUT}")


if __name__ == "__main__":
    main()
