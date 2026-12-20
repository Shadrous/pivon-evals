import json,tarfile,csv,statistics
from collections import defaultdict
groups=defaultdict(dict)
for name in ['first','second','third','fourth']:
 with tarfile.open(name+'.tgz') as t:
  for m in t:
   if not m.name.endswith('.jsonl'):continue
   for l in t.extractfile(m):
    if not l.endswith(b'\n'):continue
    d=json.loads(l)
    if d['phase']!='confirmL':continue
    assert d['arm'] not in groups[d['id']]
    groups[d['id']][d['arm']]=(name,d)
assert len(groups)==180
v=defaultdict(list)
for k,g in groups.items():
 (n,a),(m,b)=g['K'],g['J']
 assert a['worker']==b['worker'] and a['sha']==b['sha'] and a['memo']==b['memo']
 v[n if n==m else 'split'].append((a,b))
 if n==m:v['same_runtime'].append((a,b))
for n,g in v.items():
 def m(i):return [sum(r[i]['strict'] for r in g),statistics.median(r[i]['ms'] for r in g),sum(u['completion_tokens'] for r in g for u in r[i]['usage'])]
 print('LFM',n,len(g),'correct ms decoded',m(0),m(1))
