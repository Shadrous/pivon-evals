"""Summarize exported Colab checkpoint tarballs. Never execute model output."""
import json,tarfile,re,statistics,collections,math,random,csv,sys,hashlib
from pathlib import Path
def readtar(file):
 with tarfile.open(file) as t:
  return {f.name:t.extractfile(f).read() for f in t if f.isfile()}
def norm(answer,gold):
 s=(answer or '').strip().splitlines()
 if not s:return ''
 v=s[-1].strip().strip('* `$').rstrip('.').strip('* ')
 if gold.isalpha():
  m=re.fullmatch(r'(?:[Aa]nswer\s*[:=]\s*)?\(?([A-Z])\)?(?:[.:)]\s+.+)?',v)
  return m[1] if m else ''
 return v.replace(',','') if re.fullmatch(r'-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.\d+)?',v) else ''
def parse(data,channel):
 rows=[]
 for f,b in sorted(data.items()):
  if not f.endswith(('.m','.p')):continue
  agent='Pivon' if f.endswith('.p') else ('bare' if '.raw.' in f else 'mini')
  model=f.split('.')[0].split('-')[0]
  if f=='warmup.m':model='LFM'
  group='files' if '.files.' in f else 'warmup' if f=='warmup.m' else channel
  # Concurrent stdout can join JSON objects and insert provider banners.
  stream=b.decode("utf-8")
  decoder=json.JSONDecoder()
  for match in re.finditer(r'\{"id":',stream):
   d,_=decoder.raw_decode(stream,match.start())
   gold=d['gold'];a=(d['answer'] or '').strip()
   if "already in use" in (d.get("error") or ""):continue
   events=[v['event'] for v in d.get('events',[])]
   tools=[e['payload']['tool_name'] for e in events if e['type']=='ToolStarted']
   done=[e['payload'] for e in events if e['type']=='ToolFinished']
   met=[e['payload']['metrics'] for e in events if e['type']=='ModelRequest']
   if agent!='Pivon':
    met=[u for u in d['usage'] if u];tools=['bash']*len(d['commands'])
   def sum_if(key):
    return sum(v[key] for v in met) if met and all(v.get(key)!=None for v in met) else None
   status=d.get('status') or ('Error' if d.get('error') else 'Answered')
   ok=status in ('Answered','Submitted')
   rows.append(dict(group=group,model=model,agent=agent,suite=d['id'].split('-')[0],id=d['id'],prompt_sha=d['sha'],gold=gold,strict=int(ok and a==gold),normalized=int(ok and norm(a,gold)==gold),status=status,empty=int(not a),ms=d['ms'],requests=d.get('calls',len(met)),usage_records=len(met),prompt=sum_if('prompt_tokens'),decoded=sum_if('completion_tokens'),cached=sum_if('cached_tokens') if agent=='Pivon' else sum((v.get('prompt_tokens_details') or {}).get('cached_tokens',0) for v in met) if met and all((v.get('prompt_tokens_details') or {}).get('cached_tokens') is not None for v in met) else None,tool_calls=len(tools),tool_names=' '.join(tools),tool_failures=sum(not x['success'] for x in done) if agent=='Pivon' else None,first_direct=int(bool(d.get('direct')) and d['direct'][0]==gold),answer_sha=hashlib.sha256(a.encode()).hexdigest()))
 return rows
def save(file,rows):
 with open(file,'w') as out:
  w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def comp(rows,baseline="mini"):
 out=[]
 for group,model in sorted(set((r['group'],r['model']) for r in rows)):
  subset=[r for r in rows if r['group']==group and r['model']==model]
  for suite in ['all']+sorted(set(x['suite'] for x in subset)):
   agents=[{x['id']:x for x in subset if x['agent']==a and suite in ('all',x['suite'])} for a in ('Pivon',baseline)]
   ids=sorted(set(agents[0])&set(agents[1]))
   if not ids:continue
   p,m=[[a[k] for k in ids] for a in agents]
   assert all(x['prompt_sha']==y['prompt_sha'] and x['gold']==y['gold'] for x,y in zip(p,m))
   n=len(ids)
   row=dict(baseline=baseline,group=group,model=model,suite=suite,pairs=n)
   for key in ('strict','normalized'):
    diff=[x[key]-y[key] for x,y in zip(p,m)]
    w,l=diff.count(1),diff.count(-1)
    rng=random.Random(1212)
    draws=sorted(sum(rng.choices(diff,k=n))*100/n for _ in range(3000))
    row.update({key+'_wins':w,key+'_losses':l,key+'_delta_pp':round(100*sum(diff)/n,2),key+'_ci':[round(draws[k],1) for k in (75,2924)],key+'_p':min(1,2*sum(math.comb(w+l,k) for k in range(min(w,l)+1))/2**(w+l))})
   for a,v in [('p_',p),('m_',m)]:
    for key in ('strict','normalized','empty','requests','usage_records','tool_calls','first_direct','prompt','decoded','cached'):
     row[a+key]=sum(x[key] or 0 for x in v)
    row[a+'missing']=sum(x['prompt']==None or x['decoded']==None or x['usage_records']!=x['requests'] for x in v)
    row[a+'errors']=sum(x['status'] not in ('Answered','Submitted') for x in v)
    row[a+'median']=round(statistics.median(x['ms'] for x in v))
    row[a+'p95']=sorted(x['ms'] for x in v)[math.ceil(.95*n)-1]
   out.append(row)
 return out
if __name__=='__main__':
 rows=[]
 for device in ('l4','fast'):
  data=readtar(device+'.tgz')
  rows.extend(parse(data,{'l4':'pilot','fast':'main'}[device]))
  for name,b in data.items():
   if name.endswith(('.m3','.json','.log')) and b:Path(device+'-'+name).write_bytes(b)
  print(device,collections.Counter((x['group'],x['model'],x['agent']) for x in rows))
 assert len(set((x['group'],x['model'],x['agent'],x['id']) for x in rows))==len(rows)
 save('attempts.csv',rows)
 comparisons=comp(rows)+comp(rows,"bare")
 save('paired.csv',comparisons)
 for x in comparisons:
  if x['suite']=='all': print(x['group'],x['model'],*[x[k] for k in ('pairs','p_strict','m_strict','p_normalized','m_normalized','p_missing','m_missing')])
