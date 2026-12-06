# Architecture

```
seed ─► generators/warehouse.py ─► image + question + reference answer + counterfactual pair
                                         │
                      scripts/factory.py: dedupe by pixel hash, decode every task, write manifest
                                         │
 validation/warehouse.py (pixels + question only) ─► independent answer + exact re-render check
                                         │
 app/reliability.py Runner ─► model adapter (guarded) ─► answer_matches ─► CSV rows
                                         │
 evaluation/report.py ─► accuracy by family/level/variant, paired accuracy, baselines, error accounting
```
* Independence: the verifier never sees metadata or the expected answer; the maze answer is recomputed with a
  different algorithm; tampering is caught by pixel-exact reconstruction.
* Reliability: pause/resume with one settled row per plan slot; `complete_with_errors` runs resume by retrying only
  unsettled rows; 429/quota and guard errors pause; one retry for transient 5xx/timeouts.
* Billing safeguards: Gemini needs explicit user confirmation, per-run call cap, persisted daily budget.
* Security: local-only dashboard (binds 127.0.0.1, exposes answers, no authentication; do not deploy publicly).
