import sys,tempfile,os,subprocess,json
from pathlib import Path
from tasks import record
from fileset import files
if sys.argv[1]=='mini':
 from adapter import run
 with tempfile.TemporaryDirectory() as root:
  for task in files(root):run((*task,Path(root,'memo.txt').read_text()))
else:
 with tempfile.TemporaryDirectory() as root:
  work=Path(root,'work')
  work.mkdir()
  p=subprocess.Popen(['target/debug/duel',sys.argv[1],os.environ['server'],root,'18300' if 'LFM' in sys.argv[1] else '18310','off'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
  for id,q,ans in files(work):
   print(json.dumps(dict(prompt=q)),file=p.stdin,flush=True)
   events=[]
   for line in p.stdout:
    if line.startswith('EVENT '):events.append(json.loads(line[6:]))
    if line.startswith('RESULT '):
     record(id,q,ans,events=events,**json.loads(line[7:]))
     break
   else:raise RuntimeError('driver terminated')
  p.stdin.close();p.wait()
