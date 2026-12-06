"""Single-puzzle testing: hash consistency, validation gate, answer-leakage, budget/API errors, CSV/JSON, Step 5 data."""
import csv, json, time
from urllib.error import HTTPError
import pytest
from app.single import prepare, SingleError, sha256_bytes
from app.factory import generate_proof
from app.reliability import Runner
from evaluation.evaluator import save


class Fake:
    finish_reason = 'STOP'
    def __init__(self, replies): self.replies = list(replies); self.calls = []
    def predict(self, image, question):
        self.calls.append((str(image), question)); return self.replies.pop(0)


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    pytest.importorskip('fastapi')
    import app.main as m, app.reliability as rel
    monkeypatch.setattr(m, 'BASE', tmp_path)
    r = Runner(m.ROOT, tmp_path / 'results' / 'experiments')
    r.stop.wait = lambda t=None: False  # no sleeping between calls in tests
    monkeypatch.setattr(m, 'runner', r)
    monkeypatch.setattr(m, 'gateway_models', lambda: {'models': [{'id': 'gemini:test-model', 'conditional_free': True}], 'warnings': []})
    return m, r, rel


def screen(category='chart', difficulty='hard', seed=142):
    p = generate_proof(category, difficulty, seed)
    return p, dict(category=category, difficulty=difficulty, seed=seed, original_sha256=p['image_sha256'], counterfactual_sha256=p['counterfactual']['image_sha256'])


def wait(r):
    for _ in range(300):
        if r.job['state'] != 'running': return
        time.sleep(0.05)
    raise AssertionError('run did not finish')


def test_prepare_saves_exact_screen_bytes(tmp_path):
    p, kw = screen()
    tasks, rec = prepare(tmp_path, kw['category'], kw['difficulty'], kw['seed'], kw['original_sha256'], kw['counterfactual_sha256'])
    assert [t['variant'] for t in tasks] == ['original', 'counterfactual'] and tasks[0]['question'] == tasks[1]['question']
    for t, sha in zip(tasks, (kw['original_sha256'], kw['counterfactual_sha256'])):
        f = tmp_path / t['image_ref']
        assert f.is_file() and sha256_bytes(f.read_bytes()) == sha == t['image_sha256']
    saved = json.loads((tmp_path / 'results' / 'single' / rec['key'] / 'task.json').read_text())
    assert saved['validation'] == {'original': 'PASS', 'twin': 'PASS'} and saved['tasks'][0]['answer'] == p['answer']


@pytest.mark.parametrize('cat,lvl', [('counting', 'easy'), ('spatial', 'medium'), ('grid', 'hard'), ('pattern', 'easy'), ('maze', 'expert')])
def test_hash_matches_for_families(tmp_path, cat, lvl):
    p, kw = screen(cat, lvl, 7)
    tasks, _ = prepare(tmp_path, cat, lvl, 7, kw['original_sha256'], kw['counterfactual_sha256'])
    assert tasks[0]['image_sha256'] == p['image_sha256'] and tasks[1]['image_sha256'] == p['counterfactual']['image_sha256']


def test_hash_mismatch_is_refused(tmp_path):
    _, kw = screen()
    kw['original_sha256'] = '0' * 64
    with pytest.raises(SingleError) as e: prepare(tmp_path, kw['category'], kw['difficulty'], kw['seed'], kw['original_sha256'], kw['counterfactual_sha256'])
    assert e.value.status == 409
    # same seed but different picture on screen (another family) must also be refused
    _, other = screen('counting', 'easy', 142)
    kw2 = dict(category='chart', difficulty='hard', seed=142, original_sha256=other['original_sha256'], counterfactual_sha256=other['counterfactual_sha256'])
    with pytest.raises(SingleError): prepare(tmp_path, kw2['category'], kw2['difficulty'], kw2['seed'], kw2['original_sha256'], kw2['counterfactual_sha256'])
    assert not (tmp_path / 'results' / 'single').exists() or not any((tmp_path / 'results' / 'single').iterdir())


