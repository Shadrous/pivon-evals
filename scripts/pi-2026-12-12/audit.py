import csv,hashlib,tarfile,json,collections,statistics as st
from pathlib import Path
archive=tarfile.open('proof.tgz')
attempt=list(csv.DictReader(open('attempts.csv')))
usage=[];notes=[];fail=[]
for f in sorted(archive.getnames()):
 if not f.endswith('.jsonl'):continue
 for l in archive.extractfile(f):
  if not l.endswith(b'\n'): continue
  d=json.loads(l)
  keys={k:d[k] for k in ('phase','id','arm','worker')}
  if d['phase']=='iterQ2' and keys['id'].startswith('file'):keys['id']+='-legacy-seed'
  assert d['strict']==int(d['answer'].strip()==d['gold'])
  if d['requests']!=len(d['usage']) or not d['usage']:fail.append((keys,'missing usage'))
  for j,u in enumerate(d['usage']):
   if not u:fail.append((keys,'missing metrics'));continue
   offered=u.get('tools_offered',['bash'] if d['arm'] in 'EJ' else [])
   cached=u.get('cached_tokens',(u.get('prompt_tokens_details') or {}).get('cached_tokens'))
   r=dict(**keys,call=j+1,tools=','.join(offered),prompt=u.get('prompt_tokens'),cached=cached,decoded=u.get('completion_tokens'),outcome=u.get('outcome'),elapsed_ms=u.get('elapsed_ms'),prompt_ms=u.get('prompt_ms'),predicted_ms=u.get('predicted_ms'))
   usage.append(r)
   if r['prompt']==None or r['decoded']==None:fail.append((keys,'missing tokens'))
  notes.append(dict(**keys,placeholder=int('ANSWER' in d['answer']),empty=int(not d['answer']),multiline=int(len(d['answer'].splitlines())>1),events=','.join([x.split(' ')[0] for x in d['tools']]) if d['arm'] in 'EJ' else ','.join(d['tools'])))
for name,v in [('requests',usage),('diagnostics',notes)]:
 with open(name+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=v[0]);w.writeheader();w.writerows(v)
print(len(attempt),'attempts',len(usage),'requests',len(fail),'incomplete metrics',fail[:2])
for phase in sorted(set(r['phase'] for r in attempt)):
 v=[r for r in attempt if r['phase']==phase]
 counts=collections.Counter((r['id'],r['arm']) for r in v)
 a=sorted({r['arm'] for r in v})
 n=len(set(r['id'] for r in v))
 print(phase,n,'IDs',''.join(a),len(v), 'balanced',len(counts)==len(a)*n and len(set(counts.values()))==1,'placeholder',sum(x['placeholder'] for x in notes if x['phase']==phase))
