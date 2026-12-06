# Live benchmark results

## gemini:gemini-3.5-flash-lite

Attempted 32, valid 32, accuracy on valid answers 84%. Status counts: {'ok': 32}.

| Family | Valid | Accuracy | Majority-answer baseline |
|---|---|---|---|
| chart | 6/6 | 100% | 14% |
| counting | 6/6 | 100% | 31% |
| grid | 6/6 | 100% | 14% |
| maze | 2/2 | 0% | 33% |
| pattern | 6/6 | 50% | 31% |
| spatial | 6/6 | 100% | 25% |

| Family / level | Valid | Accuracy |
|---|---|---|
| chart/easy | 2/2 | 100% |
| chart/hard | 2/2 | 100% |
| chart/medium | 2/2 | 100% |
| counting/easy | 2/2 | 100% |
| counting/hard | 2/2 | 100% |
| counting/medium | 2/2 | 100% |
| grid/easy | 2/2 | 100% |
| grid/hard | 2/2 | 100% |
| grid/medium | 2/2 | 100% |
| maze/expert | 2/2 | 0% |
| pattern/easy | 2/2 | 100% |
| pattern/hard | 2/2 | 50% |
| pattern/medium | 2/2 | 0% |
| spatial/easy | 2/2 | 100% |
| spatial/hard | 2/2 | 100% |
| spatial/medium | 2/2 | 100% |

| Variant | Valid | Accuracy |
|---|---|---|
| counterfactual | 16/16 | 88% |
| original | 16/16 | 81% |

Counterfactual pairs with two valid answers: 16; both correct 13 (paired accuracy 81%); original right but counterfactual wrong 0.

Small samples: treat differences of a few tasks as noise. Provider errors, empty and truncated outputs are excluded from accuracy and counted separately.

(Run e29d9abb. Raw per-row CSV: results/live/e29d9abb*.csv)
