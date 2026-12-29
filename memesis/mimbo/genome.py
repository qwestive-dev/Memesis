from dataclasses import asdict, dataclass, fields
from random import Random

EYES = ("o o", "O O", "- -", "^ ^", "0 0", ". .", "x x", "> <")
MOUTHS = ("_=_", "___", "_o_", "_v_", "_-_", "_~_", "_u_")
POSES = ("neutral", "hands-up", "thinking", "running")
TRAITS = {"eyes": EYES, "mouth": MOUTHS, "pose": POSES}
CAPTION_LIMIT = 110


@dataclass(frozen=True)
class Genome:
    eyes: str
    mouth: str
    pose: str
    setup: str
    punchline: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)

    @classmethod
    def parse(cls, raw: object) -> "Genome":
        if not isinstance(raw, dict):
            raise ValueError("Genome must be an object")
        values = {}
        for name, allowed in TRAITS.items():
            if raw.get(name) not in allowed:
                raise ValueError(f"Invalid {name} trait")
            values[name] = raw[name]

        # Fixed-width ASCII art is easy to validate. Captions are separate
        # so a model cannot break the silhouette with arbitrary glyphs.
        for name in ("setup", "punchline"):
            value = raw.get(name)
            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > CAPTION_LIMIT
                or not all(char.isprintable() for char in value)
            ):
                raise ValueError(f"Invalid {name}")
            values[name] = value.strip()
        return cls(**values)

    def phenotype(self) -> str:
        left, right = {
            "neutral": (" /", "\\ "),
            "hands-up": (" \\", "/ "),
            "thinking": (" /", "? "),
            "running": ("  ", "\\ "),
        }[self.pose]
        legs = "  / \\  " if self.pose != "running" else " /  >  "
        # The head is deliberately invariant: different expressions, same robot.
        return "\n".join([
            "  [___]  ",
            f"  |{self.eyes}|  ",
            f"{left}|{self.mouth}|{right}",
            legs,
        ])

    def text(self) -> str:
        return f"{self.setup} {self.punchline}"

    def distance(self, other: "Genome") -> int:
        return sum(
            getattr(self, field.name) != getattr(other, field.name)
            for field in fields(self)
        )

    def mutate(self, rng: Random, setup: str, punchline: str) -> "Genome":
        genes = ["eyes", "mouth", "pose", "setup", "punchline"]
        changes = rng.sample(genes, rng.choice((1, 2, 3)))
        data = self.to_dict()
        for name in changes:
            if name in TRAITS:
                alternatives = [value for value in TRAITS[name] if value != data[name]]
                data[name] = rng.choice(alternatives)
            else:
                data[name] = setup if name == "setup" else punchline
        return Genome.parse(data)

    def cross(self, other: "Genome", rng: Random) -> "Genome":
        data = {
            field.name: rng.choice((getattr(self, field.name), getattr(other, field.name)))
            for field in fields(self)
        }
        return Genome.parse(data)


DEFAULT = Genome(
    eyes="o o",
    mouth="_=_",
    pose="neutral",
    setup="Mimbo tries to understand humans.",
    punchline="It has 47 open tabs and one unanswered question.",
)
