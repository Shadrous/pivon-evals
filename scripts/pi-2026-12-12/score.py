import tarfile,csv,statistics as st,collections as co,json,sys,hashlib
t=tarfile.open("proof.tgz")
rows=[]
for f in sorted(t.getnames()):
 if not f.endswith('.jsonl'):continue
 for l in t.extractfile(f):
  if not l.endswith(b'\n'):continue
  d=json.loads(l);u=d['usage'];a=d['arm'];id=d['id']
  r={k:d[k] for k in ['phase','worker','model','mode','arm','id','sha','memo','strict','ms','requests','gold']}
  if d['phase']=='iterQ2' and id.startswith('file'):r['id']=id+'-legacy-seed'
  r.update(suite='files' if id.startswith('file') else id.split('-')[0],status=d['status'][:100],usage=len(u),tools=len(d['tools']),read=int(any('cat ' in x or x=='read_file' for x in d['tools'])),denied=d.get('denials',0),answer_hash=hashlib.sha256(d['answer'].encode()).hexdigest())
  for key in ['prompt_tokens','completion_tokens','cached_tokens']:
   vals=[(v.get('prompt_tokens_details') or {}).get('cached_tokens') if a in 'EJ' and key=='cached_tokens' else v.get(key) for v in u if v]
   r[key]=sum(vals) if len(vals)==len(u) and vals and None not in vals else None
  r['first']=u[0]['prompt_tokens'] if u and u[0] else None
  r['offered']=len(u[0]['tools_offered']) if u and a not in 'EJ' else 1 if a in 'EJ' else None
  rows.append(r)
assert len(rows)==len(set((x['phase'],x['worker'],x['arm'],x['id']) for x in rows))
for x in set(r['id'] for r in rows):
 assert len(set((r['sha'],r['memo'],r['gold']) for r in rows if r['id']==x))==1
def write(path,l):
 if not l:return
 with open(path,'w') as f:
  w=csv.DictWriter(f,fieldnames=l[0]);w.writeheader();w.writerows(l)
write('attempts.csv',rows)
summ=[]
for phase in sorted(set(r['phase'] for r in rows)):
 group=[r for r in rows if r['phase']==phase]
 for a in sorted(set(r['arm'] for r in group)):
  v=[r for r in group if r['arm']==a]
  for suite in ['all']+sorted(set(r['suite'] for r in v)):
   s=[r for r in v if suite=='all' or r['suite']==suite]
   def median(k):return st.median(r[k] for r in s) if all(r[k]!=None for r in s) else None
   def total(k):return sum(r[k] for r in s) if all(r[k]!=None for r in s) else None
   d=dict(phase=phase,arm=a,suite=suite,n=len(s),passes=total('strict'),first=median('first'),offered=median('offered'),input=total('prompt_tokens'),cached=total('cached_tokens'),decoded=total('completion_tokens'),calls=total('requests'),ms=median('ms'),reads=total('read'),failures=sum(x['status'] not in ['Submitted','Answered'] for x in s))
   summ.append(d)
   if (not sys.argv[1:] and suite=='all') or phase in sys.argv[1:]:print(*d.values())
write('summary.csv',summ)
