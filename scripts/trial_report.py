"""Compute diagnostics from complete, replay-verified model trial ledgers."""

import argparse
import json
import unicodedata
from pathlib import Path
from statistics import mean

from scripts.verify_live_trial import verify


def caption_key(candidate):
    genes = candidate["genome"]
    return tuple(" ".join(unicodedata.normalize("NFKC", genes[key]).casefold().split())
                 for key in ("setup", "punchline"))


def punchline_key(candidate):
    """Ignore punctuation and case, but keep the words in their original order."""
    text = unicodedata.normalize("NFKC", candidate["genome"]["punchline"]).casefold()
    return " ".join("".join(" " if unicodedata.category(ch).startswith("P") else ch
                            for ch in text).split())


def usage_summary(calls):
    known = [call["usage"] for call in calls if call["usage"] is not None]
    return {
        "responses": len(calls), "reported": len(known),
        "prompt": sum(row["prompt_tokens"] for row in known),
        "completion": sum(row["completion_tokens"] for row in known),
    }


def analyze(record):
    verify(record)  # Never present an incomplete or altered run as verified.
    state, calls = record["checkpoint"], record["calls"]
    previous = {}
    known_captions = set()
    known_punchlines = set()
    rounds = []
    for g in state["generations"]:
        candidates = g["candidates"]
        captions = {caption_key(candidate) for candidate in candidates}
        born = [c for c in candidates if c["birth"] == g["number"]]
        inherited = [c for c in born if c["parents"]]
        copies = [c for c in inherited if any(
            caption_key(c) == caption_key(previous[p][0]) for p in c["parents"]
        )]
        new_captions = {caption_key(c) for c in born} - known_captions
        punchlines = {punchline_key(c) for c in candidates}
        new_punchlines = {punchline_key(c) for c in born} - known_punchlines
        recycled_punchlines = sum(punchline_key(c) in known_punchlines for c in born)
        retained_deltas = [g["evaluations"][c["id"]]["score"] - previous[c["id"]][1]
                           for c in candidates if c["id"] in previous]
        by_caption = {}
        for candidate in candidates:
            by_caption.setdefault(caption_key(candidate), []).append(
                g["evaluations"][candidate["id"]]["score"])
        duplicate_spreads = [max(values) - min(values) for values in by_caption.values()
                             if len(values) > 1]
        champion = next(c for c in candidates if c["id"] == g["champion"])
        offset = (g["number"] - 1) * 2
        usage = usage_summary(calls[offset:offset + 2])
        rounds.append({
            "generation": g["number"],
            "candidates": len(candidates),
            "unique_captions": len(captions),
            "new_candidates": len(born),
            "new_distinct_captions": len(new_captions),
            "unique_punchlines": len(punchlines),
            "new_distinct_punchlines": len(new_punchlines),
            "recycled_punchline_births": recycled_punchlines,
            "inherited_candidates": len(inherited),
            "parent_caption_copies": len(copies),
            "retained_candidates": len(retained_deltas),
            "retained_score_mean_abs_change": round(mean(map(abs, retained_deltas)), 2) if retained_deltas else None,
            "duplicate_caption_max_score_spread": round(max(duplicate_spreads), 2) if duplicate_spreads else None,
            "champion": champion["id"],
            "champion_origin": champion["origin"],
            "champion_score": g["evaluations"][champion["id"]]["score"],
            "tokens": usage,
        })
        known_captions.update(captions)
        known_punchlines.update(punchlines)
        previous.update({c["id"]: (c, g["evaluations"][c["id"]]["score"]) for c in candidates})
    source = record["source"]
    return {
        "run_id": source.get("GITHUB_RUN_ID"),
        "attempt": source.get("GITHUB_RUN_ATTEMPT"),
        "seed": state["seed"],
        "verification": "offline replay verified",
        "inherited_rounds": record.get("resumed_from", {}).get("generations", 0),
        "creator": {"model": record["configuration"]["creator"], **usage_summary(calls[::2])},
        "judge": {"model": record["configuration"]["judge"], **usage_summary(calls[1::2])},
        "rounds": rounds,
    }


def render(reports):
    lines = [
        "# Model trial diagnostics", "",
        "Computed from the saved, replay-verified external model responses. No additional API calls.",
        "Caption identity uses normalized setup and punchline text, not semantic similarity or visual identity.",
        "Punchline identity ignores punctuation, case and whitespace. Recycled births reuse a punchline from an earlier round, even with a different setup.",
        "Identical text can receive different scores because ASCII appearance can vary.",
        "Changes in a retained candidate's score reflect a new judging context, not a mutation.",
        "Resumed ledgers include earlier rounds; totals across separate ledgers must not be added as independent observations.",
        "Only reported token counts are shown; missing usage is unknown, not zero-cost.", "",
    ]
    def cell(value):
        return "—" if value is None else str(value)

    for report in reports:
        run_id, attempt = report["run_id"], report["attempt"]
        lines += [f"## Run {run_id}-{attempt}", "",
                  f"Seed {report['seed']}; {len(report['rounds'])} verified rounds; "
                  f"{report['inherited_rounds']} inherited rounds.", "",
                  "| Role | Model | Usage coverage | Prompt tokens | Completion tokens |",
                  "| --- | --- | ---: | ---: | ---: |"]
        for role in ("creator", "judge"):
            u = report[role]
            lines.append(f"| {role} | `{u['model']}` | {u['reported']}/{u['responses']} | "
                         f"{u['prompt'] if u['reported'] else '—'} | {u['completion'] if u['reported'] else '—'} |")
        lines += ["", "| Gen | Unique text / population | New distinct text | Parent copies / inherited births | Retained mean abs. score change | Duplicate score spread | Champion score | Origin |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
        for g in report["rounds"]:
            lines.append(f"| {g['generation']} | {g['unique_captions']}/{g['candidates']} | "
                         f"{g['new_distinct_captions']} | {g['parent_caption_copies']}/{g['inherited_candidates']} | "
                         f"{cell(g['retained_score_mean_abs_change'])} | {cell(g['duplicate_caption_max_score_spread'])} | "
                         f"{g['champion_score']} | {g['champion_origin']} |")
        lines += ["", "| Gen | Unique punchlines / population | New distinct punchlines | Recycled punchline births / all births |",
                  "| ---: | ---: | ---: | ---: |"]
        for g in report["rounds"]:
            lines.append(f"| {g['generation']} | {g['unique_punchlines']}/{g['candidates']} | "
                         f"{g['new_distinct_punchlines']} | "
                         f"{g['recycled_punchline_births']}/{g['new_candidates']} |")
        lines += ["", f"[Recorded trial ledger](run-{run_id}-{attempt}.json) · "
                  f"[Actions run](https://github.com/qwestive-dev/Memesis/actions/runs/{run_id})", ""]
    return "\n".join(lines)


def load(directory):
    reports = []
    for path in sorted(directory.glob("run-*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["execution"] != "external HTTPS endpoint":
            raise ValueError("Expected an external trial")
        reports.append(analyze(record))
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("examples/live"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()
    reports = load(args.directory)
    content = render(reports) if args.format == "markdown" else json.dumps(reports, indent=2) + "\n"
    if args.out:
        args.out.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
