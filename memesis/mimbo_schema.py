"""Exact keyed-output schemas for Mimbo's two structured model calls."""

from .types import WEIGHTS


def object_schema(properties: dict) -> dict:
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def slot_keys(size: int) -> list[str]:
    return [f"slot_{i}" for i in range(1, size + 1)]


def structured_output(data: dict) -> tuple[dict, str] | None:
    if "allowed_traits" in data and "slots" in data:
        traits = data["allowed_traits"]
        properties = {name: {"type": "string", "enum": list(values)}
                      for name, values in traits.items()}
        properties.update(setup={"type": "string"}, punchline={"type": "string"})
        genome = object_schema(properties)
        keys = slot_keys(len(data["slots"]))
        schema = object_schema({"genomes": object_schema({key: genome for key in keys})})
        instructions = (
            "For this structured response, override the array example above: "
            "genomes must be an object keyed by " + ", ".join(keys) +
            ". Each key corresponds to that numbered slot in input order. "
            "Return every slot exactly once, with its own complete genome."
        )
        name = "mimbo_genomes"
    elif data.get("candidates") and all(
        isinstance(c, dict) and "ascii" in c and "id" in c for c in data["candidates"]
    ):
        keys = [c["id"] for c in data["candidates"]]
        scores = object_schema({key: {"type": "number"} for key in WEIGHTS})
        evaluation = object_schema({"scores": scores, "reason": {"type": "string"}})
        schema = object_schema({"evaluations": object_schema({key: evaluation for key in keys})})
        instructions = (
            "For this structured response, override the array example above: "
            "evaluations must be an object keyed by the exact supplied candidate IDs. "
            "Return each ID once as a key; do not add an id field inside a score object."
        )
        name = "mimbo_judgments"
    else:
        return None

    return {"type": "json_schema", "json_schema": {
        "name": name, "strict": True, "schema": schema}}, instructions
