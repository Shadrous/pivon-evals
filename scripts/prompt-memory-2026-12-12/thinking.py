from tasks import *
from fileset import files
import subprocess,tempfile,os,sys,time
worker=int(sys.argv[2])
root=Path(tempfile.mkdtemp())
work=root/'work'
work.mkdir()
client=subprocess.Popen(['target/debug/duel',sys.argv[1],os.environ['server'],str(root),str(19400+worker),'on'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def submit(item,arm,phase):
 id,q,ans=item
 print(json.dumps(dict(prompt=q,arm=arm)),file=client.stdin,flush=True)
 metrics=[];calls=[];errors=[];denials=0
 for l in client.stdout:
  if l.startswith('EVENT '):
   event=json.loads(l[6:])['event'];t=event['type'];v=event.get('payload',{})
   if t=='ModelRequest':metrics.append(v['metrics'])
   if t=='ToolStarted':calls.append(v['tool_name'])
   if t=='ToolApprovalRequired':denials+=1
   if t=='Error':errors.append(v['message'])
  if l.startswith('RESULT '):
   r=json.loads(l[7:])
   if r.get('error'):errors.append(r['error'])
   record(id,q,ans,phase=phase,arm=arm,worker=worker,answer=r['answer'],ms=r['ms'],metrics=metrics,calls=calls,errors=errors,denials=denials)
   if errors and not metrics:raise RuntimeError(errors)
   return
 raise RuntimeError('driver exited')
rows=list(cases());assert len(rows)==900
for row in [x for x in rows if x[0].startswith('gsm8k-')][-6:]:
 submit(row,'lean','thinking')
client.stdin.close();client.wait()