def test_validation_failure_blocks_ai_test(app_env, monkeypatch):
    m, r, rel = app_env
    calls = []
    monkeypatch.setattr(rel, 'adapter', lambda *a: calls.append(a) or Fake(['x']))
    import app.single as single
    monkeypatch.setattr(single, 'verify', lambda *a, **k: False)
    _, kw = screen()
    with pytest.raises(Exception) as e: m.single_test(m.SingleRequest(model='gemini:test-model', **kw))
    assert getattr(e.value, 'status_code', None) == 422 and not calls and r.job['state'] == 'idle'


def test_unknown_model_refused(app_env):
    m, r, rel = app_env
    _, kw = screen()
    with pytest.raises(Exception) as e: m.single_test(m.SingleRequest(model='gemini:not-listed', **kw))
    assert e.value.status_code == 400 and r.job['state'] == 'idle'


def test_full_run_csv_json_consistency_and_columns(app_env, monkeypatch):
    m, r, rel = app_env
    p, kw = screen()
    fake = Fake([p['answer'], p['answer']])  # right for the original, wrong for the twin (answers differ)
    monkeypatch.setattr(rel, 'adapter', lambda *a: fake)
    job = m.single_test(m.SingleRequest(model='gemini:test-model', **kw))
    wait(r)
    assert r.job['state'] == 'complete' and job['run_id'] == r.job['run_id']
    rid = r.job['run_id']
    rows = list(csv.DictReader(open(r.folder / (rid + '.csv'), encoding='utf-8')))
    assert len(rows) == 2 and {x['experiment_id'] for x in rows} == {rid} and all(x['mode'] == 'single' for x in rows)
    need = ['id', 'category', 'difficulty', 'variant', 'answer', 'response', 'status', 'error', 'correct', 'latency', 'model', 'timestamp', 'attempts',
            'experiment_id', 'seed', 'question', 'image_ref', 'image_sha256', 'validation_status']
    assert all(c in rows[0] for c in need)
    assert [x['correct'] for x in rows] == ['True', 'False'] and rows[0]['validation_status'] == 'PASS'
    assert rows[0]['seed'] == '142' and rows[0]['question'] == p['question']
    assert rows[0]['image_sha256'] == p['image_sha256'] and rows[1]['image_sha256'] == p['counterfactual']['image_sha256']
    assert (m.BASE / rows[0]['image_ref']).is_file()
    body = json.loads(m.history_json(rid).body)
    assert body['experiment_id'] == rid and [x['response'] for x in body['rows']] == [x['response'] for x in rows]
    assert [x['image_sha256'] for x in body['rows']] == [x['image_sha256'] for x in rows]


def test_model_receives_only_image_and_question(app_env, monkeypatch):
    m, r, rel = app_env
    p, kw = screen()
    fake = Fake(['a', 'b'])
    monkeypatch.setattr(rel, 'adapter', lambda *a: fake)
    m.single_test(m.SingleRequest(model='gemini:test-model', **kw)); wait(r)
    assert len(fake.calls) == 2
    for (img, q), expected in zip(fake.calls, (p['answer'], p['counterfactual']['answer'])):
        assert q == p['question'] and img.endswith('.png')
        assert expected not in q.split()  # the stored answer is not appended to the question


def test_google_payload_has_no_answer_metadata(tmp_path, monkeypatch):
    import models.providers as prov, io
    seen = {}
    class R(io.BytesIO):
        def __enter__(s): return s
        def __exit__(s, *a): return False
    def fake_urlopen(req, timeout=0):
        seen['payload'] = req.data.decode(); return R(json.dumps({'candidates': [{'content': {'parts': [{'text': '1'}]}}]}).encode())
    monkeypatch.setenv('GEMINI_FREE_TIER_CONFIRMED', '1'); monkeypatch.setenv('GEMINI_API_KEY', 'test')
    monkeypatch.setattr(prov.urllib.request, 'urlopen', fake_urlopen)
    img = tmp_path / 'x.png'; img.write_bytes(b'png')
    g = prov.GoogleVision('gemini-test', 256); g.predict(img, 'How many boxes?')
    body = json.loads(seen['payload'])
    assert set(body['contents'][0]['parts'][0]) == {'text'} and set(body['contents'][0]['parts'][1]) == {'inline_data'}
    assert 'answer' not in json.dumps(body).lower().replace('reply with only the answer', '')


