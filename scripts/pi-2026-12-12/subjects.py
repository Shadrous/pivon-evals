import collections,os,json,requests,sys
os.chdir('/content')
sys.path.insert(0,'/content')
from tasks import cases
import tasks
def rows(offset):
 if offset==300:return json.load(open('mmlu.data'))['rows']
 r=requests.get('https://datasets-server.huggingface.co/rows',params=dict(dataset='cais/mmlu',config='all',split='test',offset=offset,length=100),timeout=40)
 r.raise_for_status()
 return r.json()['rows']
import hashlib
for offset in [300,200]:
 data=rows(offset)
 byid={r['row_idx']:r['row']['subject'] for r in data}
 print(collections.Counter(byid.values()))
 import random
 ids=list(byid)
 random.Random(1212).shuffle(ids)
 print(collections.Counter(byid[i] for i in (ids[:24] if offset==300 else ids[40:])))
 with open('subjects'+str(offset)+'.log','w') as f:
  for r in data:
   row=r['row']; i=r['row_idx']; order=list(range(len(row['choices'])));random.Random(f'1212-mmlu-{i}').shuffle(order)
   q=row['question']+'\n'+'\n'.join(f'{chr(65+j)}. {row["choices"][v]}' for j,v in enumerate(order))+'\nReturn only the correct option letter.'
   print('mmlu-'+str(i),row['subject'],hashlib.sha256(q.encode()).hexdigest(),file=f)
