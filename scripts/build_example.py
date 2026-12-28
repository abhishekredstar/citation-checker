"""Run the homepage example through the real pipeline and save the result.

The page shows this saved result, so the demo works even when the daily quota is used up.
Run it again after changing a prompt or model: python -m scripts.build_example
"""

import asyncio
import json
from pathlib import Path

from app.config import get_settings
from app.gemini_client import GeminiClient
from app.pipeline import Document, check_answer

PATH = Path(__file__).parent.parent / "app/static/example.json"


async def main() -> None:
    example = json.loads(PATH.read_text())
    documents = [Document(s["title"], s["content"]) for s in example["sources"]]
    settings = get_settings()
    result = await check_answer(GeminiClient(settings), example["answer"], documents, settings)
    example["result"] = result.model_dump(mode="json")
    PATH.write_text(json.dumps(example, indent=2, ensure_ascii=False) + "\n")
    for claim in result.claims:
        print(f"{claim.label:20} quote_ok={claim.quote_verified!s:5} {claim.text}")


if __name__ == "__main__":
    asyncio.run(main())
