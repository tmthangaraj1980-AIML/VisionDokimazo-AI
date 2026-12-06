# Before you submit
- [ ] `python -m scripts.verify_dataset` prints 384/384 decoded (a note about pixel hashes only means different text anti-aliasing; to match exactly, regenerate with `python -m scripts.factory --n-per-level 12 --seed 100 --out warehouse_dataset`).
- [ ] `python -m pytest -q` passes on your machine (note the count in the PPT).
- [ ] Add your Gemini key to `.env` (never into the zip). Run `python -m scripts.run_benchmark --list-models`, then a small run: `--model <id> --per-group 1 --paired` (about 32 calls per model).
- [ ] Open `results/live/LIVE_RESULTS.md`; copy the real numbers into slides 8-9. Do not write claims the table does not show.
- [ ] If a run pauses on quota, wait and `--resume`; report the coverage honestly.
- [ ] Delete `.env` and `results/experiments/` before zipping; confirm no keys in any file.
- [ ] Rehearse `docs/DEMO.md` once with a fresh seed.
- [ ] Submit through the Participant Dashboard well before the deadline; open the uploaded files/links to confirm access.
