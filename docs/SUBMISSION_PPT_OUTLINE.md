# Slide outline mapped to the rubric (paste into the official PPT template)

1. Title + one-line value: "Test everything. Retain the truth."
2. Problem and why errors matter (Practical Impact 15%): warehouse counting, stock charts, rack/route location.
3. Pipeline diagram (Working Implementation 25%): seed → generate → decode → counterfactual → evaluate.
4. Repeatability proof: `python -m scripts.factory --n-per-level N --seed S`; manifest; verify command output.
5. Independent validation (Accuracy 25%): pixels+question only; exact reconstruction; negative-control table
   (copy from `results/VALIDATION_REPORT.md`).
6. Variation strategy (Variation 20%): structure, reasoning operation, themes, counterfactual for every task.
7. Dataset snapshot: families × levels, example image + its counterfactual.
8. Live model results [FILL FROM results/live/LIVE_RESULTS.md]: accuracy by family, paired accuracy, errors/coverage.
9. Where models succeed or struggle [WRITE ONLY WHAT YOUR RESULTS SHOW].
10. Engineering and originality (15%): answer-changing pairs, analysis-by-synthesis validator, guarded runner.
11. Limitations and next steps: fixed grammar, no photometric robustness, difficulty uncalibrated; add schematics.
12. How to run + repository/zip link.
