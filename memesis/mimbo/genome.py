"""A constrained, heritable visual and comedic genome for Mimbo."""
from dataclasses import dataclass, asdict, fields
import random

EYES = ("o o", "O O", "- -", "^ ^", "0 0", ". .", "x x", "> <")
MOUTHS = ("_=_", "___", "_o_", "_v_", "_-_", "_~_", "_u_")
POSES = ("neutral", "hands-up", "thinking", "running")
TRAITS = {"eyes": EYES, "mouth": MOUTHS, "pose": POSES}

@dataclass(frozen=True)
class Genome:
    eyes: str
    mouth: str
    pose: str
    setup: str
    punchline: str

    def to_dict(self):
        return asdict(self)

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw,dict):
            raise ValueError("Genome must be an object")
        values={}
        for name, allowed in TRAITS.items():
            if raw.get(name) not in allowed:
                raise ValueError(f"Invalid {name} trait")
            values[name]=raw[name]
        for name, bound in (("setup",110),("punchline",110)):
            v=raw.get(name)
            if not isinstance(v,str) or not v.strip() or len(v)>bound or not all(c.isprintable() for c in v):
                raise ValueError(f"Invalid {name}")
            values[name]=v.strip()
        return cls(**values)

    def phenotype(self):
        arms={"neutral":(" /","\\ "), "hands-up":(" \\","/ "),
              "thinking":(" /","? "), "running":("  ","\\ ")}[self.pose]
        legs="  / \\  " if self.pose!="running" else " /  >  "
        return "\n".join(["  [___]  ","  |"+self.eyes+"|  ",arms[0]+"|"+self.mouth+"|"+arms[1],legs])

    def text(self):
        return self.setup+" "+self.punchline

    def distance(self, other):
        return sum(getattr(self,f.name)!=getattr(other,f.name) for f in fields(self))

    def mutate(self,rng,setup,punchline):
        changes=rng.sample(["eyes","mouth","pose","setup","punchline"],rng.choice((1,2,3)))
        data=self.to_dict()
        for name in changes:
            if name in TRAITS:
                data[name]=rng.choice([v for v in TRAITS[name] if v!=data[name]])
            elif name=="setup":
                data[name]=setup
            else:
                data[name]=punchline
        return Genome.parse(data)

    def cross(self,other,rng):
        data={f.name:rng.choice((getattr(self,f.name),getattr(other,f.name))) for f in fields(self)}
        return Genome.parse(data)

DEFAULT=Genome("o o","_=_","neutral","Mimbo tries to understand humans.","It has 47 open tabs and one unanswered question.")
