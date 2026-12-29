"""A compact, chronological contact sheet of recorded champions."""

from html import escape
from pathlib import Path
from textwrap import wrap

from .report import label, latest


def sample_generations(total: int, count: int) -> list[int]:
    if not 1 <= count <= 12 or total < 1:
        raise ValueError("Gallery needs a nonempty history and 1–12 cards")
    count = min(total, count)
    if count == 1:
        return [total]
    return [1 + i * (total - 1) // (count - 1) for i in range(count)]


def gallery_svg(state: dict, path: Path, count: int = 6) -> None:
    numbers = sample_generations(len(state["generations"]), count)
    cards = []
    for number in numbers:
        generation, candidate = latest(state, number)
        genes = candidate["genome"]
        cards.append((number, candidate["ascii"],
                      wrap(genes["setup"], 34), wrap(genes["punchline"], 34),
                      generation["evaluations"][candidate["id"]]["score"]))

    columns = min(3, len(cards))
    rows = (len(cards) + columns - 1) // columns
    width = 40 + 380 * columns
    card_height = 254 + 22 * max(len(a) + len(b) for _, _, a, b, _ in cards)
    height = 102 + rows * (card_height + 18)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#101310" rx="10"/>',
        '<g font-family="DejaVu Sans Mono, monospace">',
    ]

    def text(x, y, content, size, color="#eaf0e6", center=False, bold=False):
        anchor = ' text-anchor="middle"' if center else ""
        weight = ' font-weight="bold"' if bold else ""
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"'
                   f'{anchor}{weight} xml:space="preserve">{escape(str(content))}</text>')

    text(30, 35, "mimbo / champion gallery", 23, bold=True)
    text(30, 61, f"seed {state['seed']} / {label(state)}", 12, "#9ba99a")
    for i, (number, art, setup, punchline, score) in enumerate(cards):
        row, col = divmod(i, columns)
        x, y = 30 + col * 380, 82 + row * (card_height + 18)
        center = x + 180
        out.append(f'<rect x="{x}" y="{y}" width="360" height="{card_height}"'
                   ' rx="5" fill="#171c16" stroke="#343d32"/>')
        text(x+16, y+25, f"gen {number:03d}", 14, "#9ba99a")
        text(x+16, y+45, f"{score:.2f} / 100", 13, "#9ba99a")
        for index, line in enumerate(art.splitlines()):
            text(center, y+79+31*index, line, 28, "#caff70", center=True, bold=True)
        out.append(f'<path d="M{x+16} {y+190}h328" stroke="#343d32"/>')
        caption_y = y+217
        for line in setup:
            text(center, caption_y, line, 15, "#bfcbbd", center=True)
            caption_y += 22
        caption_y += 10
        for line in punchline:
            text(center, caption_y, line, 15, center=True, bold=True)
            caption_y += 22
    out.append("</g></svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
