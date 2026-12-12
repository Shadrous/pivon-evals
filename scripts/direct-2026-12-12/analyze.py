import csv,tarfile,collections,statistics as st,random,math,json,sys,hashlib
from pathlib import Path
def write(name,rows):
 if not rows:return
 with open(phase+'-'+name+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
phase=sys.argv.pop(1)
data={};calls=[];inputs={};issues=[]
for archive in sys.argv[1:] or ['records.tgz']:
 t=tarfile.open(archive)
 for n in sorted(t.getnames()):
  if not n.endswith('.jsonl'):continue
  for l in t.extractfile(n):
   if not l.endswith(b'\n'):continue
   d=json.loads(l)
   if d['phase']!=phase and not (phase=='wide' and d['phase'].startswith('wide')):continue
   arm=d['arm'];k=(d['suite'],d['id']);key=(d['model'],*k,arm)
   assert key not in data,key
   assert d['strict']==int(d['answer'].strip()==d['gold'])
   meta=(d['sha'],d['memo'],d['gold'],d['order'])
   assert inputs.setdefault(k,meta)==meta
   r={x:d[x] for x in ['model','suite','id','arm','worker','sequence','sha','memo','strict','status','ms','requests']}
   u=d['usage']
   if not u or len(u)!=d['requests'] or any(not m or m.get('completion_tokens') is None or m.get('prompt_tokens') is None for m in u):issues.append(key)
   if arm not in 'MN':assert d['recorded']
   tools=[s.split(' ')[0] for s in d['tools']] if arm in 'MN' else d['tools']
   r.update(order=''.join(d['order']),answer_hash=hashlib.sha256(d['answer'].encode()).hexdigest(),ops=','.join(tools),denied=len(d.get('denials',[])),read=int('read_file' in tools or 'cat' in tools),expanded=int(arm in 'DHP' and any('memory' in m.get('tools_offered',[]) for m in u)))
   for i,m in enumerate(u):
    m=m or {}
    calls.append(dict(model=d['model'],suite=k[0],id=k[1],arm=arm,call=i+1,tools=','.join(m.get('tools_offered',['bash'] if arm in 'MN' else [])),prompt=m.get('prompt_tokens'),decoded=m.get('completion_tokens'),cached=m.get('cached_tokens',(m.get('prompt_tokens_details') or {}).get('cached_tokens')),start=m.get("start_ms"),first_delta=m.get("first_delta_ms"),uncached=m.get("prompt_evaluated_tokens"),prefill=m.get("prompt_ms"),decode=m.get("predicted_ms"),elapsed=m.get('elapsed_ms'),outcome=m.get('outcome')))
   r['first']=u[0]['prompt_tokens'] if u else None
   for name,f in [('input','prompt_tokens'),('decoded','completion_tokens')]:r[name]=sum(m[f] for m in u) if key not in issues else None
   data[key]=r
print(len(data),'attempts',len(inputs),'questions',len(calls),'requests',len(issues),'missing metrics',issues[:2])
write('attempts',list(data.values()));write('requests',calls)
summary=[];pairs=[]
for model in sorted(set(x[0] for x in data)):
 for suite in ['all']+sorted(set(x[1] for x in data)):
  groups={a:{k[1:3]:r for k,r in data.items() if k[0]==model and (suite=='all' or k[1]==suite) and k[3]==a} for a in sorted(set(r['arm'] for r in data.values() if r['model']==model))}
  for a,g in groups.items():
   if not g:continue
   def vals(f):return [x[f] for x in g.values()]
   def total(f):return sum(vals(f)) if None not in vals(f) else None
   rec=dict(model=model,suite=suite,arm=a,n=len(g),passed=total('strict'),ms=st.median(vals('ms')),first=st.median(vals('first')),input=total('input'),decoded=total('decoded'),requests=total('requests'),ops=sum(bool(x) for x in vals('ops')),denied=total('denied'),read=total('read'),expanded=total('expanded'),failures=sum(x not in ('Answered','Submitted') for x in vals('status')))
   summary.append(rec)
   if suite=='all':print(*rec.values())
  for ref in set(groups)&set('BMN'):
   for candidate in sorted(set(groups)-set('MN'+ref)):
    if ref in 'MN' and (candidate=='I')!=(ref=='N'):continue
    g,h=groups[candidate],groups[ref]
    if not g or g.keys()!=h.keys():continue
    diff=[g[k]['strict']-h[k]['strict'] for k in sorted(g)]
    wins,losses=diff.count(1),diff.count(-1);n=wins+losses
    p=min(1,2*sum(math.comb(n,i) for i in range(min(wins,losses)+1))/2**n)
    rng=random.Random(121213)
    ci=sorted(100*sum(rng.choices(diff,k=len(diff)))/len(diff) for _ in range(5000))
    pairs.append(dict(model=model,suite=suite,candidate=candidate,reference=ref,n=len(g),wins=wins,losses=losses,delta=round(100*st.mean(diff),2),low=round(ci[125],2),high=round(ci[-126],2),p=p))
write('summary',summary);write('paired',pairs)
