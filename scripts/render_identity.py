"""Source for Mimbo's terminal artwork. Optional Pillow exports PNG/GIF."""
import argparse
import json
from pathlib import Path

from memesis.mimbo.genome import DEFAULT, Genome
from scripts.render_readme_assets import frame, text, robot, DARK, INK, GREEN, MUTED, LINE

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/mimbo"
HISTORY = ROOT / "examples/mimbo/history.json"


def svg(name, body):
    ASSETS.joinpath(name).write_text("\n".join([*body, "</svg>"]) + "\n", encoding="utf-8")


def identity():
    art = DEFAULT.phenotype()
    out = frame(512, 512)
    out += [f'<rect x="24" y="24" width="464" height="464" fill="none" stroke="{LINE}" rx="12"/>',
            *robot(256, 142, art, 53, 54), text(256, 416, "mimbo", 32, INK, bold=True, centered=True)]
    svg("avatar.svg", out)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="180" viewBox="0 0 480 180">']
    out += [text(16, 78, "memesis", 62, "#9ba99a", bold=True), text(20, 118, "a robot trying to be funny.", 18, "#9ba99a")]
    svg("wordmark-transparent.svg", out)
    out = frame(480, 180)
    out += [text(16, 78, "memesis", 62, INK, bold=True),
            text(20, 118, "a robot trying to be funny.", 18, INK)]
    svg("wordmark-mono.svg", out)


def character_sheet():
    entries = [
        ("default", "o o", "_=_", "neutral", "curious"),
        ("confused", "O o", "_~_", "thinking", "anxious"),
        ("sleepy", "u u", "___", "slumped", "sleepy"),
        ("delighted", "^ ^", "_u_", "hands-up", "overconfident"),
        ("skeptical", "> <", "_-_", "shrug", "deadpan"),
        ("excited", "* *", "_w_", "waving", "curious"),
        ("offline", "x x", "_x_", "running", "sleepy"),
        ("determined", "= =", "_^_", "pointing", "overconfident"),
    ]
    out = frame(1200, 615)
    out += [text(32, 45, "mimbo / character reference", 22, INK, bold=True),
            text(32, 72, "same silhouette, different heritable traits", 14, MUTED)]
    for index, (label, eyes, mouth, pose, persona) in enumerate(entries):
        row, col = divmod(index, 4)
        x, y = 30 + col * 290, 94 + row * 251
        genome = Genome(eyes, mouth, pose, DEFAULT.setup, DEFAULT.punchline, persona)
        out += [f'<rect x="{x}" y="{y}" width="266" height="229" rx="5" fill="#171c16" stroke="{LINE}"/>',
                text(x+14, y+25, label, 16, INK, bold=True),
                *robot(x+133, y+68, genome.phenotype(), 27, 29),
                text(x+133, y+188, pose, 14, MUTED, centered=True),
                text(x+133, y+209, persona, 13, GREEN, centered=True)]
    svg("character-sheet.svg", out)


def recorded_charts():
    archive = json.loads(HISTORY.read_text())["history"]
    out = frame(1200, 440)
    out += [text(38, 42, "mimbo / recorded champion fitness", 21, INK, bold=True),
            text(38, 69, "seed 99 / calculated local fitness, not humor ratings", 14, MUTED)]
    left, top, width, height = 84, 104, 1055, 270
    for level in (0, 25, 50, 75, 100):
        y = top + height * (1-level/100)
        out += [f'<path d="M{left} {y}H{left+width}" stroke="{LINE}"/>',
                text(left-14, y+4, str(level), 12, MUTED, centered=True)]
    points = [(left+i*width/(len(archive)-1), top+height*(1-r["fitness"]/100)) for i,r in enumerate(archive)]
    out.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x,y in points)}" fill="none" stroke="{GREEN}" stroke-width="2.5"/>')
    for number in (1,25,50,75,100):
        x = points[number-1][0]
        out += [text(x, 400, str(number), 12, MUTED, centered=True)]
    out.append(text(612, 425, "generation", 13, MUTED, centered=True))
    svg("fitness.svg", out)

    comparison = json.loads((ROOT/"examples/experiments/policies.json").read_text())["summary"]
    out = frame(1200, 410)
    out += [text(35, 42, "strategy comparison / fixed reference", 22, INK, bold=True),
            text(35, 70, "three paired seeds per strategy / local fitness, not humor", 14, MUTED)]
    for i, row in enumerate(comparison):
        y = 100 + i*72
        value = row["mean_reference_fitness"]
        out += [text(35, y+22, row["strategy"], 18, INK),
                f'<rect x="220" y="{y}" width="840" height="33" rx="3" fill="#222920"/>',
                f'<rect x="220" y="{y}" width="{840*value/100:.1f}" height="33" rx="3" fill="{GREEN}"/>',
                text(1080, y+22, f"{value:.2f}", 16, INK)]
    svg("strategy-comparison.svg", out)


