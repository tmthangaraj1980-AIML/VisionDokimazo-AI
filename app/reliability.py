"""Benchmark runner: pausable, resumable, one settled row per plan slot.

States: idle, running, paused, complete (every row ok), complete_with_errors
(finished, but some rows are error/invalid/truncated; resume() retries only those).
"""
import json, time, re, uuid, os, hashlib
from pathlib import Path
from threading import Lock, Thread, Event
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from models.providers import adapter, GuardError
from evaluation.evaluator import answer_matches, save

RETRYABLE_NETWORK = (URLError, TimeoutError, ConnectionError)


class Runner:
    RETRY_WAIT = 2  # seconds before the single retry of a transient failure

    def __init__(self, root, folder):
        self.root = Path(root)
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()
        self.stop = Event()
        self.job = {'state': 'idle', 'done': 0, 'total': 0}
        self.rows = []
        self.plan = []
        self.config = {}
        files = sorted(self.folder.glob('*.json'), key=lambda p: p.stat().st_mtime)
        for f in reversed(files):
            if f.name == 'budget.json':
                continue
            try:
                d = json.loads(f.read_text())
                job, rows, plan, config = (d[k] for k in ('job', 'rows', 'plan', 'config'))
                if not isinstance(job, dict) or not isinstance(rows, list) or not isinstance(plan, list) or not isinstance(config, dict):
                    continue
                self.job, self.rows, self.plan, self.config = job, rows, plan, config
                self.job['state'] = 'paused' if self.job['state'] == 'running' else self.job['state']
                break
            except (OSError, ValueError, KeyError, TypeError):
                continue

    # ---- billing safeguard: cumulative per-day call budget, survives server restarts ----
    def _reserve(self, calls):
        limit = int(os.getenv('MAX_DAILY_CALLS', '300'))
        path = self.folder / 'budget.json'
        today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        used = 0
        try:
            d = json.loads(path.read_text())
            if d.get('day') == today:
                used = int(d.get('calls', 0))
        except (OSError, ValueError, TypeError):
            pass
        if used + calls > limit:
            raise ValueError(f'Daily call budget {limit} would be exceeded ({used} used, {calls} requested). '
                             'Raise MAX_DAILY_CALLS in .env only if your quota allows it.')
        path.write_text(json.dumps({'day': today, 'calls': used + calls}))

    def _sha(self, t):
        if t.get('image_sha256'):
            return t['image_sha256']
        try:
            return hashlib.sha256((self.root / t['image']).read_bytes()).hexdigest()
        except OSError:
            return ''

    def persist(self):
        p = self.folder / (self.job['run_id'] + '.json')
        tmp = p.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(job=self.job, rows=self.rows, plan=self.plan, config=self.config)))
        tmp.replace(p)
        if self.rows:
            p = p.with_suffix('.csv')
            tmp = p.with_suffix('.csv.tmp')
            save(self.rows, tmp)
            tmp.replace(p)

    def start(self, plan, config):
        with self.lock:
            if self.job['state'] == 'running':
                raise ValueError('Already running')
            self._reserve(len(plan))
            self.plan = plan
            self.config = config
            self.rows = []
            self.job = dict(state='running', done=0, total=len(plan), run_id=uuid.uuid4().hex,
                            models=list(dict.fromkeys(x[0] for x in plan)), error='')
            self.stop.clear()
            self.persist()
            Thread(target=self.work, daemon=True).start()

    def resume(self):
        with self.lock:
            if self.job['state'] not in ('paused', 'complete_with_errors'):
                raise ValueError('Only paused runs or runs with errors can resume')
            # Resume from the first unsettled slot; settled 'ok' rows are skipped, not re-called.
            first = next((i for i, r in enumerate(self.rows) if r.get('status') != 'ok'), len(self.rows))
            pending = sum(1 for r in self.rows[first:] if r.get('status') != 'ok') + max(0, len(self.plan) - len(self.rows))
            self._reserve(pending)
            self.job['done'] = min(self.job['done'], first) if self.job['state'] == 'paused' else first
            self.config.pop('blocked_providers', None)
            self.stop.clear()
            self.job.update(state='running', error='')
            self.persist()
            Thread(target=self.work, daemon=True).start()

    def work(self):
        try:
            while self.job['done'] < len(self.plan):
                if self.stop.is_set():
                    break
                slot = self.job['done']
                if slot < len(self.rows) and self.rows[slot].get('status') == 'ok':
                    with self.lock:
                        self.job['done'] += 1
                    continue
                mid, t = self.plan[slot]
                start = time.monotonic()
                response = ''
                error = ''
                status = 'ok'
                finish = ''
                attempts = 0
                for retry in range(2):
                    attempts += 1
                    try:
                        g = adapter(mid, self.config['tokens'])
                        response = g.predict(self.root / t['image'], t['question'])
                        finish = g.finish_reason
                        error = ''
                        status = 'truncated' if finish == 'length' else ('ok' if response.strip() else 'invalid')
                        break
                    except GuardError as e:
                        # Billing/guard failures must stop the run, never be recorded as model errors.
                        with self.lock:
                            self.job.update(state='paused', error='Guard: ' + str(e)[:200])
                            self.persist()
                        return
                    except HTTPError as e:
                        status = 'error'
                        error = f'HTTP {e.code}'
                        try:
                            raw = json.loads(e.read(8192))
                            msg = str(raw.get('error', {}).get('message', ''))
                            msg = re.sub(r'sk-or-[\w-]+', '[redacted]', msg)
                            msg = re.sub(r'AIza[\w-]+', '[redacted]', msg)
                            error += ' ' + msg[:300]
                        except Exception:
                            pass
                        if e.code == 429:
                            # Do not burn quota on unknown or daily limits. Retry only an explicit short Retry-After.
                            try:
                                wait = float(e.headers.get('Retry-After', ''))
                            except (ValueError, TypeError, AttributeError):
                                wait = 0
                            if retry == 0 and 0 < wait <= 60 and not re.search(r'daily|quota|per day', error, re.I) \
                                    and not self.stop.wait(max(wait, 2)):
                                continue
                        elif e.code >= 500 and retry == 0 and not self.stop.wait(self.RETRY_WAIT):
                            continue  # one short retry for transient server errors
                        break
                    except Exception as e:
                        status = 'error'
                        error = type(e).__name__
                        if isinstance(e, RETRYABLE_NETWORK) and retry == 0 and not self.stop.wait(self.RETRY_WAIT):
                            continue  # one short retry for timeouts / dropped connections
                        break
                row = dict(id=t['id'], category=t['category'], difficulty=t['difficulty'],
                           variant=t.get('variant', 'original'), answer=t['answer'], response=response,
                           status=status, error=error,
                           correct=answer_matches(response, t['answer']) if status == 'ok' else '',
                           latency=round(time.monotonic() - start, 3), model=mid,
                           timestamp=datetime.now(timezone.utc).isoformat(), finish_reason=finish, attempts=attempts,
                           experiment_id=self.job.get('run_id', ''), seed=t.get('seed', ''), question=t.get('question', ''),
                           image_ref=t.get('image_ref', t['image']), image_sha256=self._sha(t),
                           validation_status=t.get('validation_status', ''), mode=t.get('mode', 'batch'))
                with self.lock:
                    # One settled row per plan slot; accumulate attempts across resumes.
                    if len(self.rows) > slot:
                        row['attempts'] += self.rows[slot].get('attempts', 0)
                        self.rows[slot] = row
                    else:
                        self.rows.append(row)
                    if status == 'error' and error.startswith(('HTTP 429', 'HTTP 401', 'HTTP 402', 'HTTP 403')):
                        self.job.update(state='paused', error=error)
                        self.persist()
                        return
                    self.job['done'] += 1
                    self.persist()
                if self.job['done'] < len(self.plan) and self.stop.wait(self.config['delay']):
                    break
            with self.lock:
                if self.job['done'] == len(self.plan):
                    clean = all(r.get('status') == 'ok' for r in self.rows) and len(self.rows) == len(self.plan)
                    self.job['state'] = 'complete' if clean else 'complete_with_errors'
                else:
                    self.job['state'] = 'paused'
                self.persist()
        except Exception as e:
            with self.lock:
                self.job.update(state='paused', error=type(e).__name__)
                self.persist()
