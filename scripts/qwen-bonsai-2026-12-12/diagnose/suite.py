from tasks import *
from fileset import files
import tempfile
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
def questions(wide=False):
 result=[]
 for f in sorted(Path('.').glob('*.data')):
  k=f.stem
  entries=json.load(open(f))['rows']
  random.Random(121213).shuffle(entries)
  if k=='mmlu':
   balanced=json.load(open('balanced.json'))
   if all(balanced):entries=[dict(row_idx=x['subject'],row=x) for x in balanced]
  if wide:
   if k=='mmlu':
    pairs=json.load(open('subjects.json'))
    entries=[dict(row_idx=pair[0]['subject']+'-61',row=pair[0]) for pair in pairs]
   else:entries=entries[12:12+(8 if k=='gsm8k' else 5)]
  else:entries=entries[:12]
  for item in entries:
   x=item['row'];i=item['row_idx'];q=x.get('question',x.get('question_stem'));c=[]
   if k in ('arc','easy','openbook','commonsense'):
    c=x['choices']['text'];a=x['choices']['label'].index(x['answerKey'])
   elif k=='truthful':
    t=x['mc1_targets'];c=t['choices'];a=t['labels'].index(1)
   elif k=='mmlu':c=x['choices'];a=x['answer']
   elif k=='hellaswag':q="Choose the most likely continuation. "+x['ctx'];c=x['endings'];a=int(x['label'])
   elif k=='winogrande':q="Fill the blank. "+x['sentence'];c=[x['option1'],x['option2']];a=int(x['answer'])-1
   elif k=='boolq':q=x['passage']+'\n'+q+'?';c=['No','Yes'];a=int(x['answer'])
   elif k=='sciq':c=[x['correct_answer']]+[x['distractor'+str(j)] for j in range(1,4)];a=0
   elif k=='piqa':q=x['goal'];c=[x['sol1'],x['sol2']];a=x['label']
   elif k=='rte':q='Premise: '+x['sentence1']+'\nHypothesis: '+x['sentence2']+'\nDoes the premise entail the hypothesis?';c=['Yes','No'];a=x['label']
   elif k=='copa':q=x['premise']+'\nChoose the more plausible '+x['question']+'.';c=[x['choice1'],x['choice2']];a=x['label']
   elif k=='mathqa':
    import re
    q=x['Problem'];c=re.split(r'(?:^|,\s*)[a-e]\s*\)\s*',x['options'].strip())[1:];assert len(c)==5,x['options']
    a='abcde'.index(x['correct'])
   elif k=='gsm8k':
    gold=x['answer'].split('####')[-1].strip().replace(',','');q+='\nReturn only the final number without units.'
   else:raise ValueError(k)
   if c:
    assert 0<=a<len(c)
    order=list(range(len(c)));random.Random(f'wide-{k}-{i}').shuffle(order)
    gold=string.ascii_uppercase[order.index(a)]
    q+='\n'+'\n'.join(f'{string.ascii_uppercase[j]}. {c[v]}' for j,v in enumerate(order))+'\nReturn only the correct option letter.'
   result.append((k,str(i),q,gold,''))
 with tempfile.TemporaryDirectory() as folder:
  for i,(key,q,g) in enumerate(files(Path(folder))):
   if wide and i<20:continue
   if i==(60 if wide else 10):break
   result.append(('files',key,q,g,(Path(folder)/'memo.txt').read_text()))
 if wide:
  from twins import twins
  result.extend(twins())
  assert len(result)==200,len(result)
 assert len({digest(q+m) for _,_,q,_,m in result})==len(result)
 random.Random(121213).shuffle(result)
 return result
if __name__=='__main__':
 from collections import Counter
 rows=questions()
 print(Counter(x[0] for x in rows))
 print([(i,k) for k,i,*_ in rows if k=='mmlu'])
 for f in sorted(Path('.').glob('*.data')):
  obj=json.load(open(f));print(f,obj['source'],obj['revision'],digest(f.read_text()))
