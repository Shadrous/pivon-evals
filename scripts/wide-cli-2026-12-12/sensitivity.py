import json,tarfile,glob,collections,statistics,csv
data=collections.defaultdict(dict)
for file in sorted(glob.glob('records*.tgz')):
 t=tarfile.open(file)
 for m in t:
  if not m.name.endswith('.jsonl'):continue
  for line in t.extractfile(m):
   if line.endswith(b'\n'):
    r=json.loads(line)
    data[r['model'],r['suite'],r['id']][r['arm']]=(file,r)
assert all(set(v)==set('BPM') for v in data.values())
for model in ('LFM','Qwen'):
 print(model)
 for name,cond in [('same VM',lambda k,v:len({f for f,d in v.values()})==1),('public only',lambda k,v:k[1]!='files'),('all',lambda k,v:True)]:
  v=[d for k,d in data.items() if k[0]==model and cond(k,d)]
  print(name,len(v))
  for arm in 'BPM':
   g=[d[arm][1] for d in v]
   print(arm,sum(r['strict'] for r in g),'median ms',statistics.median(r['ms'] for r in g),'mean ms',round(statistics.mean(r['ms'] for r in g)),'p95 ms',sorted(r['ms'] for r in g)[(95*len(g)-1)//100])
 for arm in 'BP':
  ops=collections.Counter(t for k,d in data.items() if k[0]==model and k[1]!='files' for t in d[arm][1]['tools'])
  print(arm,'public operations',ops)
