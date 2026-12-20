from pathlib import Path
import json,statistics,math,sys,tarfile
from collections import Counter
def rows(f):
 return [json.loads(l) for l in f.splitlines() if l.startswith(b'{')]
def median(r):return round(statistics.median(r)/1000,2)
def p95(r):return round(sorted(r)[math.ceil(.95*len(r))-1]/1000,2)
for name in sys.argv[1:]:
 t=tarfile.open(name)
 for f in t.getnames():
  b=t.extractfile(f).read()
  if not b:continue
  if f.endswith('scale.csv'):
   for r in rows(b):
    print(f,r['n'],r['top1'],median(r['times_us']),p95(r['times_us'])) if 'n' in r else print(r)
  elif f.endswith('chores.json'):
   d=json.loads(b)
   print(f,d['passed'],d['total'],d['total_model_requests'],d['total_tool_calls'],round(d['wall_time_s']),[(v['id'],v['failures']) for v in d['chores'] if not v['passed']])
  elif f.endswith('hybrid.csv') or f.endswith('lexical.csv'):
   r=rows(b)
   print(f,len(r),sum(x['messages'] for x in r),Counter((x['present'],x['gold']>0,x['support']>0,x['id'].endswith('_abs')) for x in r))
   for k in ['all']+sorted(set(x['kind'] for x in r)):
    a=[x for x in r if (k=='all' or x['kind']==k) and x['present'] and x['gold']>0 and not x['id'].endswith('_abs')]
    if not a:continue
    times=[x['search_us'] for x in a]
    print(k,len(a),sum(x['session_rank']==1 for x in a),sum(x['matched']>0 for x in a),sum(x['matched']==x['gold'] for x in a),sum(bool(x['rank']) for x in a),median(times),p95(times))