def test_budget_limit_blocks_single_run(app_env, monkeypatch):
    m, r, rel = app_env
    monkeypatch.setenv('MAX_DAILY_CALLS', '1')
    monkeypatch.setattr(rel, 'adapter', lambda *a: pytest.fail('model must not be called'))
    _, kw = screen()
    with pytest.raises(Exception) as e: m.single_test(m.SingleRequest(model='gemini:test-model', **kw))
    assert e.value.status_code == 409 and 'budget' in str(e.value.detail).lower()


def test_api_error_is_not_a_wrong_answer(app_env, monkeypatch):
    m, r, rel = app_env
    def blocked(*a): raise HTTPError('https://example.invalid', 429, 'limit', {}, None)
    monkeypatch.setattr(rel, 'adapter', blocked)
    _, kw = screen()
    m.single_test(m.SingleRequest(model='gemini:test-model', **kw)); wait(r)
    row = r.rows[0]
    assert row['status'] == 'error' and row['correct'] == '' and 'HTTP 429' in row['error'] and r.job['state'] == 'paused'
    from app.evidence import _csv_summary
    s = _csv_summary(r.folder / (r.job['run_id'] + '.csv'))
    assert s['valid'] == 0 and s['correct'] == 0 and 'API' in s['original']


def test_step5_data_reflects_new_runs_and_statuses(app_env, monkeypatch):
    m, r, rel = app_env
    from app.evidence import build
    before = build(m.BASE, r.folder)['evidence_runs']
    p, kw = screen()
    shared = Fake([p['answer'], p['counterfactual']['answer']])
    monkeypatch.setattr(rel, 'adapter', lambda *a: shared)
    m.single_test(m.SingleRequest(model='gemini:test-model', **kw)); wait(r)
    runs = build(m.BASE, r.folder)['evidence_runs']
    assert len(runs) == len(before) + 1
    x = [q for q in runs if q['run_id'] == r.job['run_id']][0]
    assert x['mode'] == 'single' and x['status'] == 'Complete' and x['historical'] is False
    assert x['original'] == 'Correct' and x['twin'] == 'Correct' and 'chart / hard / seed 142' == x['puzzle']


def test_old_csv_without_new_columns_still_summarised(tmp_path):
    from app.evidence import _csv_summary
    save([dict(id='a', category='maze', difficulty='expert', variant='original', answer='3', response='3', status='ok', error='', correct=True, latency=1, model='gemini:x', timestamp='t', finish_reason='STOP', attempts=1)], tmp_path / 'old.csv')
    s = _csv_summary(tmp_path / 'old.csv')
    assert s['mode'] == 'batch' and s['valid'] == 1 and s['correct'] == 1


def test_save_unions_columns(tmp_path):
    save([dict(a=1, b=2), dict(a=3, b=4, c=5)], tmp_path / 'u.csv')
    rows = list(csv.DictReader(open(tmp_path / 'u.csv')))
    assert rows[0]['c'] == '' and rows[1]['c'] == '5'


def test_pair_stats_do_not_mix_models(tmp_path):
    from app.evidence import _csv_summary
    def row(i, m, ok): return dict(id=i, category='chart', difficulty='hard', variant='x', answer='1', response='1', status='ok', error='', correct=ok, latency=1, model=m, timestamp='t')
    rows = [row('t1', 'A', True), row('t1-counterfactual', 'A', True), row('t1', 'B', True), row('t1-counterfactual', 'B', False)]
    save(rows, tmp_path / 'multi.csv')
    s = _csv_summary(tmp_path / 'multi.csv')
    assert s['pairs'] == 2 and s['both'] == 1
