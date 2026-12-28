"""Evaluation metrics. Written out in full so the reported numbers are easy to audit."""

import math

from app.schemas import Label

LABELS = [label.value for label in Label]
INVALID = "invalid"  # the model's reply contained no usable label


def confusion_matrix(truth: list[str], predicted: list[str]) -> dict[str, dict[str, int]]:
    matrix = {t: dict.fromkeys([*LABELS, INVALID], 0) for t in LABELS}
    for t, p in zip(truth, predicted, strict=True):
        matrix[t][p] += 1
    return matrix


def per_label(matrix: dict[str, dict[str, int]]) -> dict[str, dict[str, float]]:
    scores = {}
    for label in LABELS:
        hits = matrix[label][label]
        predicted = sum(row[label] for row in matrix.values())
        actual = sum(matrix[label].values())
        precision = hits / predicted if predicted else 0.0
        recall = hits / actual if actual else 0.0
        total = precision + recall
        scores[label] = {
            "precision": precision,
            "recall": recall,
            "f1": 2 * precision * recall / total if total else 0.0,
            "count": actual,
        }
    return scores


def accuracy(truth: list[str], predicted: list[str]) -> float:
    return sum(t == p for t, p in zip(truth, predicted, strict=True)) / len(truth)


def wilson_interval(rate: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval for a proportion. With n=100 it is roughly +/-6 to 10 points."""
    denominator = 1 + z**2 / n
    centre = (rate + z**2 / (2 * n)) / denominator
    margin = z * math.sqrt(rate * (1 - rate) / n + z**2 / (4 * n**2)) / denominator
    return centre - margin, centre + margin


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]
