import csv,json,collections,hashlib,tarfile
from pathlib import Path
r=list(csv.DictReader(open('attempts.csv')))
expected={('Qwen','screen'):540,('Qwen','files'):120,('LFM','screen'):162,('Qwen','holdout'):882,('Qwen','thinking'):18}
assert collections.Counter((x['model'],x['phase']) for x in r)==expected
for group in expected:
 v=[x for x in r if (x['model'],x['phase'])==group]
 assert set(collections.Counter((x['arm'],x['id']) for x in v).values())==({1} if group[1]=='holdout' else {3})
hold={x['id']:x for x in r if x['phase']=='holdout'}
assert len(hold)==882 and len(set(hold)|{x['id'] for x in r if x['phase']=='screen'})==900
t=[x for x in r if x['phase']=='thinking']
ids=set(x['id'] for x in t)
assert len(ids)==6 and ids<=set(hold)
for k in sorted(ids):
 a=[x for x in t if x['id']==k]
 print(k,hold[k]['strict'],hold[k]['mini'],[x['strict'] for x in a], [x['generated'] for x in a])
print('off decoded',sum(int(hold[k]['generated']) for k in ids))
print('holdout cached',sum(int(x['cached']) for x in hold.values()))
q=list(csv.DictReader(open('requests.csv')))
assert len(q)==sum(int(x['requests']) for x in r)
print('requests',len(q))
print('denials',sum(int(x['denials_per_attempt']) for x in q if x['call']=='0'))
for key in expected:
 v=[x for x in r if (x['model'],x['phase'])==key]
 print(key,collections.Counter((x['arm'],x['offered']) for x in v))
for f in ['summary.csv','attempts.csv','memory.json','lookup.csv','checks.txt','requests.csv','comparison.csv','ab-out.tgz']:
 print(hashlib.sha256(Path(f).read_bytes()).hexdigest(),f)
