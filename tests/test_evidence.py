from pathlib import Path
from app.evidence import build, doc_path, live_path

BASE = Path(__file__).resolve().parents[1]


def test_build_reads_real_files(tmp_path):
    e = build(BASE, tmp_path)
    assert e['validation']['negative_controls']['total'] == 384
    assert e['manifest']['originals'] == 192
    assert sum(e['levels'].values()) == 192 and e['levels']['maze/expert'] == 12
    assert 'VALIDATION_REPORT.md' in e['docs']


def test_file_whitelist(tmp_path):
    assert doc_path(BASE, '../app/main.py') is None
    assert doc_path(BASE, 'VALIDATION_REPORT.md').is_file()
    assert live_path(BASE, '../../README.md') is None
    assert live_path(BASE, 'x.py') is None


def test_run_csv_summary(tmp_path):
    (tmp_path / ('a' * 32 + '.csv')).write_text('id,status,correct,model\nx,ok,True,m\ny,error,,m\n')
    e = build(BASE, tmp_path)
    assert e['runs'][0]['rows'] == 2 and e['runs'][0]['valid'] == 1 and e['runs'][0]['correct'] == 1


def test_evidence_runs_have_categories_pairs_and_dedupe(tmp_path):
    rid = 'c' * 32
    head = 'id,category,status,correct,model\n'
    body = 'a,chart,ok,True,m\na-counterfactual,chart,ok,True,m\nb,maze,ok,False,m\nb-counterfactual,maze,error,,m\n'
    (tmp_path / (rid + '.csv')).write_text(head + body)
    e = build(BASE, tmp_path)
    r = [x for x in e['evidence_runs'] if x['run_id'] == rid][0]
    assert r['by_cat']['chart'] == dict(asked=2, valid=2, correct=2)
    assert r['by_cat']['maze'] == dict(asked=2, valid=1, correct=0)
    assert r['pairs'] == 1 and r['both'] == 1
    assert len([x for x in e['evidence_runs'] if x['run_id'] == rid]) == 1
