from tasks import *
from fileset import files
import subprocess,tempfile,os,sys,time,requests
model,path,phase,mode,arms,w,lo,hi,selection=sys.argv[1:]
w,lo,hi=int(w),int(lo),int(hi)
port=19400
root=Path(tempfile.mkdtemp());work=root/'work';work.mkdir()
out=Path('/content',phase+str(w)+'.jsonl')
done={(x['id'],x['arm']) for x in map(json.loads,out.open())} if out.exists() else set()
if set('EJ')&set(arms):
 import mini
 for _ in range(300):
  try:
   if requests.get(f'http://127.0.0.1:{port}/health',timeout=2).ok:break
  except Exception:pass
  time.sleep(1)
 else:raise RuntimeError("mini server down")
client=subprocess.Popen(['target/debug/duel',path,os.environ['server'],str(root),str(19200+w),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def pivon(q,arm):
 print(json.dumps(dict(prompt=q,arm=arm)),file=client.stdin,flush=True)
 metrics=[];tools=[];errors=[];denials=0
 for l in client.stdout:
  if l.startswith('EVENT '):
   event=json.loads(l[6:])['event'];t=event['type'];v=event.get('payload',{})
   if t=='ModelRequest': metrics.append(v['metrics'])
   if t=='ToolStarted':tools.append(v['tool_name'])
   if t=='ToolApprovalRequired':denials+=1
   if t=='Error':errors.append(v['message'])
  if l.startswith('RESULT '):
   r=json.loads(l[7:])
   return dict(answer=(r['answer'] or '').strip(),status=r.get('error') or 'Answered',errors=errors,usage=metrics,tools=tools,denials=denials,requests=len(metrics))
 raise RuntimeError('driver exited')
rng=random.Random(12500+w+lo)
groups={}
for item in cases():groups.setdefault(item[0].split('-')[0],[]).append((*item,None))
assert len(groups)==9 and all(len(x)==100 for x in groups.values())
groups['files']=[(*item,(work/'memo.txt').read_text()) for item in files(work)]
items=[groups[k][i] for i in ([2,3,6,7] if phase.startswith("iter") else range(lo,hi)) for k in selection.split(",") if k=="mmlu" or i<6]
if phase.startswith(('iter','confirm','verify','dev')):items=[x for i,x in enumerate(items) if i%3==w]
rng.shuffle(items)
if phase.startswith(('iter','confirm','verify','dev')):
 for a in ["A"]:
  start=time.monotonic()
  if a=="J":d=mini.run(("warmup","Say hello.",None),port,mode=="on",None,True)
  else:d=pivon("Say hello.",a)
  print("WARMUP",a,d['status'],round(time.monotonic()-start,3),flush=True)
for id,q,g,memo in items:
 order=rng.sample(arms,len(arms))
 
 for arm in order:
  if (id,arm) in done:continue
  if memo:(work/'memo.txt').write_text(memo)
  else:(work/'memo.txt').unlink(missing_ok=True)
  print("CASE",id,arm,file=sys.stderr,flush=True)
  t=time.monotonic()
  d=mini.run((id,q,None),port,mode=='on',memo,arm=='J') if arm in 'EJ' else pivon(q,arm)
  d.update(model=model,phase=phase,mode=mode,arm=arm,worker=w,id=id,sha=hashlib.sha256(q.encode()).hexdigest(),gold=g,ms=round(1000*(time.monotonic()-t)),strict=int(d['answer']==g),memo=hashlib.sha256(memo.encode()).hexdigest() if memo else '')
  with out.open('a') as f: print(json.dumps(d),file=f,flush=True)
  if not d['usage']:raise RuntimeError(d['status'])
client.stdin.close();client.wait()
