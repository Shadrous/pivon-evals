from tasks import *
import requests,concurrent.futures,time
def run(t):
 id,q,ans=t
 st=time.monotonic()
 try:
  resp=requests.post('http://127.0.0.1:18132/v1/chat/completions',json=dict(model='benchmark',messages=[dict(role='user',content=q)],chat_template_kwargs=dict(enable_thinking=False),max_tokens=4096),timeout=900)
  resp.raise_for_status()
  d=resp.json()
  rec=dict(answer=d['choices'][0]['message']['content'],usage=[d.get('usage')],status='Answered',finish=d['choices'][0]['finish_reason'])
 except Exception as e:rec=dict(answer='',status=type(e).__name__,usage=[])
 record(id,q,ans,ms=round(1000*(time.monotonic()-st)),calls=1,commands=[],**rec)
with concurrent.futures.ThreadPoolExecutor(12) as pool:list(pool.map(run,cases()))
