"""Rebuild the README artwork from Mimbo's genes and the saved experiment."""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/mimbo"
HISTORY = ROOT / "examples/mimbo/history.json"
VERSION = re.search(r'version = "(\d+\.\d+)\.\d+"', (ROOT / "pyproject.toml").read_text()).group(1)

INK = "#eaf0e6"
DARK = "#101310"
LINE = "#343d32"
GREEN = "#caff70"
MUTED = "#9ba99a"
FONT = "DejaVu Sans Mono, monospace"


def frame(width: int, height: int) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" rx="12" fill="{DARK}"/>',
    ]


def text(x, y, content, size=20, color=INK, *, bold=False, centered=False):
    anchor = ' text-anchor="middle"' if centered else ""
    weight = ' font-weight="bold"' if bold else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}"'
        f' fill="{color}"{weight}{anchor} xml:space="preserve">{escape(content)}</text>'
    )


def robot(x, y, art, size, line_height):
    return [
        text(x, y + line_height * i, line, size, GREEN, bold=True, centered=True)
        for i, line in enumerate(art.splitlines())
    ]


def write(name, pieces):
    ASSETS.joinpath(name).write_text("\n".join([*pieces, "</svg>"]) + "\n", encoding="utf-8")


def banner():
    # Read the source mark rather than redrawing a different version of Mimbo.
    art = ASSETS.joinpath("mimbo.txt").read_text().split("\n\n", 1)[0]
    out = frame(1200, 372)
    out += [
        f'<rect x="16" y="16" width="1168" height="340" rx="8" fill="none" stroke="{LINE}"/>',
        f'<path d="M48 62H1152" stroke="{LINE}"/>',
        f'<circle cx="48" cy="40" r="5" fill="{GREEN}"/>',
        text(65, 46, "memesis / experiment", 16, MUTED),
        text(1100, 46, f"v{VERSION}", 16, MUTED),
        text(62, 157, "memesis", 90, INK, bold=True),
        text(66, 223, "a robot trying to be funny.", 27, GREEN),
        text(66, 310, "generate > judge > mutate > repeat", 17, MUTED),
        f'<rect x="792" y="82" width="344" height="242" rx="5" fill="#171c16" stroke="{LINE}"/>',
        *robot(964, 138, art, 44, 44),
        text(964, 294, "mimbo", 21, INK, bold=True, centered=True),
    ]
    write("banner.svg", out)


def archive():
    history = json.loads(HISTORY.read_text())
    rows = history["history"]
    out = frame(1200, 318)
    out += [
        text(32, 42, "MIMBO / 100-GENERATION ARCHIVE", 20, INK, bold=True),
        text(32, 67, "seed 99   /   heuristic search   /   measured fitness, not humor ratings", 14, MUTED),
    ]
    for index, number in enumerate((1, 25, 50, 100)):
        row = rows[number - 1]
        left = 32 + index * 294
        center = left + 127
        out += [
            f'<rect x="{left}" y="83" width="254" height="198" rx="5" fill="#171c16" stroke="{LINE}"/>',
            text(left+14, 108, f"GEN {number:03}", 15, MUTED),
            *robot(center, 148, row["ascii"], 27, 28),
            text(center, 265, f'{row["fitness"]:.2f} / 100', 17, INK, centered=True),
        ]
        if index != 3:
            out += [text(left+272, 187, ">", 25, GREEN, centered=True)]
    out.append(text(32, 303, "Appearance changes as mutations and crossover survive selection.", 13, MUTED))
    write("archive.svg", out)


if __name__ == "__main__":
    banner()
    archive()
