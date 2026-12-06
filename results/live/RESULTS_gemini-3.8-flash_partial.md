# Live benchmark results

## gemini:gemini-3.8-flash

Attempted 14, valid 11, accuracy on valid answers 100%. Status counts: {'ok': 11, 'error': 3}.

| Family | Valid | Accuracy | Majority-answer baseline |
|---|---|---|---|
| chart | 3/3 | 100% | 14% |
| counting | 2/3 | 100% | 31% |
| grid | 2/3 | 100% | 14% |
| pattern | 1/2 | 100% | 31% |
| spatial | 3/3 | 100% | 25% |

| Family / level | Valid | Accuracy |
|---|---|---|
| chart/easy | 1/1 | 100% |
| chart/hard | 1/1 | 100% |
| chart/medium | 1/1 | 100% |
| counting/easy | 1/1 | 100% |
| counting/hard | 0/1 | n/a |
| counting/medium | 1/1 | 100% |
| grid/easy | 1/1 | 100% |
| grid/hard | 0/1 | n/a |
| grid/medium | 1/1 | 100% |
| pattern/easy | 1/1 | 100% |
| pattern/medium | 0/1 | n/a |
| spatial/easy | 1/1 | 100% |
| spatial/hard | 1/1 | 100% |
| spatial/medium | 1/1 | 100% |

| Variant | Valid | Accuracy |
|---|---|---|
| original | 11/14 | 100% |

Counterfactual pairs with two valid answers: 0; both correct 0 (paired accuracy n/a); original right but counterfactual wrong 0.

Small samples: treat differences of a few tasks as noise. Provider errors, empty and truncated outputs are excluded from accuracy and counted separately.
