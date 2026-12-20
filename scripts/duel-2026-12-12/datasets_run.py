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
'truthful':('truthfulqa/truthful_qa','multiple_choice','validation'),
'piqa':('ybisk/piqa','plain_text','validation')}
def fetch(k):
 d,c,s=sources[k]
 try:
  r=requests.get('https://datasets-server.huggingface.co/rows',params=dict(dataset=d,config=c,split=s,offset=0,length=100),timeout=45)
  if not r.ok:print(k,r.status_code,r.text[:120],flush=True);return
  rows=r.json()['rows']
  print(k,len(rows),list(rows[0]['row']),flush=True)
  json.dump(dict(source=[d,c,s],revision=r.headers.get('X-Revision'),rows=rows),open(k+'.data','w'))
 except Exception as e:print(k,e,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,sources))
