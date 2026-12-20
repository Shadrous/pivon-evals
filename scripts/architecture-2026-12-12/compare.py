import csv,statistics as st,random,math
d=list(csv.DictReader(open('attempts.csv')))
rows=[]
for phase in sorted(set(x['phase'] for x in d)):
 r=[x for x in d if x['phase']==phase]
 for cmp in sorted(set(x['arm'] for x in r)&set('EJ')):
  for a in sorted(set(x['arm'] for x in r)-set('EJ')):
   v=[x for x in r if x['arm']==a]
   ref={(x['id'],x['worker']):x for x in r if x['arm']==cmp}
   if len(v)!=len(ref) or any((x['id'],x['worker']) not in ref for x in v):continue
   for suite in ['all']+sorted(set(x['suite'] for x in v)):
    g=[x for x in v if suite=='all' or x['suite']==suite]
    h=[ref[x['id'],x['worker']] for x in g]
    wins=sum(int(x['strict'])>int(y['strict']) for x,y in zip(g,h));losses=sum(int(x['strict'])<int(y['strict']) for x,y in zip(g,h))
    def total(k,z):return sum(int(x[k]) for x in z) if all(x[k] for x in z) else None
    def median(k,z):return st.median(float(x[k]) for x in z)
    def saving(k,func):return round(100*(1-func(k,g)/func(k,h)),2) if func(k,h) and func(k,g)!=None else None
    grouped={}
    for x,y in zip(g,h):grouped.setdefault(x['id'],[]).append(int(x['strict'])-int(y['strict']))
    delta=[st.mean(u) for u in grouped.values()]
    rng=random.Random(9823)
    ci=sorted(sum(rng.choices(delta,k=len(delta)))*100/len(delta) for i in range(3000))
    rec=dict(phase=phase,arm=a,control=cmp,suite=suite,ids=len(delta),n=len(g),correct=total('strict',g),mini=total('strict',h),wins=wins,losses=losses,pp=round(st.mean(delta)*100,2),low=round(ci[75],2),high=round(ci[-76],2),median_ms=median('ms',g),mini_ms=median('ms',h),latency_saved=saving('ms',median),decoded_saved=saving('completion_tokens',total),input_saved=saving('prompt_tokens',total))
    rows.append(rec)
    if suite=='all':print(*rec.values())
if rows:
 with open('paired.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
