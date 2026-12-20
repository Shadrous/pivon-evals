import requests, json, random, concurrent.futures, hashlib
sources={
'arc':('allenai/ai2_arc','ARC-Challenge','test'),
'commonsense':('tau/commonsense_qa','default','validation'),
'openbook':('allenai/openbookqa','main','test'),
'boolq':('google/boolq','default','validation'),
'mmlu':('cais/mmlu','all','test'),
'hellaswag':('Rowan/hellaswag','default','validation'),
'winogrande':('allenai/winogrande','winogrande_xl','validation'),
'gsm8k':('openai/gsm8k','main','test'),
'truthful':('truthfulqa/truthful_qa','multiple_choice','validation')}
sources.update(easy=('allenai/ai2_arc','ARC-Easy','test'),sciq=('allenai/sciq','default','test'),piqa=('ybisk/piqa','plain_text','validation'),mathqa=('allenai/math_qa','default','test'),rte=('nyu-mll/glue','rte','validation'),copa=('aps/super_glue','copa','validation'))
def fetch(k):
 d,c,s=sources[k]
 try:
  r=requests.get('https://datasets-server.huggingface.co/rows',params=dict(dataset=d,config=c,split=s,offset=0 if k in ('rte','copa') else 400,length=100),timeout=45)
  if not r.ok:print(k,r.status_code,r.text[:120],flush=True);return
  rows=r.json()['rows']
  print(k,len(rows),list(rows[0]['row']),flush=True)
  json.dump(dict(source=[d,c,s],revision=r.headers.get('X-Revision'),rows=rows),open(k+'.data','w'))
 except Exception as e:print(k,e,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,sources))
subjects='abstract_algebra college_biology computer_security conceptual_physics formal_logic high_school_geography high_school_psychology international_law machine_learning moral_disputes world_religions professional_accounting'.split()
def sample(s):
 try:
  r=requests.get('https://datasets-server.huggingface.co/rows',params=dict(dataset='cais/mmlu',config=s,split='test',offset=50,length=1),timeout=45)
  if r.ok:return r.json()['rows'][0]['row']
 except Exception:pass
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 rows=list(pool.map(sample,subjects))
 print('MMLU subject coverage',sum(x is not None for x in rows),flush=True)
 json.dump(rows,open('balanced.json','w'))
