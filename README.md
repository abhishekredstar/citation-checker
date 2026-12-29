# Citation Checker

[![CI](https://github.com/abhishekredstar/citation-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/abhishekredstar/citation-checker/actions/workflows/ci.yml)

**Citation Checker tells product teams which claims in an AI-generated answer are really supported by its sources, before users see the answer.**

### [Try the live demo](https://citation-checker-4tse.onrender.com)

It runs on a free server that sleeps when idle, so the first visit can take about a minute to load.

![An AI answer with each claim highlighted as supported, partly supported or unsupported, with a line from the selected claim to the sentence in the source that proves it](docs/result-desktop.jpg)

The page comes with **20 examples, from easy to hard**. They include a wrong number, swapped facts from two products, a plan reported as done, double negatives, and a source that tries to trick the AI. Each has a saved result from a real run, and can be run again live.

## The problem

Chatbots, AI search and support assistants often cite sources that do not say what the answer claims. The answer looks trustworthy because it has a citation, so nobody checks.

In the example above, a support assistant says headphones can be returned within **60 days**. The policy it cites says **30**. Citation Checker catches this, shows the sentence that proves it, and does the same for every other claim in the answer.

## At a glance

| | |
|---|---|
| **What it does** | Splits an answer into single claims, finds the evidence for each one, and labels it supported, partially supported or unsupported |
| **Main result** | On a 100-item test set, it flagged all 60 claims that were not fully supported and raised no false alarms on the 40 that were. [About the test set](#about-the-test-set) |
| **Weak spot** | It called 16 of 30 partially supported claims "unsupported", so three-label accuracy is 84% |
| **Cost** | $0.56 (about ₹52) per 1,000 claims verified |
| **Speed** | 1.8 s per claim on average, 2.2 s at p95. A full check of 8 claims took 4.6 s |
| **Stack** | Python, FastAPI, Google Gemini (`google-genai`), NumPy, plain HTML/CSS/JS, Docker, GitHub Actions |
| **Tests** | 135 tests that run without an API key |

You can also [run it yourself with Docker](#run-it), using a free Gemini key.

## How it works

```mermaid
flowchart TD
    A[Answer + sources] --> B{Size, rate limit, cache}
    B -->|pasted text or fetched URL| C[Split sources into chunks]
    B --> D[Extract claims<br/>Gemini, JSON schema]
    C --> E[Embed chunks]
    D --> F[Embed claims]
    E --> G[Top 4 chunks per claim<br/>cosine similarity]
    F --> G
    G --> H[Verify each claim<br/>Gemini, JSON schema]
    H --> I[Check in code that the<br/>quote is in the source]
    I --> J[Score + highlighted answer]
```

1. **Extract.** Gemini splits the answer into claims of one fact each, and returns the exact words each claim came from. Those words are matched back to the answer for highlighting.
2. **Retrieve.** Sources are cut into chunks of about 150 words. Gemini embeddings find the four chunks closest to each claim.
3. **Verify.** For each claim, Gemini gets only those chunks. It returns a quote, an explanation and a label in a fixed JSON format.
4. **Check the quote.** Plain code confirms that the quote is really in the source. If it is not, the interface says so.

Extraction and source embedding run at the same time, and claims are verified in parallel.

<details>
<summary>What one verified claim looks like</summary>

```json
{
  "id": 3,
  "text": "Return shipping is free for every order in the EU.",
  "start": 92,
  "end": 142,
  "label": "partially_supported",
  "evidence_quote": "Return shipping is free for orders delivered within the European Union, except for products bought in a sale, where the customer pays for the return label.",
  "quote_verified": true,
  "source_index": 0,
  "explanation": "The claim states return shipping is free for every order in the EU, but the text makes an exception for products bought in a sale."
}
```

This is real output. The full result is in [`app/static/examples.json`](app/static/examples.json).

</details>

## Evaluation

Three versions ran on the same 100 claims with `gemini-3.5-flash-lite`, on 28 December 2026.

| | Baseline prompt | Structured, no retrieval | **Full pipeline** |
|---|---|---|---|
| Source text the model sees | everything | everything | top 4 chunks |
| Prompt | one plain question | label rules | label rules |
| Reply | free text | JSON schema | JSON schema |
| **Accuracy** | 81% | 83% | **84%** |
| 95% confidence interval | 72 to 87% | 74 to 89% | 76 to 90% |
| Macro F1 | 0.77 | 0.80 | **0.81** |
| Mean latency per claim | 1.09 s | 1.14 s | 1.84 s |
| p95 latency per claim | 1.43 s | 1.44 s | 2.18 s |
| Cost per 1,000 claims | $0.49 / ₹46 | $0.56 / ₹52 | $0.56 / ₹52 |

**Precision / recall / F1 per label**

| | Baseline prompt | Structured, no retrieval | Full pipeline |
|---|---|---|---|
| supported | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| partially supported | 1.00 / 0.37 / 0.54 | 1.00 / 0.43 / 0.60 | 1.00 / 0.47 / 0.64 |
| unsupported | 0.61 / 1.00 / 0.76 | 0.64 / 1.00 / 0.78 | 0.65 / 1.00 / 0.79 |

**Confusion matrix, full pipeline**

| True label | Predicted supported | Predicted partial | Predicted unsupported |
|---|---|---|---|
| supported (40) | **40** | 0 | 0 |
| partially supported (30) | 0 | **14** | 16 |
| unsupported (30) | 0 | 0 | **30** |

### What the numbers say

- **The full pipeline is not clearly better than the baseline.** They disagreed on 7 of 100 items, and the pipeline was right on 5 of them. That can easily be chance.
- **Retrieval did not improve accuracy here, and it added 0.7 s per claim.** The test sources are only about 550 words each, so the model can read all of them. Retrieval should matter more with long sources, but this test does not prove that.
- **What the pipeline adds is evidence.** It returns a quote and a reason in a fixed format. 99% of its quotes were found word for word in the source. The baseline returns only prose.
- **Every error is the same kind.** All 16 are partially supported claims marked as unsupported. The model treats one wrong or missing detail as a failure of the whole claim. For example, "employees get a laptop, a monitor, a headset and a printer" was rejected because the source does not mention a printer.
- **Errors go in the safer direction.** No bad claim was passed as supported, by any version. This also suggests that the test set is too easy at that boundary.

Accuracy by type of claim, full pipeline: wrong number, wrong date and wrong source 100%, plain 96%, mixed sources 56%, overstated 50%.

### About the test set

The test set is synthetic, and its labels have not been independently checked yet, so treat the scores as a first measurement. The label rules and a review sheet are in [the checklist](data/REVIEW_CHECKLIST.md).

- [`data/eval_set.jsonl`](data/eval_set.jsonl) has 40 supported, 30 partially supported and 30 unsupported claims.
- The ten source documents are fictional, so the model cannot answer from memory. They come in look-alike pairs, such as two models of one product, so that a right fact from the wrong source is a real trap.
- Tricky cases include wrong numbers, wrong dates, facts from the wrong source, overstated claims, and claims that mix two sources.
- Prompts were tuned only on [`data/dev_set.jsonl`](data/dev_set.jsonl), 20 items that share no documents with the test set. Three prompt versions all scored 90% there. The final one was committed before the test run.
- The eval measures verification only. It does not measure the quality of claim extraction.

Every prediction is in [`results/test/`](results/test), so the numbers can be checked.

## Key decisions and trade-offs

- **Chunks of 150 words with 30 words of overlap, split at sentences.** Small chunks leave the model less to misread. The overlap keeps a fact that spans two sentences together. The cost is that a condition stated far from its fact can be missed. I chose these sizes by reasoning, not by testing alternatives.
- **Top 4 chunks per claim.** One claim can need two passages, sometimes from two sources. If the sources make four chunks or fewer, retrieval is skipped, because every chunk would be used anyway.
- **No vector database.** Input is capped at 40,000 characters, which is a few dozen chunks. A NumPy dot product is enough.
- **JSON schema output.** Parsing does not depend on wording, and only three labels are possible. The label is the last field, so the model writes its evidence and reason before it decides.
- **Quotes are checked in code.** Models sometimes reword or invent quotes, so none is trusted without a check.
- **One call per claim.** Checking all claims in one call would be cheaper, but one claim could influence another. Separate calls also run in parallel.
- **Plain HTML, CSS and JavaScript.** It is one page with little state. React would add a build step and no benefit.

## Built for real use

- **Quota protection:** 10 checks a minute per IP, a global daily cap, input size limits, and a cache for identical inputs. All of this lives in memory, so it needs a single process. Running several copies would need shared storage such as Redis.
- **Errors:** retries with backoff and jitter, one internal error type for the SDK's two error families, and a clear message in the interface.
- **Safe URL fetching:** each address and redirect is checked, private addresses are refused, and the connection goes to the exact IP that was checked. This stops visitors from using the server to reach internal systems.
- **Privacy:** Gemini's Interactions API stores requests by default, so it is called with `store=False`. The API key is never logged.
- **Accessibility:** labels differ by underline style as well as colour, highlights work from the keyboard, animations are off for visitors who ask for reduced motion, and the page supports dark mode and phones.

<img src="docs/result-mobile.jpg" alt="The same result on a phone, with the evidence in a panel at the bottom" width="260">

## Cost and speed

- **Verification:** $0.56 (₹52) per 1,000 claims, including embeddings. This uses token counts from the API and paid prices of $0.30 per million input tokens, $2.50 per million output tokens and $0.20 per million embedding tokens. One dollar was about ₹93.
- **A full check:** the first example, with 8 claims and two short sources, cost $0.0039 and took 4.6 s, including claim extraction.
- **Latency:** 1.8 s per claim on average and 2.2 s at p95, not counting about 0.7 s to embed each set of sources once. It was measured on the free tier, from one laptop.

## Limits

- It checks answers against sources, not against the truth. If a source is wrong, a wrong claim is marked as supported.
- It often calls a partially supported claim unsupported, as the results show.
- Claims that need reasoning across many documents can fail, because only four chunks are read per claim.
- Tables, images, PDFs and pages that need JavaScript are not read.
- The test set is small, English only and synthetic. Real answers are messier.

## Next steps

1. **Fix the partial label.** Judge each detail of a claim separately and work out the label in code, instead of asking the model for one overall label.
2. **Build a harder test set.** Use real chatbot answers and long sources, with labels from two people and a measure of how often they agree.
3. **Test whether retrieval pays off.** Compare chunk sizes and values of k on long documents, and add keyword search for exact numbers and names.

## Run it

You need a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/abhishekredstar/citation-checker.git
cd citation-checker
cp .env.example .env    # then add your key to .env
```

**With Docker**

```bash
docker build -t citation-checker .
docker run --rm -p 8000:8000 --env-file .env citation-checker
```

**With Python 3.12 or newer**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app
```

Open http://localhost:8000. The API documentation is at `/docs`.

**Tests and evaluation**

```bash
pytest                                # no key or network needed
python -m scripts.run_eval --set dev  # 20 items
python -m scripts.run_eval --rpm 20   # full eval, about 16 minutes on the free tier
```

If the quota runs out, add `--resume` to continue later. All settings, including the model and prices, are in [`app/config.py`](app/config.py) and can be changed with environment variables.

## Deploy

The repository includes a [Render](https://render.com) Blueprint for the free plan.

1. In Render, choose **New > Blueprint** and select this repository.
2. Enter `GEMINI_API_KEY` and `GITHUB_URL` when asked.
3. Open `/health` on the new address. It should show `"gemini_configured": true`.

The free plan sleeps after 15 minutes without visitors, and the next visit takes about a minute to load.

## Project structure

```
app/
  main.py            HTTP layer: limits, cache, error messages
  pipeline.py        extract, retrieve, verify, score
  extraction.py      answer to claims
  chunking.py        sources to overlapping chunks
  retrieval.py       embeddings and similarity search
  verification.py    prompt, verdict and quote check
  gemini_client.py   SDK wrapper: retries, JSON, token counts
  fetcher.py         safe URL download and text extraction
  rate_limit.py      per-IP limit and daily cap
  static/            the web page
data/                test set, dev set and review checklist
scripts/             evaluation and helper scripts
results/             predictions and metrics
tests/               135 tests
```
