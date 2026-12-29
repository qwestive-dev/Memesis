"""Terminal and static vector output for the actual evolving character."""
from html import escape
from pathlib import Path
from textwrap import wrap
from .genome import Genome

def latest(state):
    if not state.get("generations"):
        raise ValueError("No Mimbo generations")
    g=state["generations"][-1]
    return g,next(c for c in g["candidates"] if c["id"]==g["champion"])

def label(state):
    return "HEURISTIC SEARCH / NOT AN AI HUMOR SCORE" if state["backend"]=="heuristic" else "MODEL JUDGMENT / AI ESTIMATE"

def report(state):
    g,c=latest(state)
    e=g["evaluations"][c["id"]]
    return ("MIMBO / MEMESIS\n"+label(state)+"\n"
            f"GEN {g['number']:05d}  |  FITNESS {e['score']:.2f}/100\n"
            +"\n"+c["ascii"]+"\n\n"+c["genome"]["setup"]+"\n"+c["genome"]["punchline"]
            +"\n\n"+", ".join(f"{k}: {v}" for k,v in e["components"].items())
            +"\nPARENTS: "+(", ".join(c["parents"]) or "none")+"\n")

def svg(state,path:Path):
    g,c=latest(state)
    genes=Genome.parse(c["genome"])
    lines1=wrap(genes.setup,35)
    lines2=wrap(genes.punchline,34)
    height=520+44*(len(lines1)+len(lines2))+116
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
         '<rect width="100%" height="100%" fill="#101210"/>',
         f'<rect x="30" y="30" width="940" height="{height-60}" fill="none" stroke="#485246"/>',
         '<g font-family="monospace">',
         '<text x="66" y="82" font-size="23" fill="#caff70">MIMBO / MEMESIS</text>',
         f'<text x="66" y="112" font-size="16" fill="#a5ada0">GEN {g["number"]:05d} / {escape(c["id"])} / {g["evaluations"][c["id"]]["score"]:.2f}</text>',
         '<path d="M66 140H934" stroke="#485246"/>',
         '<g fill="#caff70" font-size="58" text-anchor="middle" xml:space="preserve">']
    for i,line in enumerate(c["ascii"].splitlines()):
        out.append(f'<text x="500" y="{220+65*i}">{escape(line)}</text>')
    out.append('</g><path d="M66 461H934" stroke="#485246"/>')
    y=515
    for line in lines1:
        out.append(f'<text x="500" y="{y}" text-anchor="middle" font-size="32" fill="#d2d8ce">{escape(line)}</text>')
        y+=44
    y+=24
    for line in lines2:
        out.append(f'<text x="500" y="{y}" text-anchor="middle" font-weight="bold" font-size="34" fill="#f6f8f1">{escape(line)}</text>')
        y+=44
    out.extend([f'<path d="M66 {height-100}H934" stroke="#485246"/>',
                f'<text x="66" y="{height-58}" font-size="15" fill="#a5ada0">{label(state)}</text>',
                '</g></svg>'])
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("\n".join(out)+"\n",encoding="utf-8")
