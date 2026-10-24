# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Запустити команду в окремому вікні Terminal.app і зняти вікно у фоні (`screencapture -l`).

    uv run tools/termshot.py open                    # нове вікно в теці project, друкує id
    uv run tools/termshot.py step OUT.png CMD [-b REGEX ...]
    uv run tools/termshot.py close

-b обводить червоною рамкою рядок вікна, у якому знайдено REGEX (перше входження).
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

COLS, ROWS = 100, 34
PROJECT = Path(__file__).resolve().parent.parent
STATE = Path(__file__).with_name(".termshot.json")
RED = (229, 56, 59)


def osa(*lines: str) -> str:
    args = [a for line in lines for a in ("-e", line)]
    return subprocess.run(
        ["osascript", *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def window() -> int:
    return json.loads(STATE.read_text())["win"]


def tab(win: int) -> str:
    return f"tab 1 of window id {win}"


def open_window() -> None:
    win = int(
        osa(
            'tell application "Terminal"',
            f'set t to do script "cd {PROJECT} && clear"',
            "delay 1.5",
            f"set number of columns of t to {COLS}",
            f"set number of rows of t to {ROWS}",
            "return id of front window",
            "end tell",
        )
    )
    STATE.write_text(json.dumps({"win": win}))
    print(win)


def send(cmd: str, timeout: float = 900) -> list[str]:
    win = window()
    esc = cmd.replace("\\", "\\\\").replace('"', '\\"')
    osa(f'tell application "Terminal" to do script "{esc}" in {tab(win)}')
    time.sleep(1)
    deadline = time.time() + timeout
    while osa(f'tell application "Terminal" to get busy of {tab(win)}') == "true":
        if time.time() > deadline:
            raise TimeoutError(cmd)
        time.sleep(0.5)
    time.sleep(0.8)
    return osa(f'tell application "Terminal" to get contents of {tab(win)}').split("\n")


def run(cmd: str) -> list[str]:
    # окремий clear, щоб над виводом лишились промпт і сама команда
    send("clear")
    return send(cmd)


def shot(out: Path, lines: list[str], frames: list[str]) -> None:
    win = window()
    # неактивне вікно перемальовується частково; зміна кольору тла змушує перемалювати все
    osa(
        'tell application "Terminal"',
        f"set t to {tab(win)}",
        "set background color of t to (background color of t)",
        "end tell",
    )
    time.sleep(0.4)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["screencapture", "-x", "-o", "-l", str(win), str(out)], check=True)
    if not frames:
        return
    import re

    img = Image.open(out).convert("RGB")
    w, h = img.size
    # сітка символів: вміст вікна займає ROWS рядків під заголовком
    title = round(h * 28 / (28 + ROWS * 17))
    row_h = (h - title) / ROWS
    # ліве поле ≈ 10 px, праворуч смуга прокрутки ≈ 30 px (знімок у масштабі 2×)
    col_w = (w - 40) / COLS
    draw = ImageDraw.Draw(img)
    for pattern in frames:
        for i, line in enumerate(lines):
            m = re.search(pattern, line)
            if m:
                x0, x1 = 10 + m.start() * col_w, 10 + m.end() * col_w
                y0 = title + i * row_h
                draw.rectangle([x0 - 4, y0 - 1, x1 + 4, y0 + row_h + 1], outline=RED, width=4)
                break
    img.save(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("open")
    sub.add_parser("close")
    st = sub.add_parser("step")
    st.add_argument("out", type=Path)
    st.add_argument("command")
    st.add_argument("-b", action="append", default=[])
    a = ap.parse_args()
    if a.cmd == "open":
        open_window()
    elif a.cmd == "close":
        osa(f'tell application "Terminal" to close window id {window()}')
    else:
        lines = run(a.command)
        shot(a.out, lines, a.b)
        print("\n".join(lines[-ROWS:]))


if __name__ == "__main__":
    sys.exit(main())