def migration_chart():
    result = json.loads((ROOT / "examples/experiments/migration.json").read_text())
    out = frame(1200, 408)
    out += [text(35, 42, "migration / paired island study", 22, INK, bold=True),
            text(35, 70, "four matched seed groups / local reference fitness, not humor", 14, MUTED),
            text(35, 105, "seed", 14, MUTED),
            text(975, 105, "control", 14, MUTED, centered=True),
            text(1060, 105, "migration", 14, GREEN, centered=True),
            text(1140, 105, "delta", 14, MUTED, centered=True)]
    left, width = 150, 755
    def pos(score):
        return left + width * score / 100
    for level in (0, 25, 50, 75, 100):
        x = pos(level)
        out += [f'<path d="M{x} 125V340" stroke="{LINE}"/>',
                text(x, 362, str(level), 12, MUTED, centered=True)]
    for i, group in enumerate(result["groups"]):
        y = 150 + i*58
        control, migration = group["control_reference_mean"], group["migration_reference_mean"]
        out += [text(35, y+5, str(group["seed"]), 17, INK),
                f'<path d="M{pos(control):.2f} {y}H{pos(migration):.2f}" stroke="{MUTED}" stroke-width="3"/>',
                f'<circle cx="{pos(control):.2f}" cy="{y}" r="7" fill="{DARK}" stroke="{INK}" stroke-width="2"/>',
                f'<circle cx="{pos(migration):.2f}" cy="{y}" r="4" fill="{GREEN}"/>',
                text(975, y+5, f"{control:.2f}", 16, INK, centered=True),
                text(1060, y+5, f"{migration:.2f}", 16, GREEN, centered=True),
                text(1140, y+5, f"{group['reference_delta']:+.2f}", 16, INK, centered=True)]
    out.append(text(35, 390, "final champion evaluated against the same fixed reference corpus", 14, MUTED))
    svg("migration-comparison.svg", out)


def raster():
    from PIL import Image, ImageDraw, ImageFont
    font_dir = Path("/usr/share/fonts/truetype/dejavu")
    regular = font_dir / "DejaVuSansMono.ttf"
    bold = font_dir / "DejaVuSansMono-Bold.ttf"
    def font(size, heavy=False):
        return ImageFont.truetype(str(bold if heavy else regular), size)
    def base(size):
        img = Image.new("RGB", size, DARK)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((18,18,size[0]-19,size[1]-19), radius=12, outline=LINE, width=2)
        return img, draw
    def draw_robot(draw, art, x, y, size, spacing):
        for i,line in enumerate(art.splitlines()):
            draw.text((x,y+i*spacing), line, font=font(size,True), fill=GREEN, anchor="mt")
    img,draw=base((512,512))
    draw_robot(draw,DEFAULT.phenotype(),256,100,54,60)
    draw.text((256,394),"mimbo",font=font(34,True),fill=INK,anchor="mt")
    img.save(ASSETS/"avatar.png", optimize=True)
    img,draw=base((1280,640))
    draw.text((70,62),"memesis / experiment",font=font(22),fill=MUTED)
    draw.text((70,185),"memesis",font=font(98,True),fill=INK)
    draw.text((76,315),"a robot trying to be funny.",font=font(26),fill=GREEN)
    draw.text((76,504),"generate / judge / evolve",font=font(22),fill=MUTED)
    draw_robot(draw,DEFAULT.phenotype(),1030,168,55,60)
    draw.text((1030,460),"mimbo",font=font(28),fill=INK,anchor="mt")
    img.save(ASSETS/"social-preview.png", optimize=True)
    archive=json.loads(HISTORY.read_text())["history"]
    frames=[]
    for number in [1,5,10,15,25,35,45,55,65,75,85,100]:
        row=archive[number-1]
        img,draw=base((640,340))
        draw.text((35,34),f"mimbo / gen {number:03}",font=font(20,True),fill=INK)
        draw_robot(draw,row["ascii"],320,77,40,42)
        draw.text((320,263),f"fitness {row['fitness']:.2f} / 100",font=font(17),fill=MUTED,anchor="mt")
        draw.text((320,294),"seed 99 / local search",font=font(13),fill=GREEN,anchor="mt")
        frames.append(img.convert("P",palette=Image.Palette.ADAPTIVE,colors=64))
    frames[0].save(ASSETS/"evolution.gif",save_all=True,append_images=frames[1:],
                   duration=[550]*11+[1200],loop=0,optimize=False,disposal=2)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--raster",action="store_true")
    args=parser.parse_args()
    identity()
    character_sheet()
    recorded_charts()
    migration_chart()
    if args.raster:
        raster()
