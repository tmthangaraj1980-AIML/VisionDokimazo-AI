# Three-minute live demo (record it once; run the benchmark BEFORE the demo and keep the saved results)

0:00 Problem and impact: miscounted packages, misread stock charts, wrong rack positions and bad robot routes cost money in warehouses (25 s).
0:25 Puzzle Factory: Chart / Hard / a fresh seed, Generate puzzle. Show the original, the twin, the verified answers and the PASS badges (35 s).
1:00 Independent validation: open "Independent validation details". Wrong answer, wrong question and blank picture are rejected.
     Say it in two steps: the answer is recomputed from the pixels first; the re-render is a separate integrity check; the maze uses a different algorithm than the generator.
1:30 Test one puzzle: pick the model, Test Current Puzzle. Point at "Sends only: image + question", the SHA-256 match and the Original vs Twin table; download the CSV/JSON (40 s).
2:10 Dataset Explorer: 192 originals + 192 twins, filters, Previous/Next, the 384/384 evidence table (20 s).
2:30 AI Benchmark Laboratory: show the SAVED history (Complete / Partial / Historical), per-family accuracy and twin pairs. Do not press Start in the demo (20 s).
2:50 Honest limits: fixed visual grammar, a renderer shared by generator and checker, small live samples, in-sample majority baseline, difficulty not calibrated, no photometric robustness.
Backup if the network fails: show the saved CSV files in results/live and `python -m scripts.verify_dataset`.
