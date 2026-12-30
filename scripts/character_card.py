"""Export Mimbo's latest verified personality as JSON for drafting social posts."""

import argparse
import json
from pathlib import Path

from memesis.mimbo.personality import character_card
from scripts.verify_live_trial import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    args = parser.parse_args()
    record = json.loads(args.trial.read_text(encoding="utf-8"))
    verify(record)
    print(json.dumps(character_card(record["checkpoint"]["generations"]), indent=2,
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
