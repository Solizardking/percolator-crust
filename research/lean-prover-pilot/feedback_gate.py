"""Offline, fixture-only proof candidate classification. Does not execute model text."""
import json
import re
import sys
from pathlib import Path

def classify(text: str, finish_reason: str) -> list[str]:
    reasons = []
    if finish_reason == "length":
        reasons.append("token_budget_exhausted")
    if re.search(r"\bsplit_ifs\b|\baesop\b|\blinarith\b|\bnlinarith\b|\bnorm_num\b", text):
        reasons.append("mathlib_tactic_in_core_profile")
    if re.search(r"\b(sorry|admit|axiom|native_decide)\b", text):
        reasons.append("disallowed_proof_construct")
    if not text.strip():
        reasons.append("empty_candidate")
    return reasons

def main():
    data = json.loads(Path(sys.argv[1]).read_text())["response"]["choices"][0]
    raw = data.get("text", data.get("message", {}).get("content", ""))
    reasons = classify(raw, data.get("finish_reason", ""))
    print(json.dumps({"status": "rejected" if reasons else "human_review_required",
                      "reasons": reasons, "candidate_executed": False}, sort_keys=True))

if __name__ == "__main__":
    main()
