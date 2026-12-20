import sys
import csv,math,json,statistics as stat,tarfile,collections
from pathlib import Path
data=list(csv.DictReader(open('attempts.csv')))
prior={(x['id'],x['agent']):x for x in csv.DictReader(open(sys.argv[1])) if x['group']=='main' and x['model']=='Qwen'}
hold=[x for x in data if x['phase']=='holdout']
if hold:
 result=[]
 for s in ['all']+sorted({x['id'].split('-')[0] for x in hold}):
  rows=[x for x in hold if s=='all' or x['id'].split('-')[0]==s]
  row={'suite':s,'n':len(rows)}
  for a in ['lean','Pivon','mini','bare']:
   other=[prior[x['id'],a] for x in rows] if a!='lean' else rows
   if a!='lean':assert all(x['sha']==y['prompt_sha'] for x,y in zip(rows,other))
   row[a]=sum(int(x['strict']) for x in other)
   row[a+'_secondary']=sum(int(x['normalized' if a!='lean' else 'secondary']) for x in other)
   row[a+'_input']=sum(int(x['prompt' if a!='lean' else 'input']) for x in other)
   row[a+'_gen']=sum(int(x['decoded' if a!='lean' else 'generated']) for x in other)
   if a!='lean':
    d=[int(x['strict'])-int(y['strict']) for x,y in zip(rows,other)]
    w,l=d.count(1),d.count(-1)
    row[a+'_wins']=w;row[a+'_losses']=l
    row[a+'_p']=min(1,2*sum(math.comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
  result.append(row)
  print(s,len(rows),*[row[k] for k in ['lean','Pivon','mini','bare']])
 with open('comparison.csv','w') as stream:
  w=csv.DictWriter(stream,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
 print(result[0])
for phase in ['screen','files']:
 rows=[r for r in data if r['phase']==phase and r['model']=='Qwen']
 for a in sorted({r['arm'] for r in rows}):
  v=[r for r in rows if r['arm']==a]
  print(phase,a,len(v),sum(int(x['strict']) for x in v),sum(int(x['secondary']) for x in v),sum(int(x['calls']) for x in v),sum(int(x['generated']) for x in v),sum(int(x['input']) for x in v))
