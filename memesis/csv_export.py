"""Export complete candidate evaluations for external analysis."""
import csv
from pathlib import Path
from .types import WEIGHTS

def export_csv(state: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["backend", "generation", "id", "origin", "parents", "champion", "total", *WEIGHTS, "caption"])
        for g in state["generations"]:
            for meme in g["memes"]:
                e = g["evaluations"][meme["id"]]
                # Prefix formula-like captions before spreadsheet import.
                caption = meme["caption"]
                if caption.lstrip().startswith(("=", "+", "-", "@")):
                    caption = "'" + caption
                writer.writerow([state["backend"], g["number"], meme["id"], meme["origin"],
                                 "|".join(meme["parents"]), meme["id"] == g["champion"],
                                 e["total"], *(e["scores"][k] for k in WEIGHTS), caption])
