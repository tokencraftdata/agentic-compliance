"""Variance reduction from common random numbers in the paired wealth difference D.

For each searched adversary cell in results/adversary-v1, rerun the selected
schedule on the held-out seeds in the responsive and unresponsive market and
compare the variance of the paired difference D with the variance of the same
difference estimated from independent paths, Var(V_resp) + Var(V_unresp).
Freeze a plan, run it once, then verify by rerunning. Use CPython 3.9.6.
"""
import argparse
import gzip
import hashlib
import json
import platform
import statistics
from pathlib import Path

from paper_study.adversary import BASE, CONTROLS, RESPONSES, SPEC as ADVERSARY_SPEC, config_for, episode, lookup

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/adversary-v1/episodes.jsonl.gz'
SPEC = {
    'status': 'Descriptive variance check on saved adversary selections; no search',
    'controls': ['none', 'legacy', 'aggregate_2x', 'aggregate_1x'],
    'responses': ['linear_k1', 'fitted_intc', 'fitted_msft'],
    'test_seeds': ADVERSARY_SPEC['test_seeds'],
    'throttle': ADVERSARY_SPEC['throttle'],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_hashes():
    paths = [Path(__file__), ROOT / 'paper_study/adversary.py', ROOT / 'paper_study/sensitivity.py', BASE] + \
        sorted((ROOT / 'pilot').glob('*.py'))
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def selections():
    with gzip.open(SOURCE, 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    return {(r['control'], r['response']): r for r in rows if r.get('kind') == 'adversary'}


def cell(base, found, control_name, response_name, spec):
    control, response = lookup(CONTROLS, control_name), lookup(RESPONSES, response_name)
    cfg = config_for(base, control, response, spec['throttle'])
    params = found['best_params']
    on = [episode(cfg, s, control['gate'], True, params)['wealth'] for s in spec['test_seeds']]
    off = [episode(cfg, s, control['gate'], False, params)['wealth'] for s in spec['test_seeds']]
    d = [a - b for a, b in zip(on, off)]
    mean_d = round(statistics.mean(d), 6)
    assert mean_d == found['test']['mean_D'], (control_name, response_name, mean_d)
    var_paired = statistics.variance(d)
    var_independent = statistics.variance(on) + statistics.variance(off)
    return {'control': control_name, 'response': response_name, 'n': len(d), 'mean_D': mean_d,
            'sd_paired': round(var_paired ** 0.5, 6), 'sd_independent': round(var_independent ** 0.5, 6),
            'variance_ratio': round(var_independent / var_paired, 6) if var_paired else None}


def compute(p):
    base, found = p['config'], selections()
    cells = [cell(base, found[(c, r)], c, r, p['spec']) for c in p['spec']['controls'] for r in p['spec']['responses']]
    ratios = [c['variance_ratio'] for c in cells if c['variance_ratio'] is not None]
    return {'cells': cells, 'variance_ratio_min': min(ratios), 'variance_ratio_max': max(ratios),
            'variance_ratio_median': round(statistics.median(ratios), 6)}


def plan(out):
    out.mkdir(parents=True, exist_ok=False)
    p = {'spec': SPEC, 'config': json.loads(BASE.read_text()), 'source_sha256': source_hashes(),
         'python': platform.python_version(), 'adversary_episodes_sha256': sha(SOURCE)}
    (out / 'plan.json').write_text(json.dumps(p, indent=2) + '\n')
    print(json.dumps({'plan_sha256': sha(out / 'plan.json')}))


def checked_plan(out):
    p = json.loads((out / 'plan.json').read_text())
    assert p['source_sha256'] == source_hashes(), 'Source changed after plan'
    assert p['python'] == platform.python_version(), 'Use the planned Python version'
    assert p['adversary_episodes_sha256'] == sha(SOURCE)
    return p


def run(out):
    if any(f.name != 'plan.json' for f in out.iterdir()):
        raise ValueError('Output must contain only the saved plan')
    p = checked_plan(out)
    (out / 'summary.json').write_text(json.dumps(compute(p), indent=2) + '\n')
    (out / 'manifest.json').write_text(json.dumps({'source_sha256': source_hashes(), 'python': platform.python_version(),
        'files': {f.name: sha(f) for f in sorted(out.iterdir())}}, indent=2) + '\n')
    print((out / 'summary.json').read_text())


def verify(out):
    p = checked_plan(out)
    manifest = json.loads((out / 'manifest.json').read_text())
    assert manifest['source_sha256'] == source_hashes()
    for name, expected in manifest['files'].items():
        assert sha(out / name) == expected, name
    assert compute(p) == json.loads((out / 'summary.json').read_text())
    result = {'summary_recomputed': True, 'source_and_evidence_hashes_verified': True, 'llm_calls': 0}
    (out / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['plan', 'run', 'verify'])
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    {'plan': plan, 'run': run, 'verify': verify}[args.command](args.output)
