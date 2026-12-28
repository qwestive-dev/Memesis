"""A terminal-native experiment dashboard, no frontend required."""
from .metrics import metrics, diversity
from .report import latest, source_label

def bar(value: float, width: int = 24) -> str:
    filled = max(0, min(width, round(value / 10 * width)))
    return "#"*filled + "."*(width-filled)

def dashboard(state: dict) -> str:
    g, champion = latest(state)
    m = metrics(state)
    lines = ["+------------------------------------------------------------+",
             "| MEMESIS               // EXPERIMENT TERMINAL               |",
             "+------------------------------------------------------------+",
             source_label(state),
             f"GEN {g['number']:05d} | {m['created']:05d} CREATED | {m['unique_champions']:03d} CHAMPIONS",
             "",
             f"CURRENT CHAMPION: {champion['id']}",
             champion["caption"], "",
             "FITNESS VECTOR (0-10)"]
    e = g["evaluations"][champion["id"]]
    for key, value in e["scores"].items():
        lines.append(f"{key:14} [{bar(value)}] {value:5.2f}")
    lines.extend(["", "CURRENT POPULATION"])
    for mid in g["ranking"]:
        candidate = next(x for x in g["memes"] if x["id"] == mid)
        prefix = "*" if mid == champion["id"] else " "
        caption = candidate["caption"].replace("\n"," ")
        lines.append(f"{prefix} {mid}  {g['evaluations'][mid]['total']:5.2f}  {caption[:45]}")
    lines.extend(["", f"CAPTION DIVERSITY: {diversity(g):.0%}", "RECENT CHAMPION SCORES (not comparable across batches)"])
    for prev in state["generations"][-12:]:
        value = prev["evaluations"][prev["champion"]]["total"]
        lines.append(f"G{prev['number']:05d} [{bar(value)}] {value:5.2f}")
    lines.append("+------------------------------------------------------------+")
    return "\n".join(lines)
