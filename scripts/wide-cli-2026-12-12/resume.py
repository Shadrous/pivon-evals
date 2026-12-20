# Only send offsets and hashes to a fresh VM, never saved results.
from pathlib import Path
import glob,tarfile,json,collections
prefix=collections.Counter()
for archive in sorted(glob.glob('records-*.tgz')):
 t=tarfile.open(archive)
 for n in sorted(t.getnames()):
  if not n.endswith('.jsonl'):continue
  for l in t.extractfile(n):
   if l.endswith(b'\n'):
    r=json.loads(l);key=r['model']+str(r['worker'])
    assert r['sequence']*3+r['order'].index(r['arm'])==prefix[key],(key,prefix[key],r['sequence'])
    prefix[key]+=1
print(prefix)
source=Path('worker.py').read_text().replace(' for index,(suite',' skip='+repr(dict(prefix))+'.get(model+str(w),0)\n for index,(suite').replace('  for a in order:', '  for position,a in enumerate(order):\n   if index*3+position < skip:continue')
script=Path('run.sh').read_text()
if prefix['LFM0']==prefix['LFM1']==249:script=script.replace('in LFM Qwen','in Qwen')
Path('resumed').mkdir(exist_ok=True)
Path('resumed/worker.py').write_text(source)
Path('resumed/run.sh').write_text(script)
with tarfile.open('resume.tgz','w:gz') as t:
 for f in 'worker.py run.sh mini.py tasks.py fileset.py suite.py snap.py'.split():
  t.add('resumed/'+f if f in ('worker.py','run.sh') else f,arcname=f)
