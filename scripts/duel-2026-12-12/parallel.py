from tasks import *
import subprocess,sys,os,tempfile
p=subprocess.Popen(['target/debug/duel',sys.argv[1],os.environ['server'],tempfile.mkdtemp(),sys.argv[2],'off'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for idx,(id,q,ans) in enumerate(cases()):
 if idx % 3 != int(sys.argv[3]):continue
 print(json.dumps(dict(prompt=q)),file=p.stdin,flush=True)
 events=[]
 for line in p.stdout:
  if line.startswith('EVENT '):events.append(json.loads(line[6:]))
  if line.startswith('RESULT '):
   record(id,q,ans,events=events,**json.loads(line[7:]))
   break
 else:raise RuntimeError('driver terminated')
p.stdin.close();p.wait()
