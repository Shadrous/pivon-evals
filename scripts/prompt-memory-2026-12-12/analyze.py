from pathlib import Path
import csv,sys,statistics,json,re,hashlib,tarfile,collections
root=Path(sys.argv[1])
ref=Path(sys.argv[2])
hist={(d['model'],d['id'],d['agent']):d for d in csv.DictReader(ref.open()) if d['group'] in ['main','files']}
def norm(answer,gold):
 s=(answer or '').strip().splitlines()
 if not s:return ''
 v=s[-1].strip().strip('* `$').rstrip('.').strip('* ')
 if gold.isalpha():
  m=re.fullmatch(r'(?:[Aa]nswer\s*[:=]\s*)?\(?([A-Z])\)?(?:[.:)]\s+.+)?',v)
  return m[1] if m else ''
 return v.replace(',','') if re.fullmatch(r'-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.\d+)?',v) else ''
def write(name,rs):
 with (root/name).open('w') as out:
  w=csv.DictWriter(out,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
rows=[];db=[]
t=tarfile.open(root/'ab-out.tgz')
for f in t.getnames():
 if not f.endswith(".jsonl") or f in ("probe.jsonl","narrow.jsonl","corrected.jsonl","quiet.jsonl"):continue
 for line in t.extractfile(f):
  if not line.endswith(b'\n'):continue
  d=json.loads(line)
  if 'metrics' not in d:db.append(d);continue
  a=(d['answer'] or '').strip()
  k=d['id'];g=d['gold'];ms=d['metrics']
  model='LFM' if f.startswith('l') else 'Qwen'
  assert ms and not d['errors'],(k,d['errors'])
  bare=hist.get((model,k,'bare'));mini=hist.get((model,k,'mini'))
  if mini:assert mini['prompt_sha']==d['sha'] and mini['gold']==g
  v=ms[0]; tokens=v['prompt_tokens']
  rows.append(dict(model=model,phase=d['phase'],arm=d['arm'],id=k,worker=d['worker'],sha=d['sha'],gold=g,strict=int(a==g),secondary=int(norm(a,g)==g),mini=int(mini['strict']) if mini else None,bare=int(bare['strict']) if bare else None,first=tokens,added=tokens-int(bare['prompt']) if bare else None,offered=len(v['tools_offered']),requests=len(ms),input=sum(x['prompt_tokens'] for x in ms),cached=sum(x['cached_tokens'] or 0 for x in ms),generated=sum(x['completion_tokens'] for x in ms),calls=len(d['calls']),tools=','.join(d['calls']),ms=d['ms'],answer_hash=hashlib.sha256(a.encode()).hexdigest()))
assert len(set((r['phase'],r['model'],r['worker'],r['id'],r['arm']) for r in rows))==len(rows)
if db:
 (root/'memory.json').write_text(json.dumps(db,indent=2))
 print('rebuild',[(x['fast'],x['ms'],x['before'],x['after']) for x in db if 'fast' in x])
if rows:write('attempts.csv',rows)
summ=[]
for key in sorted(set((x['model'],x['phase'],x['arm']) for x in rows)):
 v=[x for x in rows if (x['model'],x['phase'],x['arm'])==key]
 ids=set(x['id'] for x in v)
 s=dict(model=key[0],phase=key[1],arm=key[2],n=len(v),strict=sum(x['strict'] for x in v),secondary=sum(x['secondary'] for x in v),stable=None if key[1]=='holdout' else sum(sum(x['strict'] for x in v if x['id']==k)==3 for k in ids),mini=sum(next(x['mini'] or 0 for x in v if x['id']==k) for k in ids),first=statistics.median(x['first'] for x in v),added=statistics.median(x['added'] for x in v) if v[0]['added']!=None else None,tools=sum(x['calls'] for x in v),decode=sum(x['generated'] for x in v),median_ms=statistics.median(x['ms'] for x in v))
 print(*s.values());summ.append(s)
if summ:write('summary.csv',summ)
