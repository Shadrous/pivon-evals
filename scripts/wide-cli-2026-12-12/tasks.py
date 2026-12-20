import json,glob,hashlib,random,string
from pathlib import Path
def cases():
 groups={}
 for file in sorted(glob.glob('/content/*.data')):
  k=Path(file).stem
  groups[k]=[]
  for entry in json.load(open(file))['rows']:
   x=entry['row']; i=entry['row_idx']; q=x.get('question',x.get('question_stem'))
   if k in ('arc','commonsense','openbook'):
    choices=x['choices']['text']; idx=x['choices']['label'].index(x['answerKey'])
   elif k=='truthful':
    t=x['mc1_targets']; choices=t['choices'];idx=t['labels'].index(1)
   elif k=='mmlu':choices=x['choices'];idx=x['answer']
   elif k=='hellaswag':q='Choose the most likely continuation. '+x['ctx'];choices=x['endings'];idx=int(x['label'])
   elif k=='winogrande':q='Fill the blank. '+x['sentence'];choices=[x['option1'],x['option2']];idx=int(x['answer'])-1
   elif k=='boolq':q=x['passage']+'\n'+q+'?';choices=['No','Yes'];idx=int(x['answer'])
   elif k=='gsm8k':choices=[];ans=x['answer'].split('####')[-1].strip().replace(',','');q+='\nReturn only the final number without units.'
   else:continue
   if choices:
    order=list(range(len(choices)));random.Random(f'1212-{k}-{i}').shuffle(order)
    ans=string.ascii_uppercase[order.index(idx)]
    q+='\n'+'\n'.join(f'{string.ascii_uppercase[j]}. {choices[v]}' for j,v in enumerate(order))+'\nReturn only the correct option letter.'
   groups[k].append((f'{k}-{i}',q,ans))
  random.Random(1212).shuffle(groups[k])
 for row in zip(*groups.values()):yield from row
def record(id,q,ans,**extra):
 print(json.dumps(dict(id=id,sha=hashlib.sha256(q.encode()).hexdigest(),gold=ans,**extra)),flush=True)
