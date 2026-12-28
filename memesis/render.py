"""Render original caption specimens without image APIs or external assets."""
from html import escape
from pathlib import Path
from textwrap import wrap
from .report import latest

# Compact, hand-authored ASCII creatures. No third-party meme templates.
MOTIFS = (
    [" /\\_/\\ ", "( o.o )", " > ^ < "],
    ["  .---.  ", " /     \\ ", "| 0   0 |", " \\  ^  / ", "  '---'  "],
    ["  [___]  ", "  |o o|  ", " /|_=_|\\ ", "  /   \\  "],
    ["  .--.  ", " ( -.-) ", " /|___|\\ ", "  / \\  "],
)

def render_svg(state: dict, path: Path) -> None:
    g, meme = latest(state)
    score = g["evaluations"][meme["id"]]["total"]
    lines = wrap(meme["caption"], 31, break_long_words=True)
    lines = lines[:10]
    specimen = MOTIFS[sum(meme["id"].encode()) % len(MOTIFS)]
    line_height = 49
    caption_y = 485
    height = max(780, caption_y + line_height*len(lines) + 134)
    safe_caption = escape(meme["caption"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}" role="img" aria-label="{escape(meme["caption"],quote=True)}">',
           '<rect width="100%" height="100%" fill="#101210"/>',
           '<rect x="30" y="30" width="940" height="calc(100% - 60px)" fill="none" stroke="#485246"/>',
           '<text x="64" y="82" font-family="monospace" font-size="22" fill="#caff70">MEMESIS / SPECIMEN ARCHIVE</text>',
           f'<text x="64" y="118" font-family="monospace" font-size="17" fill="#b0b8a8">{escape(meme["id"])} · GEN {g["number"]:04d} · {score:.2f}/10</text>',
           '<path d="M64 146H936" stroke="#485246"/>',
           '<g text-anchor="middle" font-family="monospace" font-size="48" fill="#caff70" xml:space="preserve">']
    for i,line in enumerate(specimen):
        out.append(f'<text x="500" y="{223+50*i}">{escape(line)}</text>')
    out.append('</g><path d="M64 421H936" stroke="#485246"/>')
    for i,line in enumerate(lines):
        out.append(f'<text x="500" y="{caption_y+i*line_height}" text-anchor="middle" font-family="monospace" font-size="37" font-weight="bold" fill="#eef4e8">{escape(line)}</text>')
    label = "OFFLINE DEMO / SYNTHETIC SCORE" if state["backend"] == "demo" else "MODEL RUN / AI ESTIMATE"
    out.extend([f'<path d="M64 {height-108}H936" stroke="#485246"/>',
                f'<text x="64" y="{height-62}" font-family="monospace" font-size="18" fill="#b0b8a8">{label}</text>',
                f'<title>{safe_caption}</title></svg>'])
    # SVG uses simple absolute coordinates for GitHub's image renderer.
    out[2] = f'<rect x="30" y="30" width="940" height="{height-60}" fill="none" stroke="#485246"/>'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out)+"\n", encoding="utf-8")
