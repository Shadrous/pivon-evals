import csv,statistics as s
rows=list(csv.DictReader(open('attempts.csv')))
from collections import Counter
out=[]
for phase in sorted(set(d['phase'] for d in rows if d['phase'].startswith(('confirm','devSpeed','devLast')))):
 v=[d for d in rows if d['phase']==phase]
 for a in sorted(set(d['arm'] for d in v)):
  g=[r for r in v if r['arm']==a]
  for suite in ['all','gsm8k','files','mmlu']:
   z=[r for r in g if suite=='all' or r['suite']==suite]
   if len(z)<2: continue
   def n(x):return [int(r[x]) for r in z]
   def p95(k):return sorted(n(k))[(95*len(z)-1)//100]
   out.append(dict(phase=phase,arm=a,suite=suite,n=len(z),median_decode=s.median(n('completion_tokens')),p95_decode=p95('completion_tokens'),p95_ms=p95('ms'),mean_ms=round(s.mean(n('ms')),1),extra_calls=sum(n('requests'))-len(z),multi=sum(x>1 for x in n('requests')),denied=sum(n('denied')),uncached=sum(n('prompt_tokens'))-sum(n('cached_tokens')) if all(r['cached_tokens'] for r in z) else '',errors=sum(r['status'] not in ('Answered','Submitted') for r in z)))
   if suite=='all': print(*out[-1].values())
with open('costs.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
