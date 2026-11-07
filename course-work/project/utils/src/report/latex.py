import math
from collections.abc import Sequence


def num(x: float, digits: int = 3) -> str:
    return "--" if math.isnan(x) else f"{x:.{digits}f}".replace(".", ",")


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
    return (
        f"% Згенеровано {source} — не редагувати вручну.\n"
        rf"\begin{{kpitable}}{{{columns}}}{{{caption}\label{{{label}}}}}{{{head}}}" + "\n"
        + body
        + r"\end{kpitable}" + "\n"
    )  # fmt: skip
