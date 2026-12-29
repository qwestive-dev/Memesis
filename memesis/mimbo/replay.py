"""Reproduce a standalone local run from its seed and search settings."""

from .engine import new_experiment, next_generation
from .policy import Policy


def verify_replay(state: dict) -> int:
    """Return the number of matching generations, or raise on the first difference."""
    if state.get("kind") != "mimbo" or state.get("backend") != "heuristic":
        raise ValueError("Replay requires a local Mimbo checkpoint")
    history = state.get("generations")
    if not isinstance(history, list) or not history:
        raise ValueError("Replay requires at least one completed generation")
    try:
        if any("migration" in candidate
               for generation in history for candidate in generation["candidates"]):
            raise ValueError("Replay does not support migrated populations; use the island study verifier")
        replay = new_experiment(
            state["seed"], state["population"], policy=Policy.from_state(state)
        )
        metadata = {key: value for key, value in state.items() if key != "generations"}
        expected = {key: value for key, value in replay.items() if key != "generations"}
        if metadata != expected:
            raise ValueError("Checkpoint metadata differs from the local engine")
        for number, saved in enumerate(history, 1):
            replay = next_generation(replay)
            actual = replay["generations"][-1]
            if saved != actual:
                fields = sorted(key for key in saved.keys() | actual.keys()
                                if saved.get(key) != actual.get(key) or
                                (key in saved) != (key in actual))
                raise ValueError(f"Replay mismatch at generation {number}: {', '.join(fields)}")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid Mimbo checkpoint") from exc
    return len(history)
