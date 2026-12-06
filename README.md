# VisionDokimazo AI — Warehouse Visual Task Factory
*Test everything. Retain the truth.*  Innodata Hack2Skill · Challenge 02: Visual Task Factory

A repeatable factory that **generates** warehouse images with questions, **independently verifies** every
reference answer from the pixels, adds an **answer-changing counterfactual** for every task, and
**evaluates** multimodal models on them with saved, auditable results.

## Quick start (Windows PowerShell; Python 3.12 recommended)
```
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m scripts.verify_dataset          # re-verifies all shipped tasks from pixels
python -m pytest -q                       # full test suite
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010     # dashboard: http://127.0.0.1:8010
```
macOS/Linux: `sh setup.sh` then `sh run_dashboard.sh`. Everything above works offline.

## The factory (repeatable, not hard-coded)
```
python -m scripts.factory --n-per-level 12 --seed 100 --out warehouse_dataset
python -m scripts.validation_report       # negative controls on every task -> results/
```
Any seed and size produces a new dataset (tested up to 25 per level; scene space is large, and the factory
stops with an explicit capacity error rather than silently duplicating). Each run writes
`manifest.json`: generator version, seed, library versions and a pixel hash for every task.
The shipped dataset is 192 originals + 192 counterfactuals (seed 100, 12 per family/level).

| Family | Image | Question example | Difficulty axis |
|---|---|---|---|
| counting | shelf of packages | How many red packages are on the shelves? | 8/12/16 packages, 4/5/6 colours |
| spatial | shelf row | What colour package is 2 position(s) left of the blue package? | 4/5/6 slots, offset 1/2/3 |
| chart | bar chart of stock | most units / A minus B / total of A, B and C | argmax → difference → 3-way sum |
| grid | storage rack | Give the row,column of the red package | 3×3 / 4×4 / 5×5 with 2/4/6 distractors |
| pattern | packaging line | The sequence repeats every 4 positions; which colour is "?" | period 3/4/5, 4/5/6 colours |
| maze | robot route | Minimum moves from robot to destination | 7×7, varying wall density, route ≥ 6 |

Difficulty labels are design labels, not calibrated against model performance.

