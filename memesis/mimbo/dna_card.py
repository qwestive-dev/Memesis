"""Render a genome profile as a small terminal-style identity card."""

from html import escape
from pathlib import Path
from textwrap import wrap


def dna_svg(profile: dict, path: Path) -> None:
    candidate = profile["candidate"]
    genes = candidate["genome"]
    digest = candidate["genome_id"]
    bits = profile["barcode"]
    setup, punchline = wrap(genes["setup"], 54), wrap(genes["punchline"], 54)
    caption_height = 29 * (len(setup) + len(punchline))
    height = 450 + caption_height + 102
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
        '<rect width="100%" height="100%" rx="12" fill="#101310"/>',
        f'<rect x="20" y="20" width="960" height="{height-40}" rx="6" fill="none" stroke="#343d32"/>',
        '<g font-family="DejaVu Sans Mono, monospace">',
    ]

    def text(x, y, value, size, color="#eaf0e6", bold=False):
        weight = ' font-weight="bold"' if bold else ""
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"'
                   f'{weight} xml:space="preserve">{escape(str(value))}</text>')

    text(44, 61, "mimbo / dna", 27, "#caff70", True)
    text(44, 89, f"{candidate['id']} / seed {profile['experiment']['seed']} / birth {candidate['birth']:03}", 15, "#9ba99a")
    out.append('<path d="M44 110H956" stroke="#343d32"/>')
    for i, line in enumerate(candidate["ascii"].splitlines()):
        text(80, 161 + i * 40, line, 36, "#caff70", True)
    for i, key in enumerate(("eyes", "mouth", "pose", "persona")):
        text(482, 140 + i * 32, f"{key:<8} {genes[key] if genes[key] is not None else '(none)'}", 19)
    text(482, 278, f"origin   {candidate['origin']}", 18, "#9ba99a")
    text(482, 310, f"ancestry {profile['ancestor_count']} local records", 18, "#9ba99a")
    out.append('<path d="M44 335H956" stroke="#343d32"/>')
    text(44, 365, "genome", 15, "#9ba99a")
    text(44, 392, digest, 21, "#eaf0e6")
    for i, bit in enumerate(bits):
        if bit == "1":
            out.append(f'<rect x="{44+i*7}" y="409" width="6" height="34" fill="#caff70"/>')
    text(44, 465, f"birth {candidate['birth_id'][:24]}… / genome hash, not a scannable barcode", 14, "#9ba99a")
    y = 498
    for line in setup:
        text(44, y, line, 21, "#bfcbbd")
        y += 29
    for line in punchline:
        text(44, y, line, 22, bold=True)
        y += 29
    text(44, height-38, "MEMESIS / recorded genome / " + profile["scheme"], 14, "#9ba99a")
    out.append("</g></svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
