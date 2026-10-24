"""Графік результатів п.3: час очікування і виручка залежно від кількості місць."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent.parent / "out"
SERIES = ("#2a78d6", "#eb6834")
INK, MUTED = "#1f1f1e", "#6b6a63"


def sizes() -> None:
    data = json.loads((OUT / "part3.json").read_text(encoding="utf-8"))
    n = sorted(int(k) for k in data["table"])
    row = [data["table"][str(k)] for k in n]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    panels = [
        (
            ax1,
            [("wait", "у черзі"), ("cabin", "у салоні до відправлення")],
            "середній час, хв",
            "Час очікування пасажира",
        ),
        (
            ax2,
            [("income", "плата за проїзд"), ("net", "за вирахуванням втрат")],
            "грн за 10 год",
            "Денна виручка",
        ),
    ]
    for ax, series, ylabel, title in panels:
        for (key, label), color, marker in zip(series, SERIES, ("o", "s"), strict=True):
            # при n = 1 автобус рушає одразу після посадки, час у салоні нульовий – на
            # логарифмічній шкалі цієї точки немає
            pts = [
                (k, r[key][0], r[key][1])
                for k, r in zip(n, row, strict=True)
                if key != "cabin" or r[key][0] > 0
            ]
            xs, mean, half = zip(*pts, strict=True)
            ax.fill_between(
                xs,
                [m - h for m, h in zip(mean, half, strict=True)],
                [m + h for m, h in zip(mean, half, strict=True)],
                color=color,
                alpha=0.2,
                lw=0,
            )
            ax.plot(xs, mean, color=color, lw=2, marker=marker, ms=4, label=label)
            ax.annotate(
                label,
                (xs[-1], mean[-1]),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=9,
                color=INK,
            )
        ax.set_title(title, fontsize=11, color=INK, pad=28)
        ax.set_xlabel("кількість місць n", color=MUTED)
        ax.set_ylabel(ylabel, color=MUTED)
        ax.set_xlim(0.5, 25.5 + 9)
        ax.set_xticks([1, 5, 10, 15, 20, 25])
        ax.grid(alpha=0.25, lw=0.6)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=2)
    ax1.set_yscale("log")
    ax2.axhline(0, color=MUTED, lw=0.8)
    fig.tight_layout()
    fig.savefig(OUT / "part3_sizes.png", dpi=300)
    plt.close(fig)


def main() -> None:
    sizes()


if __name__ == "__main__":
    main()
