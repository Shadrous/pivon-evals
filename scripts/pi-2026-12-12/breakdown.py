import csv,tarfile,collections
t=tarfile.open('proof.tgz')
out=[]
for off,fn,phase in [(200,'../attempts.csv','confirmL'),(300,'attempts.csv','devPi')]:
 sub={}
 for l in t.extractfile(f'subjects{off}.log'):
  i,s,h=l.decode().split()
  sub[i]=s,h
 rows=[r for r in csv.DictReader(open(fn)) if r['phase']==phase and r['suite']=='mmlu']
 assert all(sub[r['id']][1]==r['sha'] for r in rows)
 for a,s in sorted(set((r['arm'],sub[r['id']][0]) for r in rows)):
  v=[r for r in rows if r['arm']==a and sub[r['id']][0]==s]
  out.append(dict(phase=phase,arm=a,subject=s,n=len(v),correct=sum(int(r['strict']) for r in v),invalid=sum(r['status'] not in ('Submitted','Answered') for r in v),denied=sum(int(r['denied']) for r in v)))
  print(*out[-1].values())
with open('subjects.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
