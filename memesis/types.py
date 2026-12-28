"""Domain objects and strict validation for untrusted model outputs."""
from dataclasses import asdict, dataclass, field
from typing import Any
import math

WEIGHTS = {"humor": .40, "originality": .25, "relatability": .15,
           "shareability": .15, "clarity": .05}

@dataclass(frozen=True)
class Meme:
    id: str
    generation: int
    caption: str
    premise: str
    format: str
    parents: tuple[str, ...] = ()
    origin: str = "seed"

    def public(self) -> dict[str, str]:
        """Content only: the judge never sees age, ancestry, or prior scores."""
        return {k: getattr(self, k) for k in ("caption", "premise", "format")}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Meme":
        return cls(**{**data, "parents": tuple(data.get("parents", []))})

@dataclass(frozen=True)
class Evaluation:
    scores: dict[str, float]
    reason: str

    @property
    def total(self) -> float:
        return round(sum(self.scores[k] * v for k, v in WEIGHTS.items()), 3)

    @classmethod
    def parse(cls, raw: Any) -> "Evaluation":
        if not isinstance(raw, dict) or set(raw.get("scores", {})) != set(WEIGHTS):
            raise ValueError("Judge must provide exactly the five score dimensions")
        scores = raw["scores"]
        if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 10 for v in scores.values()):
            raise ValueError("Scores must be finite numbers between 0 and 10")
        reason = raw.get("reason")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1000:
            raise ValueError("Judge reason must contain 1–1000 characters")
        return cls({k: float(v) for k, v in scores.items()}, reason.strip())
