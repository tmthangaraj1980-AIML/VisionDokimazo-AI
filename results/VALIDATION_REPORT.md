# Offline validation report

Dataset `warehouse_dataset`: 192 originals + 192 answer-changing counterfactuals (generator `final-1`, seed 100, 12 per level).

| Check (all tasks) | Passed |
|---|---|
| Decoded from pixels + question equals reference answer | 384/384 |
| Wrong answer rejected | 384/384 |
| Question from another family rejected | 384/384 |
| Blank image rejected | 384/384 |
| Single flipped pixel rejected | 384/384 |
| Swapped background-theme pixel rejected | 384/384 |

Counterfactual answer differs from original: 192/192.

Majority-answer baseline (in-sample): chart 14%, counting 31%, grid 14%, maze 33%, pattern 31%, spatial 25%.

Limits: fixed visual grammar, shared renderer for the exact-reconstruction check, no model scores here.
