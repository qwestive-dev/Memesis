"""Mermaid graph export for viewing ancestry directly on GitHub."""
from pathlib import Path

def export_graph(state: dict, path: Path) -> None:
    nodes = {}
    for g in state["generations"]:
        for m in g["memes"]:
            nodes[m["id"]] = m
    def safe_id(value: str) -> str:
        return value.replace("-", "_")
    lines = ["# MEMESIS — ancestry", "", f"Backend: **{state['backend']}**. Demo means synthetic.", "",
             "```mermaid", "graph TD"]
    for key, value in nodes.items():
        n = safe_id(key)
        lines.append(f'  {n}["{key} / {value["origin"]}"]')
        for parent in value["parents"]:
            lines.append(f"  {safe_id(parent)} --> {n}")
    lines.extend(["```", ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
