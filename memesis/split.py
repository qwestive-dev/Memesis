"""Optional independent model judge; preserve both model identities."""
import os
from .model import ModelBackend

class SplitBackend:
    name = "model"

    def __init__(self, creator: ModelBackend, judge: ModelBackend):
        self.creator, self.evaluator = creator, judge
        self.model = f"{creator.model} -> judge:{judge.model}"

    def generate(self, slots, seed):
        return self.creator.generate(slots,seed)

    def judge(self, candidates, seed):
        return self.evaluator.judge(candidates,seed)

def configured_backend():
    creator = ModelBackend.from_env()
    judge_model = os.getenv("MEMESIS_JUDGE_MODEL")
    if not judge_model:
        return creator
    judge_endpoint = os.getenv("MEMESIS_JUDGE_ENDPOINT", creator.endpoint)
    # Do not forward creator credentials to a different endpoint.
    judge_key = os.getenv("MEMESIS_JUDGE_API_KEY",
                          creator.api_key if judge_endpoint == creator.endpoint else "")
    return SplitBackend(creator, ModelBackend(judge_endpoint, judge_model, judge_key))
