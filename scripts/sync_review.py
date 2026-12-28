"""Copy the ticks in data/REVIEW_CHECKLIST.md into the `reviewed` field of eval_set.jsonl."""

import json
import re
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"


def ticked_ids(checklist: str) -> set[str]:
    return set(re.findall(r"^- \[[xX]\] \*\*(\d+)\*\*", checklist, re.MULTILINE))


def main() -> None:
    ticked = ticked_ids((DATA / "REVIEW_CHECKLIST.md").read_text())
    path = DATA / "eval_set.jsonl"
    items = [json.loads(line) for line in path.read_text().splitlines()]
    for item in items:
        item["reviewed"] = item["id"] in ticked
    path.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))
    print(f"{sum(i['reviewed'] for i in items)} of {len(items)} items reviewed")


if __name__ == "__main__":
    main()
