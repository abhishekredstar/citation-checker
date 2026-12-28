"""Run the demo examples through the real pipeline and save the results.

The page shows these saved results, so the demo works even when the daily quota is used up.

    python -m scripts.build_examples        # only examples without a result
    python -m scripts.build_examples --all  # all of them, after changing a prompt or model
"""

import argparse
import asyncio
import json
from pathlib import Path

from app.config import get_settings
from app.gemini_client import GeminiClient
from app.pipeline import Document, check_answer

PATH = Path(__file__).parent.parent / "app/static/examples.json"


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--pause", type=float, default=10, help="seconds between examples")
    args = parser.parse_args()

    settings = get_settings()
    client = GeminiClient(settings)
    examples = json.loads(PATH.read_text())
    for number, example in enumerate(examples, start=1):
        if example["result"] and not args.all:
            continue
        documents = [Document(s["title"], s["content"]) for s in example["sources"]]
        result = await check_answer(client, example["answer"], documents, settings)
        example["result"] = result.model_dump(mode="json")
        PATH.write_text(json.dumps(examples, indent=2, ensure_ascii=False) + "\n")
        print(f"\n{number}. {example['title']}")
        for claim in result.claims:
            print(f"   {claim.label:20} quote_ok={claim.quote_verified!s:5} {claim.text}")
        await asyncio.sleep(args.pause)


if __name__ == "__main__":
    asyncio.run(main())
