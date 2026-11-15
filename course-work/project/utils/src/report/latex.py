import math
import re
from collections.abc import Sequence

KEEP_LINES, FIRST_ROWS = 20, 3
CHAR_CM, PAD_CM, CAPTION_CHARS = 0.24, 0.3, 60


def macro(value: str) -> str:
    return re.sub(r"(?<!\\),(?=\d)", "{,}", value)


def num(x: float, digits: int = 3) -> str:
    return "--" if math.isnan(x) else f"{x:.{digits}f}".replace(".", ",")


def _plain(tex: str) -> str:
    return re.sub(r"\\[a-zA-Z]+|[{}$^_\\~]", "", tex)


def _lines(cells: Sequence[str], widths: Sequence[float]) -> int:
    if len(widths) != len(cells):
        return 1
    return max(
        math.ceil(len(_plain(c)) * CHAR_CM / max(w - PAD_CM, CHAR_CM)) or 1
        for c, w in zip(cells, widths, strict=True)
    )


def _height(
    columns: str, caption: str, header: Sequence[str], rows: Sequence[Sequence[str]]
) -> int:
    widths = [float(w) for w in re.findall(r"\{([\d.]+)cm\}", columns)]
    body = sum(_lines(r, widths) for r in rows)
    return math.ceil(len(_plain(caption)) / CAPTION_CHARS) + _lines(header, widths) + body + 2


def table(
    columns: str,
    caption: str,
    label: str,
    header: Sequence[str],
    rows: Sequence[Sequence[str]],
    *,
    source: str,
) -> str:
    head = " & ".join(rf"\textbf{{{h}}}" for h in header)
    body = "".join(" & ".join(r) + r" \\ \hline" + "\n" for r in rows)
    height = _height(columns, caption, header, rows)
    if height > KEEP_LINES:
        height = _height(columns, caption, header, rows[:FIRST_ROWS])
    keep = rf"\Needspace{{{height}\baselineskip}}" + "\n"
    return (
        f"% Згенеровано {source} — не редагувати вручну.\n"
        + keep
        + rf"\begin{{kpitable}}{{{columns}}}{{{caption}\label{{{label}}}}}{{{head}}}" + "\n"
        + body
        + r"\end{kpitable}" + "\n"
    )  # fmt: skip
