import csv,statistics,collections,json,math
from score import save,readtar
def products():
 d=readtar('l4.tgz')
 memory=[];chores=[];recall=[];scale=[];samples=[]
 for name,body in d.items():
  if not body:continue
  if name.endswith('.m3'):
   a=json.loads(body)
   for v in a['cases']:
    memory.append(dict(model=a['model'],restart=a['real_process_restart'],summaries=a['compaction_summaries_created'],minilm=a['minilm_loaded'],**{k:w for k,w in v.items() if k not in ['answer','grounding_detail']}))
  if name.endswith('chores.json'):
   a=json.loads(body)
   for v in a['chores']:
    chores.append(dict(model=a['model'],suite=name.split('.')[1],approvals=sum(len(t['approvals_requested']) for t in v['turns']),**{k:w for k,w in v.items() if k not in ['turns','reopened_ledger','checks','failures']},failures=v['failures']))
  if name.startswith(('lex-','sem-')) and name.endswith('.csv'):
   for l in body.splitlines():
    if l.endswith(b'}'):recall.append(json.loads(l))
  if name in ('scale.csv','release_scale.csv'):
   for l in body.splitlines():
    if l.endswith(b'}'):scale.append(dict(build=name,**json.loads(l)))
 if chores:save('chores.csv',chores)
 if memory:save('restart.csv',memory)
 if recall:save('longmem.csv',recall)
 if scale:open('scale.json','w').write(json.dumps(scale,indent=2))
 for device in ('fast','l4'):
  files=readtar(device+'.tgz')
  for l in files['watch.log'].splitlines():
   if not l.endswith(b'}'):continue
   row=json.loads(l)
   samples.append(dict(device=device,time_utc=row['time'],gpu=row['gpu'],completed=json.dumps({k:v[0] for k,v in row.items() if k.endswith(('.m','.p'))})))
 save('gpu.csv',samples)
 return memory,chores,recall,scale
