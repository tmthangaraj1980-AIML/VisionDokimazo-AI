# results/live - what is here

Real calls to real Gemini models, made by the author with their own free-tier key. Nothing simulated.

| File | What it is |
|---|---|
| RESULTS_gemini-3.5-flash-lite.md | Full run: 32 planned calls, 32 valid. Raw per-row CSV: the file starting with e29d9abb. |
| RESULTS_gemini-3.8-flash_partial.md | Partial run: 14 attempted, 11 valid, then HTTP 429 quota stopped it. No counterfactual pairs. Not a full score. |
| *.csv | Raw per-row responses and scoring for each run. Failed or paused runs (for example gemini-2.5-flash-lite returned HTTP 404 because Google retired that model for new users, and a later gemini-3.8-flash attempt paused on HTTP 429 at once) are kept as honest evidence of provider errors and are excluded from accuracy. |

All reports exclude provider errors from accuracy and count them separately. Samples are small (2 to 6 tasks per family): read results as preliminary.

Baselines: the majority-answer baseline printed next to each family is computed on the same shipped tasks (in-sample). It is a floor to beat, not a held-out chance level.
