Model `gemini-3.5-flash-lite`, thinking `minimal`, 100 items (0 reviewed by a person), run 2026-12-28.

| | baseline | no_retrieval | full |
|---|---|---|---|
| Accuracy | 81.0% | 83.0% | 84.0% |
| 95% interval | 72% to 87% | 74% to 89% | 76% to 90% |
| Macro F1 | 0.765 | 0.795 | 0.809 |
| Latency per claim, mean | 1.09 s | 1.14 s | 1.84 s |
| Latency per claim, p95 | 1.43 s | 1.44 s | 2.18 s |
| Cost per 1,000 claims | $0.49 / ₹46 | $0.56 / ₹52 | $0.56 / ₹52 |

Precision / recall / F1 per label:

| | baseline | no_retrieval | full |
|---|---|---|---|
| supported | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| partially_supported | 1.00 / 0.37 / 0.54 | 1.00 / 0.43 / 0.60 | 1.00 / 0.47 / 0.64 |
| unsupported | 0.61 / 1.00 / 0.76 | 0.64 / 1.00 / 0.78 | 0.65 / 1.00 / 0.79 |

Accuracy by category:

| | baseline | no_retrieval | full |
|---|---|---|---|
| mixed_sources | 69% | 56% | 56% |
| overstated | 43% | 57% | 50% |
| plain | 88% | 92% | 96% |
| wrong_date | 100% | 100% | 100% |
| wrong_number | 100% | 100% | 100% |
| wrong_source | 100% | 100% | 100% |

Confusion matrix, baseline (rows: true label, columns: predicted):

| | supported | partially_supported | unsupported | invalid |
|---|---|---|---|---|
| supported | 40 | 0 | 0 | 0 |
| partially_supported | 0 | 11 | 19 | 0 |
| unsupported | 0 | 0 | 30 | 0 |

Confusion matrix, no_retrieval (rows: true label, columns: predicted):

| | supported | partially_supported | unsupported |
|---|---|---|---|
| supported | 40 | 0 | 0 |
| partially_supported | 0 | 13 | 17 |
| unsupported | 0 | 0 | 30 |

Confusion matrix, full (rows: true label, columns: predicted):

| | supported | partially_supported | unsupported |
|---|---|---|---|
| supported | 40 | 0 | 0 |
| partially_supported | 0 | 14 | 16 |
| unsupported | 0 | 0 | 30 |
