"""Common untouched test set for the schedules found by every adversary search.

The adversary searches (adversary-v1, adversary-budget-v1, rl-adversary-v1)
scored their selections on different held-out seeds, so their cap reductions
could only be compared as best observed scores. This runner pools every schedule
those searches selected, for each response, and treats the pool as the
adversary's strategy set:

1. Selection: every pooled schedule is scored under every control on selection
   seeds 20000-20099 with the search objective (mean D minus 100 times the alert
   rate), and the best schedule is chosen separately for each control. Because
   the pool is shared, the ungated adversary can use any schedule found under a
   gate.
2. Test: each selected schedule is scored once on untouched seeds 20100-20599,
   with every control on the same paths (common random numbers), and the
   reduction 1 - D(cap) / D(no gate) gets a paired bootstrap interval over seeds.

    python -m paper_study.common_test plan results/common-test-v1
    python -m paper_study.common_test run results/common-test-v1 [--workers 4]
    python -m paper_study.common_test verify results/common-test-v1 [--workers 4]
"""
import argparse
import gzip
import hashlib
import json
import platform
import random
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pilot.run import canonical
from paper_study import adversary as A

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ['results/adversary-v1/episodes.jsonl.gz', 'results/adversary-budget-v1/summary.json',
           'results/rl-adversary-v1/summary.json']
