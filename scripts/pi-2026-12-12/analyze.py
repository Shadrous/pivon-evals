import csv,tarfile,collections,math
data=list(csv.DictReader(open('attempts.csv')))
assert len(data)==180
t=tarfile.open('proof.tgz')
events=collections.defaultdict(list)
for w in range(3):
 i=None
 for line in t.extractfile(f'devPi{w}.log').read().decode(errors='replace').splitlines():
  if line.startswith('CASE '):_,i,a=line.split()
  if i is not None and line.startswith('TRACE '):
   _,arm,turn,forced,denied,calls,size=line.split()
   assert arm==a
   events[i,a].append((int(turn),forced=='true',denied=='true',int(calls),int(size)))
diag={(r['id'],r['arm']):r for r in csv.DictReader(open('diagnostics.csv'))}
out=[]
for r in data:
 k=(r['id'],r['arm']); turns=events[k]
 assert len(turns)==int(r['requests']),k
 assert int(r['offered'])==dict(A=16,K=17,T=17,U=5,V=4)[k[1]]
 last,forced,denied,calls,size=turns[-1]
 out.append(dict(id=k[0],arm=k[1],suite=r['suite'],correct=int(r['strict']),forced=int(forced),denied=int(denied),calls_last=calls,bytes_last=size,ops=diag[k]['events'],status=r['status'],requests=len(turns)))
with open('turns.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
for a in 'AKTUV':
 v=[r for r in out if r['arm']==a and r['suite']=='mmlu']
 assert len(v)==24
 print(a,'MMLU',collections.Counter((r['forced'],r['denied'],r['status'],r['correct']) for r in v),'knowledge',sum('knowledge_search' in r['ops'] for r in v),'read',sum('read_file' in r['ops'] for r in v),'no ops',sum(not r['ops'] for r in v))
for a,b in ['TK','UT','VA','UV','UA']:
 v={r['id']:r['correct'] for r in out if r['arm']==a and r['suite']=='mmlu'}
 diff=collections.Counter(v[r['id']]-r['correct'] for r in out if r['arm']==b and r['suite']=='mmlu')
 n=diff[1]+diff[-1]
 print(a,b,'wins/losses',diff[1],diff[-1], 'exact p',min(1,2*sum(math.comb(n,k) for k in range(min(diff[1],diff[-1])+1))/2**n))