## Independent validation
`validation/warehouse.py` reads **only the image pixels and the question** (never task metadata or the
expected answer), decodes the scene, computes the answer with its own code (the maze uses a separate
distance relaxation, not the generator's BFS), then requires an **exact pixel match** with a re-rendering of the
decoded scene. Consequences, all tested on every task: wrong answers, mismatched questions, blank images,
a single flipped pixel and a swapped theme pixel are rejected (`results/VALIDATION_REPORT.md`).
Limits: the renderer is shared with the generator, so this is analysis-by-synthesis inside a fixed visual
grammar, not general OCR. Text anti-aliasing differences between Pillow/FreeType builds are tolerated only in a
small halo around text; everything else must match exactly. If your machine renders text very differently, run
`python -m scripts.factory --n-per-level 12 --seed 100 --out warehouse_dataset` to regenerate locally.

## Meaningful variation
See `docs/VARIATION.md`. Axes: scene size and layout per level, distractors, palette size, chart reasoning
operation, four background themes, and a **counterfactual for every task** (one controlled edit that changes
the correct answer). Reported metric: paired accuracy and "right on original, wrong on counterfactual".
Not included: blur/noise/brightness perturbations (the exact validator rejects arbitrary pixel changes).

## Live model evaluation (needs your own key; makes real API calls)
```
copy .env.example .env      # add GEMINI_API_KEY; set GEMINI_FREE_TIER_CONFIRMED=1 only if YOU confirmed the project is unbilled
python -m scripts.run_benchmark --list-models
python -m scripts.run_benchmark --model gemini:<model-from-list> --per-group 1 --paired
python -m scripts.run_benchmark --resume      # retries only unsettled rows after quota errors
```
Output: `results/live/LIVE_RESULTS.md` (accuracy by family/level/variant, paired behaviour, error accounting,
majority-answer baselines) plus the raw CSV. Guards: per-run `--max-calls`, a persisted daily budget
(`MAX_DAILY_CALLS`, default 300), 429/quota pauses the run, guard failures pause rather than log as model errors.
The same run can be started from the dashboard. Real results from earlier live runs are saved in `results/live/` (see `results/live/README.md` for what each file is); none are simulated. Re-run the command above to reproduce them with your own key.

## Practical impact (illustrative proxies, not deployed systems)
Miscounted packages cause stock discrepancies; misread inventory charts affect purchasing; wrong rack or
route answers misdirect workers or robots. The same factory pattern applies to other briefing examples
(assistive scene description, blueprints/schematics) by adding a family with its own decoder.

## Layout
`generators/warehouse.py` factory · `validation/warehouse.py` independent decoder · `app/` FastAPI dashboard and runner ·
`evaluation/` matching + reports · `scripts/` factory, verify, validation report, benchmark · `tests/` ·
`docs/` architecture, variation, demo, slide outline, checklist · `generators/*.py` (other files), `validation/validator.py`,
`robustness/` are the earlier V7 grammar, kept only as regression tests · `results/historical_v63/` earlier experiments, **not** current evidence.

## Transparency
No output was edited by hand. All images, questions and answers are generated and decoded by code; seeds and
versions are in the manifest. Never commit `.env` or share keys.

## Run with Docker (same result, no Python setup)
```
docker build -t visiondokimazo .
docker run --rm -p 8010:8010 visiondokimazo                      # dashboard at http://localhost:8010
docker run --rm visiondokimazo python -m pytest -q               # test suite
docker run --rm visiondokimazo python -m scripts.verify_dataset  # re-verify all 384 tasks from pixels
```
Live model calls need a key at run time (never baked into the image):
`docker run --rm -e GEMINI_API_KEY=... -e GEMINI_FREE_TIER_CONFIRMED=1 visiondokimazo python scripts/run_benchmark.py --list-models`
(The Dockerfile was written for the judges' Docker environment; the author ran and tested the project with Python on Windows.)

## Tools and models declared
- AI coding assistance: Claude (Anthropic) helped write and review the code, tests and docs (see disclosure below).
- Models evaluated by the benchmark: Google Gemini `gemini-3.5-flash-lite` (full run) and `gemini-3.8-flash` (partial, quota-limited). Results and raw CSVs: `results/live/`.
- No model is used to create or validate answers: generation and validation are deterministic code.

## The three-module dashboard

Open http://127.0.0.1:8010 . Three tabs: **Puzzle Factory** (create, validate, test one puzzle, download CSV/JSON), **Dataset Explorer** (browse the 384 shipped puzzles and the validation evidence) and **AI Benchmark Laboratory** (batch tests with Pause/Resume, live progress, saved history). Technical files are in the collapsible Advanced Evidence section of the Dataset Explorer.

## Test a puzzle you created (single puzzle test)

1. Step 1: create a puzzle (for example chart / hard / seed 142). Steps 2 and 3 show the original, the twin and the independent proof.
2. In Puzzle Factory: choose a model and press "Test current puzzle". The server rebuilds the puzzle, checks that its pictures match the pictures on screen (SHA-256), re-runs the independent validation and only then sends the picture and the question (never the answer) to the model. If validation fails, nothing is sent.
3. The table compares the verified answer and the model reply for the original and the twin. CSV and JSON of that one experiment can be downloaded. The exact pictures and the task record are saved in `results/single/<name>/`.
4. The AI Benchmark Laboratory tab is the separate batch benchmark on the shipped dataset (Pause and Resume work as before). Single-puzzle results and batch results are kept apart.

The dashboard runs on port 8010 everywhere (run_dashboard.bat, run_dashboard.sh, Docker). If 8010 is busy, pass another port to uvicorn.

### Known limitations (stated openly)
- Single-puzzle tests and batch benchmarks share one runner. Do not run a single-puzzle test while a batch benchmark is paused and you still want to resume it; finish or resume the batch first.
- The daily call budget counts planned calls; a transient failure can use one extra retry call for a slot.
- Majority-answer baselines are computed on the same shipped tasks (in-sample).
- The checker re-renders with the generator's renderer: the answer is recomputed from pixels first, the re-render is a separate integrity check. Fixed visual grammar, not general OCR; blur, noise and lighting robustness are not measured.
