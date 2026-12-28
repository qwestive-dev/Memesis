"""Backend interface shared by scripted and live model adapters."""
from typing import Protocol
from .types import Evaluation

class Backend(Protocol):
    name: str
    model: str | None

    def generate(self, slots: list[dict], seed: int) -> list[dict]: ...
    def judge(self, candidates: list[dict], seed: int) -> dict[str, Evaluation]: ...

def validate_candidates(raw: object, count: int) -> list[dict]:
    if not isinstance(raw, list) or len(raw) != count:
        raise ValueError(f"Generator must return exactly {count} candidates")
    result = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Candidate must be a JSON object")
        cleaned = {}
        for key, limit in (("caption", 280), ("premise", 500), ("format", 80)):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError(f"Invalid candidate {key}")
            cleaned[key] = value.strip()
        result.append(cleaned)
    return result
