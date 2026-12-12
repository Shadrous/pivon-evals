import glob,collections,json,tarfile,statistics as st,csv,math
groups=collections.defaultdict(dict)
for path in sorted(glob.glob('records*.tgz')):
 t=tarfile.open(path)
 for name in t.getnames():
  if not name.startswith('wide') or not name.endswith('.jsonl'):continue
  for line in t.extractfile(name):
   if not line.endswith(b'\n'):continue
   d=json.loads(line)
   k=d['model'],d['suite'],d['id']
   assert d['arm'] not in groups[k]
   d['vm']=path
   groups[k][d['arm']]=d
print('rows',sum(map(len,groups.values())),'complete',sum(len(v)==5 for v in groups.values()))
def dump(n,rows):
 with open(n+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def pct(x,p):
 v=sorted(t for t in x if t is not None)
 if v:return round(v[math.ceil(p*len(v))-1] if p!=.5 else st.median(v),1)
def mc(w,l):
 n=w+l
 return round(min(1,2*sum(math.comb(n,i) for i in range(min(w,l)+1))/2**n),6)
scores=[];pairs=[];cross=[]
for k,g in groups.items():
 if len({d['vm'] for d in g.values()})>1:cross.append(k)
print('cross',cross)
for m in ['Qwen','LFM']:
 for s in ['all','public','single_vm','workflows']+sorted(set(k[1] for k in groups)):
  private={'ordinary','override','files'}
  rows=[g for k,g in groups.items() if k[0]==m and len(g)==5 and (s=='all' or s==k[1] or (s=='public' and k[1] not in private) or (s=='workflows' and k[1] in private) or (s=='single_vm' and k not in cross))]
  if not rows:continue
  for a in 'FITMN':
   data=[g[a] for g in rows]
   r=dict(model=m,group=s,arm=a,n=len(data),correct=sum(d['strict'] for d in data),tokens=sum(u['completion_tokens'] for d in data for u in d['usage']),operations=sum(bool(d['tools']) for d in data),evidence=sum(any(t in ('cat memo.txt','cat ./memo.txt') for t in d['tools']) if a in 'MN' else any(t['finished'] in ('read_file','ripgrep_search') and t['success'] for t in d['finished']) for d in data))
   for name,fn in [('wall',lambda d:d['ms']),('start',lambda d:d['usage'][0].get('start_ms')),('first_delta',lambda d:d['usage'][0].get('first_delta_ms')),('cached',lambda d:d['usage'][0].get('cached_tokens')),('prefill',lambda d:d['usage'][0].get('prompt_ms')),('decode',lambda d:sum(u['predicted_ms'] for u in d['usage']) if a in 'FIT' else None)]:
    for p in [.5,.95]:r[name+str(int(100*p))]=pct([fn(d) for d in data],p)
   scores.append(r)
  for a,b in [('I','N'),('F','M'),('T','M')]:
   v=[g[a]['strict']-g[b]['strict'] for g in rows];w,l=v.count(1),v.count(-1)
   ratio=lambda f:round(100*(1-f(a)/f(b)),2)
   r=dict(model=m,group=s,arms=a+b,n=len(v),correct=sum(g[a]['strict'] for g in rows),baseline=sum(g[b]['strict'] for g in rows),wins=w,losses=l,pp=round(100*st.mean(v),2),p=mc(w,l),faster_pct=ratio(lambda a:st.median(g[a]['ms'] for g in rows)),decode_savings_pct=ratio(lambda a:sum(u['completion_tokens'] for g in rows for u in g[a]['usage'])))
   pairs.append(r)
   if s=='all':print(*r.values())
dump('strata',scores);dump('matched',pairs)
