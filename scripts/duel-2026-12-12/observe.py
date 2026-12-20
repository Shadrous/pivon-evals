import json,time,glob,subprocess,tarfile,os,sys,collections,statistics,hashlib
from pathlib import Path
fast=sys.argv[1]=='fast'
def rows(file):
 out=[]
 for s in open(file,errors='replace'):
  if s.startswith('{"id"'):
   try:out.append(json.loads(s))
   except ValueError:pass
 return out
def inspect():
 result={}
 for f in sorted(glob.glob("*.m")+glob.glob("*.p")):
  r=rows(f)
  result[f]=[len(r),sum(x["answer"]==x["gold"] for x in r),sum(bool(x.get("error")) or x.get("status","Submitted")!="Submitted" for x in r),round(statistics.median([x['ms'] for x in r])) if r else None]
 for f in sorted(glob.glob('*chores.log')):
  result[f]=[sum(line.startswith(t) for line in open(f)) for t in ('[PASS]','[FAIL]')]
 for f in glob.glob('*.err')+['m.log','parallel.log','file_run.log']:
  if os.path.exists(f):result[f]=Path(f).read_text()[-120:]
 result['gpu']=subprocess.getoutput("nvidia-smi --query-gpu=name,utilization.gpu,memory.used,power.draw --format=csv,noheader")
 result['time']=time.strftime('%T')
 print(json.dumps(result),flush=True)
 Path('/status.tmp').write_text(json.dumps(result))
 os.replace('/status.tmp','/progress.json')
 return result
def pack():
 with tarfile.open('/checkpoint.tmp','w:gz') as tar:
  for pattern in ['*.m','*.p','*.err','*.m3','*.mlog','*chores.json','*chores.log','pivon-*.log','rerun.log','rusttests.log','env.sh','*.gguf.log','emb.log','*lib.log','data.log','watch.log','manifest.json','*.csv']:
   for f in glob.glob(pattern):tar.add(f)
 os.replace('/checkpoint.tmp','/results.tgz')
def manifest():
 import importlib.metadata as im
 data={f:[json.load(open(f))['source'],json.load(open(f))['revision'],hashlib.sha256(open(f,'rb').read()).hexdigest()] for f in glob.glob('*.data')}
 data['packages']={d.name:d.version for d in im.distributions(path=['ms'])}
 data['hardware']=subprocess.getoutput('nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv')
 Path('manifest.json').write_text(json.dumps(data))
manifest()
for n in range(900):
 s=inspect()
 if n%5==0:pack()
 time.sleep(30)
