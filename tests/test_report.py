from evaluation.report import summarize, pair_stats, majority_baseline, to_markdown


def row(i, cat, var, status, correct, model='m'):
    return dict(id=i, category=cat, difficulty='easy', variant=var, status=status, correct=correct, model=model)


# Synthetic fixture rows used only to test the arithmetic of the report; not benchmark results.
ROWS = [row('a', 'chart', 'original', 'ok', True), row('a-counterfactual', 'chart', 'counterfactual', 'ok', False),
        row('b', 'grid', 'original', 'ok', True), row('b-counterfactual', 'grid', 'counterfactual', 'ok', True),
        row('c', 'grid', 'original', 'error', ''), row('c-counterfactual', 'grid', 'counterfactual', 'ok', True)]


def test_pairs_exclude_invalid_rows():
    p = pair_stats(ROWS)
    assert p == {'valid_pairs': 2, 'both_correct': 1, 'original_right_counterfactual_wrong': 1,
                 'original_wrong_counterfactual_right': 0, 'paired_accuracy': 0.5}


def test_summary_excludes_errors_from_accuracy():
    s = summarize(ROWS)['m']
    assert s['overall']['valid'] == 5 and s['overall']['correct'] == 4
    assert s['status_counts']['error'] == 1


def test_baseline_and_markdown():
    b = majority_baseline([dict(category='x', answer='1'), dict(category='x', answer='1'), dict(category='x', answer='2')])
    assert abs(b['x'] - 2 / 3) < 1e-9
    assert 'paired accuracy 50%' in to_markdown(summarize(ROWS), b)
