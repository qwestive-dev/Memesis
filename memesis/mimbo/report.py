"""Produce the terminal view and a standalone Mimbo card."""

import csv
from html import escape
from pathlib import Path
from textwrap import wrap

from .genome import Genome


def latest(state: dict, number: int | None = None) -> tuple[dict, dict]:
    if not state.get("generations"):
        raise ValueError("No Mimbo generations")
    if number is not None and not 1 <= number <= len(state["generations"]):
        raise ValueError("Generation is not in the checkpoint")
    generation = state["generations"][-1 if number is None else number - 1]
    champion = next(
        candidate for candidate in generation["candidates"]
        if candidate["id"] == generation["champion"]
    )
    return generation, champion


def label(state: dict) -> str:
    if state["backend"] == "heuristic":
        return "HEURISTIC SEARCH / NOT AN AI HUMOR SCORE"
    return "MODEL JUDGMENT / AI ESTIMATE"


def report(state: dict, number: int | None = None) -> str:
    generation, candidate = latest(state, number)
    evaluation = generation["evaluations"][candidate["id"]]
    genes = candidate["genome"]
    components = ", ".join(f"{key}: {value}" for key, value in evaluation["components"].items())
    parents = ", ".join(candidate["parents"]) or "none"
    if genes.get("persona"):
        components += f" | persona: {genes['persona']}"
    lines = [
        "MIMBO / MEMESIS",
        label(state),
        f"GEN {generation['number']:05d}  |  FITNESS {evaluation['score']:.2f}/100",
        "",
        candidate["ascii"],
        "",
        genes["setup"],
        genes["punchline"],
        "",
        components,
        f"PARENTS: {parents}",
    ]
    return "\n".join(lines) + "\n"


def svg(state: dict, path: Path, number: int | None = None) -> None:
    generation, candidate = latest(state, number)
    genes = Genome.parse(candidate["genome"])
    setup = wrap(genes.setup, 35)
    punchline = wrap(genes.punchline, 34)
    height = 520 + 44 * (len(setup) + len(punchline)) + 116
    score = generation["evaluations"][candidate["id"]]["score"]

    # The dimensions depend on the caption rather than clipping long jokes.
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
        '<rect width="100%" height="100%" fill="#101210"/>',
        f'<rect x="30" y="30" width="940" height="{height-60}" fill="none" stroke="#485246"/>',
        '<g font-family="monospace">',
        '<text x="66" y="82" font-size="23" fill="#caff70">MIMBO / MEMESIS</text>',
        f'<text x="66" y="112" font-size="16" fill="#a5ada0">GEN {generation["number"]:05d} / {escape(candidate["id"])} / {score:.2f}</text>',
        '<path d="M66 140H934" stroke="#485246"/>',
        '<g fill="#caff70" font-size="58" text-anchor="middle" xml:space="preserve">',
    ]
    for index, line in enumerate(candidate["ascii"].splitlines()):
        out.append(f'<text x="500" y="{220+65*index}">{escape(line)}</text>')
    out.append('</g><path d="M66 461H934" stroke="#485246"/>')

    y = 515
    for line in setup:
        out.append(
            f'<text x="500" y="{y}" text-anchor="middle" font-size="32" fill="#d2d8ce">{escape(line)}</text>'
        )
        y += 44
    y += 24
    for line in punchline:
        out.append(
            f'<text x="500" y="{y}" text-anchor="middle" font-weight="bold" font-size="34" fill="#f6f8f1">{escape(line)}</text>'
        )
        y += 44

    out.extend([
        f'<path d="M66 {height-100}H934" stroke="#485246"/>',
        f'<text x="66" y="{height-58}" font-size="15" fill="#a5ada0">{label(state)}</text>',
        '</g></svg>',
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def spreadsheet_text(value: str) -> str:
    # Captions are model-generated data, not formulas.
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def history_csv(state: dict, path: Path) -> None:
    """Export one champion per generation, including repeated incumbents."""
    fields = ("generation", "champion", "birth", "origin", "parents",
              "fitness", "backend", "eyes", "mouth", "pose", "setup", "punchline")
    if any("persona" in c["genome"] for g in state["generations"] for c in g["candidates"]):
        fields += ("persona",)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for generation in state["generations"]:
            _, candidate = latest(state, generation["number"])
            writer.writerow({
                "generation": generation["number"],
                "champion": candidate["id"],
                "birth": candidate["birth"],
                "origin": candidate["origin"],
                "parents": " ".join(candidate["parents"]),
                "fitness": generation["evaluations"][candidate["id"]]["score"],
                "backend": state["backend"],
                **{key: spreadsheet_text(value) if key in ("setup", "punchline") else value
                   for key, value in candidate["genome"].items()},
            })


def population_report(state: dict, number: int | None = None) -> str:
    generation, _ = latest(state, number)
    by_id = {candidate["id"]: candidate for candidate in generation["candidates"]}
    lines = [f"GEN {generation['number']:05d} / {label(state)}"]
    for rank, key in enumerate(generation["ranking"], 1):
        candidate = by_id[key]
        evaluation = generation["evaluations"][key]
        winner = "  CHAMPION" if key == generation["champion"] else ""
        lines.extend([
            "",
            f"{rank:02d}  {key}  {evaluation['score']:.2f}/100  {candidate['origin']}{winner}",
            candidate["ascii"],
            candidate["genome"]["setup"],
            candidate["genome"]["punchline"],
            safe_terminal(evaluation["reason"]),
        ])
    return "\n".join(lines) + "\n"


def safe_terminal(value: str) -> str:
    return "".join(char if char.isprintable() or char == "\n" else "?" for char in value)


def compact_dashboard(state: dict, number: int | None = None, color: bool = False) -> str:
    from textwrap import shorten
    generation, _ = latest(state, number)
    candidates = {c["id"]: c for c in generation["candidates"]}
    lines = [f"MIMBO / GEN {generation['number']:05d} / {label(state)}",
             "-" * 76]
    ranked = generation["ranking"]
    for start in range(0, len(ranked), 2):
        columns = []
        for rank, key in enumerate(ranked[start:start+2], start+1):
            c = candidates[key]
            score = generation["evaluations"][key]["score"]
            marker = "*" if rank == 1 else " "
            cells = [f"{marker}{rank:02} {score:6.2f}  {c['origin']}", *c["ascii"].splitlines(),
                     shorten(c["genome"]["setup"], width=35, placeholder="..."),
                     shorten(c["genome"]["punchline"], width=35, placeholder="...")]
            columns.append(cells)
        for i in range(7):
            row = " | ".join(cell[i].ljust(36) for cell in columns).rstrip()
            if color and start == 0 and i == 0:
                row = "\033[92m" + row + "\033[0m"
            lines.append(row)
        lines.append("-" * 76)
    return "\n".join(lines) + "\n"
