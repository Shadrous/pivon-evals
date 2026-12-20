import csv, tarfile, statistics, json, math, collections
from pathlib import Path

archive = tarfile.open('ab-out.tgz')
attempts = list(csv.DictReader(open('attempts.csv')))
def save(name, rows):
    with open(name, 'w') as out:
        writer=csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

requests=[]
lookup=[]
checks=[]
for f in sorted(archive.getnames()):
    if f.endswith('tests.log'):
        checks.extend(line for line in [f]+archive.extractfile(f).read().decode().splitlines() if line==f or line.startswith(('test result:', '    metadata::')))
    if not f.endswith('.jsonl'): continue
    for i,line in enumerate(archive.extractfile(f)):
        if not line.endswith(b'\n'): continue
        x=json.loads(line)
        if 'thin' in x:
            for idx,t in zip(x['ids'],x['times_us']):
                lookup.append(dict(prototype=f.split('.')[0],round=i,experimental=x['thin'],id=idx,us=t))
        if 'metrics' not in x: continue
        for j,m in enumerate(x['metrics']):
            requests.append(dict(model='LFM' if f.startswith('l') else 'Qwen', phase=x['phase'], arm=x['arm'], worker=x['worker'], id=x['id'], call=j,denials_per_attempt=x['denials'],**m))
save('requests.csv',requests)
save('lookup.csv',lookup)
Path('checks.txt').write_text('\n'.join(checks)+'\n')
for mode in ['probe','narrow','corrected','quiet']:
    for fast in [False, True]:
        groups=collections.defaultdict(list)
        for x in lookup:
            if x['prototype']==mode and x['experimental']==fast:groups[x['round']].append(x['us']/1000)
        if groups:
            a=sorted(sum(groups.values(),[]))
            print(mode,fast,len(a),statistics.median(statistics.median(v) for v in groups.values()),a[math.ceil(len(a)*.95)-1])
for phase,model,arm in sorted({(x['phase'],x['model'],x['arm']) for x in attempts}):
    v=[x for x in attempts if (x['phase'],x['model'],x['arm'])==(phase,model,arm)]
    print(phase, model,arm,len(v),*[sum(int(x[k]) for x in v) for k in ['strict','secondary','requests','input','cached','generated','calls']],sum(int(x['calls'])>0 for x in v),sum('read_file' in x['tools'] for x in v))
print(collections.Counter(x['outcome'] for x in requests))
