import csv,collections,math
rows=list(csv.DictReader(open("attempts.csv")))
held={r['id'] for r in rows if r['phase'].startswith('confirm')}
assert not held.intersection(r['id'] for r in rows if not r['phase'].startswith('confirm'))
for phase in ['confirmQ','confirmL']:
 v=[x for x in rows if x['phase']==phase]
 assert len(v)==360 and len(set(x['id'] for x in v))==180
 assert all(x['mode']=='off' for x in v)
 for a in sorted(set(x['arm'] for x in v)):
  g=[x for x in v if x['arm']==a]
  assert collections.Counter(x['suite'] for x in g)=={'gsm8k':60,'mmlu':60,'files':60}
  assert len(set(x['id'] for x in g))==180
  print(phase,a,'status',collections.Counter(x['status'] for x in g),'files read on correct files',sum(int(x['read']) for x in g if x['strict']=='1' and x['suite']=='files'))
  print('file groups',sorted(collections.Counter(x['id'].split('-')[0] for x in g if x['strict']=='1' and x['suite']=='files').items()))
for r in csv.DictReader(open('paired.csv')):
 if not r['phase'].startswith('confirm'):continue
 w,l=int(r['wins']),int(r['losses'])
 p=min(1,2*sum(math.comb(w+l,k) for k in range(min(w,l)+1))/2**(w+l))
 print(r['phase'],r['suite'],w,l,'exact paired two-sided p',format(p,".6g"))
assert len(rows)==2137
for name,arms in [('devLastQ','EKOPR'),('devLastL','JKOPR'),('devSpeedQ','EKOP'),('devSpeedL','JKOP')]:
 v=[r for r in rows if r['phase']==name]
 assert sorted(set(r['arm'] for r in v))==list(arms)
 assert len(v)==36*len(arms)
 assert len(set(r['id'] for r in v))==36
 assert not set(r['id'] for r in v).intersection(r['id'] for r in rows if r['phase'][:-1]!=name[:-1])
 assert all(r['mode']=='off' for r in v)
print('All held-out and follow-up checks passed')
assert len(held)==180
assert all(x['worker']==y['worker'] for phase in ('confirmL','confirmQ') for x,y in [sorted([r for r in rows if r['phase']==phase and r['id']==k],key=lambda r:r['arm']) for k in held])
print('Same 180 held-out IDs on both models with matched workers')
