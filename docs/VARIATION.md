# Variation strategy (how tasks differ meaningfully, not trivially)

1. **Structure by difficulty**: more objects and colours (counting), more slots and a longer offset (spatial),
   a larger rack with more distractor packages (grid), longer periods and palettes (pattern), different wall
   density with route length ≥ 6 (maze).
2. **Reasoning operation (chart)**: easy = argmax, medium = difference of two bars, hard = sum of three bars.
3. **Visual theme**: four background themes, read back from a pixel by the validator.
4. **Answer-changing counterfactuals (every task)**: one controlled edit that changes the correct answer:
   recolour one package (counting), swap two packages (spatial), change one bar (chart), move the red package (grid),
   recolour the missing periodic class (pattern), toggle one aisle cell (maze). A model that ignores the image
   and repeats an answer is caught by paired accuracy.
5. **Uniqueness**: originals are unique by pixel hash; the factory fails loudly if a family cannot supply enough
   unique scenes.

Honest limits: layout, fonts and palette are fixed; there is no blur/noise/lighting perturbation because the
exact-reconstruction validator deliberately rejects arbitrary pixel changes. Difficulty is by design, not calibrated.
Pattern and spatial counterfactuals can change more than one region of the image.
