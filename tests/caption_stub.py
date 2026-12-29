"""In-memory test double. Never used by the command-line application."""
from memesis.types import Evaluation, WEIGHTS


class CaptionStub:
    name = "model"
    model = "unit-test"

    def generate(self, slots, seed):
        return [
            {"caption": f"test candidate {seed}-{i}",
             "premise": "test scene", "format": "caption"}
            for i, _ in enumerate(slots)
        ]

    def judge(self, candidates, seed):
        return {candidate["id"]: Evaluation(dict.fromkeys(WEIGHTS, 5), "test double")
                for candidate in candidates}
