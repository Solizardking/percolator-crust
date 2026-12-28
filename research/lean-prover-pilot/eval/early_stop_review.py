"""Classify one-line educational proof proposals without executing model code."""
import json
import sys
from pathlib import Path

def review_boundary(response):
    choice = response["response"]["choices"][0]
    text = choice.get("text", "").strip()
    if choice.get("finish_reason") != "stop":
        return {"status": "reject_incomplete", "executed": False}
    if not text or "\n" in text or "```" in text:
        return {"status": "reject_format", "executed": False}
    return {"status": "human_review_required", "candidate": text, "executed": False}

if __name__ == "__main__":
    print(json.dumps(review_boundary(json.loads(Path(sys.argv[1]).read_text())), sort_keys=True))
