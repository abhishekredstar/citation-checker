# Citation Checker

Citation Checker tells product teams which claims in an AI-generated answer are really supported by its sources, before users see the answer.

<!-- LIVE_DEMO: add the public link here after deploying -->

## Architecture

```mermaid
flowchart TD
    A[Answer + sources] --> B{Size, rate limit, cache}
    B -->|text or fetched URL| C[Split sources into chunks]
    B --> D[Extract claims<br/>Gemini, JSON schema]
    C --> E[Embed chunks]
    D --> F[Embed claims]
    E --> G[Top 4 chunks per claim<br/>cosine similarity]
    F --> G
    G --> H[Verify each claim<br/>Gemini, JSON schema]
    H --> I[Check in code that the<br/>quote is in the source]
    I --> J[Score + highlighted answer]
```

Claim extraction and source embedding run at the same time. Claims are then verified in parallel.

## Evaluation

<!-- RESULTS:START -->
**Not run yet.** The numbers will be added here from `results/test/report.md`.
<!-- RESULTS:END -->

**About the test set.** `data/eval_set.jsonl` has 100 claim-source pairs: 40 supported, 30 partially supported and 30 unsupported. **It was created with AI assistance and is to be reviewed by me**, item by item, with [the checklist](data/REVIEW_CHECKLIST.md). The number of items reviewed so far is printed in every report.

- The ten source documents are fictional, so a model cannot answer from memory. They come in look-alike pairs, such as two models of one product, so that a right fact from the wrong source is a real trap.
- Tricky cases: wrong numbers, wrong dates, right fact but wrong source, overstated claims, and claims that mix two sources.
- Prompts are tuned only on `data/dev_set.jsonl`, 20 items that share no documents with the test set.

**Versions compared**

| Version | Input | Prompt | Reply |
|---|---|---|---|
| `baseline` | whole source | one plain question | free text |
| `no_retrieval` | whole source | full label rules | JSON schema |
| `full` | top 4 chunks | full label rules | JSON schema |

`baseline` and `full` differ in two ways, so `no_retrieval` shows which change made the difference.

The eval measures verification only. It does not measure the quality of claim extraction.

## Key decisions and trade-offs

- **Chunks of 150 words with 30 words of overlap, split at sentences.** Small chunks give the model less to misread and a more precise quote. The overlap keeps a fact that spans two sentences together. The cost is that a condition stated far from its fact can be missed.
- **Top 4 chunks per claim.** One claim can need two passages, sometimes from two sources. If the sources make four chunks or fewer, retrieval is skipped, because every chunk would be used anyway.
- **No vector database.** Input is capped at 40,000 characters, or a few dozen chunks. A NumPy dot product is enough.
- **JSON schema output.** Parsing cannot fail on wording, and labels are limited to three values. The label is the last field, so the model writes its evidence and reason before it decides.
- **Quotes are checked in code.** Models sometimes invent quotes. Any quote that is not in the source is flagged in the interface.
- **One call per claim.** Checking all claims in one call would be cheaper, but one claim could influence another. Separate calls also run in parallel.
- **Plain HTML, CSS and JavaScript.** It is one page with little state. React would add a build step and no benefit.
- **Interactions API with `store=False`.** Google recommends this API but keeps requests by default. Visitors' text should not be kept.

**Protecting the quota:** 10 checks a minute per IP, a global daily cap, input size limits and a result cache. These live in memory, so they reset on restart and need a single process. Running several instances would need shared storage such as Redis.

**Fetching URLs safely:** each address, including every redirect, is checked and private ones are refused. The connection then goes to the exact IP that was checked.

## Cost and speed

<!-- COST:START -->
**Not measured yet.**
<!-- COST:END -->

## Limits

- It checks answers against sources, not against the truth. If a source is wrong, a wrong claim is marked as supported.
- Claims that need reasoning across many documents can fail, because only four chunks are read per claim.
- "Partially supported" is a judgement call. People disagree on it too.
- Tables, images, PDFs and pages that need JavaScript are not read.
- The test set is small, English only and synthetic. Real answers are messier.

## Next steps

1. Label 200 real chatbot answers with two people, and report how often they agree.
2. Add keyword search next to embeddings, for exact numbers and names.
3. Send only uncertain claims to a stronger model, and measure the gain against the cost.

## Run locally

Needs Python 3.12 or newer.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env    # then add your Gemini API key to .env
uvicorn app.main:app --reload
```

Open http://localhost:8000.

```bash
pytest                                # no key or network needed
python -m scripts.run_eval --set dev  # quick check on 20 items
python -m scripts.run_eval            # full eval, writes to results/test/
```

On a small quota, add `--rpm 10`. If the quota runs out, continue later with `--resume`.

All settings, including the model name and prices, are in [`app/config.py`](app/config.py) and can be changed with environment variables.

## Deploy to Render (free)

1. Push this repository to GitHub.
2. In [Render](https://dashboard.render.com), choose **New > Blueprint** and select the repository. It reads `render.yaml`.
3. Enter `GEMINI_API_KEY` and `GITHUB_URL` when asked.
4. Open `https://<your-service>.onrender.com/health`. It should show `"gemini_configured": true`.

The free plan sleeps after 15 minutes without visitors, and the next visit takes about a minute to load.
