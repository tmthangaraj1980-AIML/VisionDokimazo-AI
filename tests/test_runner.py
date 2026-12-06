import io, json
from pathlib import Path
from urllib.error import HTTPError, URLError
import pytest
import app.reliability as mod
from app.reliability import Runner
from models.providers import GuardError


def task(i):
    return dict(id=f't{i}', category='chart', difficulty='easy', answer='E', image='x.png', question='q', variant='original')


class Ok:
    finish_reason = 'STOP'

    def __init__(self, text='E'):
        self.text = text

    def predict(self, *a):
        return self.text


def mk(tmp_path, n=3, models=('gemini:a',)):
    r = Runner(tmp_path, tmp_path / 'runs')
    r.RETRY_WAIT = 0
    r.plan = [(m, task(i)) for i in range(n) for m in models]
    r.config = {'tokens': 2048, 'delay': 0}
    r.job = dict(state='running', done=0, total=len(r.plan), run_id='r' * 32, models=list(models), error='')
    return r


def http(code, body=b'{}', headers=None):
    return HTTPError('https://x.invalid', code, 'x', headers or {}, io.BytesIO(body))


def test_all_server_errors_end_as_complete_with_errors_and_resume_retries_only_failures(monkeypatch, tmp_path):
    r = mk(tmp_path, 3)
    calls = []

    def flaky(mid, tok):
        class A:
            finish_reason = 'STOP'

            def predict(s, image, q):
                calls.append(1)
                if len(calls) <= 2:  # slot 0: attempt + retry both fail
                    raise http(500)
                return 'E'
        return A()
    monkeypatch.setattr(mod, 'adapter', flaky)
    r.work()
    assert r.job['state'] == 'complete_with_errors'
    assert [x['status'] for x in r.rows] == ['error', 'ok', 'ok']
    before = len(calls)
    monkeypatch.setenv('MAX_DAILY_CALLS', '50')
    monkeypatch.setattr(mod, 'adapter', lambda *a: Ok())
    r.resume()
    r.thread_join = None
    import time
    for _ in range(100):
        if r.job['state'] != 'running':
            break
        time.sleep(.05)
    assert r.job['state'] == 'complete'
    assert all(x['status'] == 'ok' for x in r.rows)
    assert len(calls) == before  # settled ok rows were not called again


def test_transient_5xx_and_timeout_get_one_retry(monkeypatch, tmp_path):
    for exc in (http(503), URLError('timeout')):
        r = mk(tmp_path / str(type(exc).__name__), 1)
        n = [0]

        def adapter(mid, tok, exc=exc, n=n):
            class A:
                finish_reason = 'STOP'

                def predict(s, *a):
                    n[0] += 1
                    if n[0] == 1:
                        raise exc
                    return 'E'
            return A()
        monkeypatch.setattr(mod, 'adapter', adapter)
        r.work()
        assert r.rows[0]['status'] == 'ok' and r.rows[0]['attempts'] == 2 and r.job['state'] == 'complete'


def test_guard_error_pauses_instead_of_recording_errors(monkeypatch, tmp_path):
    r = mk(tmp_path, 3)

    def blocked(*a):
        raise GuardError('Gemini free-tier confirmation required')
    monkeypatch.setattr(mod, 'adapter', blocked)
    r.work()
    assert r.job['state'] == 'paused' and r.rows == [] and 'Guard' in r.job['error']


def test_quota_429_pauses_and_resume_accumulates_attempts(monkeypatch, tmp_path):
    r = mk(tmp_path, 1)
    monkeypatch.setattr(mod, 'adapter', lambda *a: (_ for _ in ()).throw(http(429)))
    r.work()
    assert r.job['state'] == 'paused' and len(r.rows) == 1
    monkeypatch.setattr(mod, 'adapter', lambda *a: Ok())
    r.job['state'] = 'running'
    r.work()
    assert r.job['done'] == 1 and len(r.rows) == 1 and r.rows[0]['attempts'] == 2 and r.rows[0]['correct'] is True


def test_truncated_and_invalid_are_not_counted_correct(monkeypatch, tmp_path):
    class T(Ok):
        finish_reason = 'length'
    r = mk(tmp_path, 2)
    monkeypatch.setattr(mod, 'adapter', lambda *a: T('E'))
    r.work()
    assert [x['status'] for x in r.rows] == ['truncated', 'truncated'] and r.job['state'] == 'complete_with_errors'
    assert all(x['correct'] == '' for x in r.rows)


def test_daily_budget_is_persistent_and_enforced(monkeypatch, tmp_path):
    monkeypatch.setenv('MAX_DAILY_CALLS', '5')
    r = Runner(tmp_path, tmp_path / 'runs')
    monkeypatch.setattr(Runner, 'work', lambda self: None)
    r.start([('gemini:a', task(i)) for i in range(4)], {'tokens': 1, 'delay': 0})
    r.job['state'] = 'complete'
    r2 = Runner(tmp_path, tmp_path / 'runs')  # a restarted server must still see the budget
    with pytest.raises(ValueError, match='budget'):
        r2.start([('gemini:a', task(i)) for i in range(2)], {'tokens': 1, 'delay': 0})


def test_corrupt_history_ignored(tmp_path):
    (tmp_path / 'bad.json').write_text('{')
    assert Runner(tmp_path, tmp_path).job['state'] == 'idle'
