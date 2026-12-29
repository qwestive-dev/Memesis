"""Human-readable reports generated only from stored experiment history."""
from pathlib import Path

def latest(state: dict) -> tuple[dict, dict]:
    if not state["generations"]:
        raise ValueError("No completed generations")
    generation = state["generations"][-1]
    champion = next(m for m in generation["memes"] if m["id"] == generation["champion"])
    return generation, champion

def source_label(state: dict) -> str:
    if state["backend"] != "model":
        raise ValueError("Unsupported caption checkpoint")
    return f"MODEL — {state['model']} (AI estimates)"

def summary(state: dict) -> str:
    generation, champion = latest(state)
    created = sum(g["new_candidates"] for g in state["generations"])
    score = generation["evaluations"][champion["id"]]["total"]
    streak = 0
    for g in reversed(state["generations"]):
        if g["champion"] != champion["id"]:
            break
        streak += 1
    return (f"MEMESIS / {source_label(state)}\n"
            f"generation: {generation['number']:04d} | created: {created} | champion streak: {streak}\n"
            f"champion: {champion['id']} | score: {score:.3f}/10\n"
            f"{champion['caption']}\nvisual concept: {champion['premise']}")

def lineage(state: dict) -> str:
    lines = [f"MEMESIS / {source_label(state)}"]
    for g in state["generations"]:
        meme = next(m for m in g["memes"] if m["id"] == g["champion"])
        parent = ", ".join(meme["parents"]) or "root"
        lines.append(f"G{g['number']:04d} | {meme['id']} <= {parent} | {g['evaluations'][meme['id']]['total']:.3f} | {meme['caption']}")
    return "\n".join(lines)

def export(state: dict, path: Path) -> None:
    generation, champion = latest(state)
    evaluation = generation["evaluations"][champion["id"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# MEMESIS — champion\n\n**{source_label(state)}**\n\n"
                    f"Generation {generation['number']} · {champion['id']} · score {evaluation['total']:.3f}/10\n\n"
                    f"> {champion['caption']}\n\nVisual concept: {champion['premise']}\n\n"
                    f"Format: {champion['format']}\n\nJudge: {evaluation['reason']}\n",
                    encoding="utf-8")
