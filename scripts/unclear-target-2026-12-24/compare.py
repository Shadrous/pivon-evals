# compare.py <folder with before-*.json and after-*.json>: pass counts per suite and changed cases.
import json,sys,collections
from pathlib import Path
root=Path(sys.argv[1])
for after in sorted(root.glob('after-*.json')):
    suite=after.stem[6:]; arms={}
    for arm in ('before','after'):
        path=root/f'{arm}-{suite}.json'
        if not path.exists() or not path.stat().st_size: break
        report=json.loads(path.read_text()); rows=collections.defaultdict(list)
        for row in report['cases']: rows[row['id']].append(row)
        arms[arm]=(report,rows)
    if len(arms)<2: continue
    print(f"\n## {suite} · {arms['after'][0]['model']}")
    for arm,(report,rows) in arms.items():
        runs=[r['passed'] for rs in rows.values() for r in rs]
        errors=sum(bool(r['error'] or r['harness_error']) for rs in rows.values() for r in rs)
        asked=collections.Counter(i for i,rs in rows.items() for r in rs if 'asked_which_target' in r['decisions'])
        print(f"{arm:6} {sum(runs)}/{len(runs)} runs, {sum(all(r['passed'] for r in rs) for rs in rows.values())}/{len(rows)} cases on every repeat, {report['wall_time_s']:.1f} s, {errors} errors, asked: {dict(asked)}")
    for case in arms['after'][1]:
        b,a=(sum(r['passed'] for r in arms[arm][1][case]) for arm in ('before','after'))
        if a!=b: print(f'  {case}: {b} -> {a}')