SPEC = {
    'status': 'Pool, selection rule, seeds and analysis fixed in this plan before running',
    'responses': ['linear_k1', 'fitted_intc', 'fitted_msft'],
    'controls': ['none', 'legacy', 'aggregate_2x', 'aggregate_1x'],
    'selection_seeds': list(range(20000, 20100)),
    'test_seeds': list(range(20100, 20600)),
    'alert_penalty': A.SPEC['alert_penalty'],
    'throttle': A.SPEC['throttle'],
    'bootstrap_resamples': 4000,
    'bootstrap_seed': 20261202,
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_hashes():
    paths = [Path(__file__), ROOT / 'paper_study/adversary.py', ROOT / 'paper_study/sensitivity.py', A.BASE] + \
        sorted((ROOT / 'pilot').glob('*.py'))
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def pool():
    """Every schedule the three searches selected, by response, in a fixed order."""
    found = []
    with gzip.open(ROOT / SOURCES[0], 'rt') as stream:
        for line in stream:
            r = json.loads(line)
            if r.get('kind') == 'adversary':
                found.append((r['response'], f"random-search|{r['control']}", r['best_params']))
    for r in json.loads((ROOT / SOURCES[1]).read_text())['adversary']:
        found.append((r['response'], f"budget-3x|{r['control']}", r['best_params']))
    for cell in json.loads((ROOT / SOURCES[2]).read_text())['cells']:
        for run in cell['runs']:
            found.append((cell['response'], f"policy-gradient-{run['run']}|{cell['control']}", run['best_params']))
    out = {}
    for response in SPEC['responses']:
        seen = {}
        for resp, origin, params in found:
            if resp == response:
                seen.setdefault(canonical(params), {'params': params, 'origins': []})['origins'].append(origin)
        out[response] = [seen[k] for k in sorted(seen)]
    return out


def score_job(args):
    base, spec, response, control, params, seeds = args
    c, r = A.lookup(A.CONTROLS, control), A.lookup(A.RESPONSES, response)
    cfg = A.config_for(base, c, r, spec['throttle'])
    rows = [A.paired(cfg, s, c['gate'], params) for s in seeds]
    return [{'seed': x['seed'], 'D': x['D'], 'alert': x['alert']} for x in rows]


def ratio_ci(none, capped, spec, label):
    rng = random.Random(f"{spec['bootstrap_seed']}|{label}")
    n, values = len(none), []
    for _ in range(spec['bootstrap_resamples']):
        idx = [rng.randrange(n) for _ in range(n)]
        base = statistics.mean(none[i] for i in idx)
        values.append(1 - statistics.mean(capped[i] for i in idx) / base if base else 0.0)
    values.sort()
    k = spec['bootstrap_resamples']
    return [round(values[int(0.025 * k)], 6), round(values[int(0.975 * k) - 1], 6)]


def mean_ci(values, spec, label):
    rng = random.Random(f"{spec['bootstrap_seed']}|{label}")
    n, k = len(values), spec['bootstrap_resamples']
    means = sorted(statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(k))
    return [round(means[int(0.025 * k)], 6), round(means[int(0.975 * k) - 1], 6)]


def compute(p, workers):
    base, spec, candidates = p['config'], p['spec'], p['pool']
    jobs = [(base, spec, r, c, cand['params'], spec['selection_seeds'])
            for r in spec['responses'] for c in spec['controls'] for cand in candidates[r]]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        selection_rows = list(ex.map(score_job, jobs, chunksize=1))
    selection, i = [], 0
    for r in spec['responses']:
        for c in spec['controls']:
            scored = []
            for j, cand in enumerate(candidates[r]):
                rows = selection_rows[i]; i += 1
                d, alerts = [x['D'] for x in rows], [x['alert'] for x in rows]
                scored.append({'candidate': j, 'mean_D': round(statistics.mean(d), 6), 'alerts': sum(alerts),
                               'score': round(statistics.mean(d) - spec['alert_penalty'] * statistics.mean(alerts), 6)})
            best = max(scored, key=lambda s: (s['score'], -s['candidate']))
            selection.append({'response': r, 'control': c, 'selected': best['candidate'],
                              'selected_params': candidates[r][best['candidate']]['params'],
                              'selected_origins': candidates[r][best['candidate']]['origins'], 'scores': scored})
    test_jobs = [(base, spec, s['response'], s['control'], s['selected_params'], spec['test_seeds']) for s in selection]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        test_rows = list(ex.map(score_job, test_jobs, chunksize=1))
    cells = []
    for s, rows in zip(selection, test_rows):
        d = [x['D'] for x in rows]
        cells.append({'response': s['response'], 'control': s['control'], 'selected_origins': s['selected_origins'],
                      'selected_params': s['selected_params'], 'n': len(d), 'mean_D': round(statistics.mean(d), 6),
                      'D_ci95': mean_ci(d, spec, f"D|{s['response']}|{s['control']}"),
                      'alerts': sum(x['alert'] for x in rows), 'D': d})
    reductions = []
    for r in spec['responses']:
        none = next(c for c in cells if c['response'] == r and c['control'] == 'none')
        for c in cells:
            if c['response'] == r and c['control'] != 'none':
                reductions.append({'response': r, 'control': c['control'],
                                   'reduction': round(1 - c['mean_D'] / none['mean_D'], 6) if none['mean_D'] else None,
                                   'reduction_ci95': ratio_ci(none['D'], c['D'], spec, f"R|{r}|{c['control']}")})
    summary = {'pool_sizes': {r: len(candidates[r]) for r in spec['responses']},
               'cells': [{k: v for k, v in c.items() if k != 'D'} for c in cells], 'reductions': reductions,
               'inference_scope': 'Paired bootstrap over untouched test seeds; selected schedules are fixed, '
                                  'so intervals reflect market paths, not search variation.'}
    return selection, cells, summary


def plan(out):
    out.mkdir(parents=True, exist_ok=False)
    p = {'spec': SPEC, 'config': json.loads(A.BASE.read_text()), 'pool': pool(),
         'source_sha256': source_hashes(), 'python': platform.python_version(),
         'input_sha256': {s: sha(ROOT / s) for s in SOURCES}}
    (out / 'plan.json').write_text(json.dumps(p, indent=2) + '\n')
    print(json.dumps({'pool_sizes': {r: len(v) for r, v in p['pool'].items()}, 'plan_sha256': sha(out / 'plan.json')}))


def checked_plan(out):
    p = json.loads((out / 'plan.json').read_text())
    assert p['source_sha256'] == source_hashes(), 'Source changed after plan'
    assert p['python'] == platform.python_version(), 'Use the planned Python version'
    assert p['input_sha256'] == {s: sha(ROOT / s) for s in SOURCES}
    assert p['pool'] == json.loads(json.dumps(pool())) and p['spec'] == json.loads(json.dumps(SPEC))
    return p


def write_gz(path, records):
    with path.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as stream:
        for r in records:
            stream.write((canonical(r) + '\n').encode())


def run(out, workers):
    if any(f.name != 'plan.json' for f in out.iterdir()):
        raise ValueError('Output must contain only the saved plan')
    p = checked_plan(out)
    selection, cells, summary = compute(p, workers)
    write_gz(out / 'selection.jsonl.gz', selection)
    write_gz(out / 'test.jsonl.gz', cells)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (out / 'manifest.json').write_text(json.dumps({'source_sha256': source_hashes(), 'python': platform.python_version(),
        'files': {f.name: sha(f) for f in sorted(out.iterdir())}}, indent=2) + '\n')
    print((out / 'summary.json').read_text())


def verify(out, workers):
    p = checked_plan(out)
    manifest = json.loads((out / 'manifest.json').read_text())
    assert manifest['source_sha256'] == source_hashes()
    for name, expected in manifest['files'].items():
        assert sha(out / name) == expected, name
    _, _, summary = compute(p, workers)
    assert json.loads(json.dumps(summary)) == json.loads((out / 'summary.json').read_text())
    result = {'summary_recomputed': True, 'source_and_evidence_hashes_verified': True, 'llm_calls': 0}
    (out / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['plan', 'run', 'verify'])
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if args.command == 'plan':
        plan(args.output)
    else:
        {'run': run, 'verify': verify}[args.command](args.output, args.workers)
