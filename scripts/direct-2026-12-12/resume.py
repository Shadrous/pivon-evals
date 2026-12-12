import json,tarfile,glob,collections,os
from pathlib import Path
counts=collections.Counter()
for path in sorted(glob.glob('records*.tgz')):
 with tarfile.open(path) as t:
  for name in t.getnames():
   if not name.startswith('wide') or not name.endswith('.jsonl'):continue
   for line in t.extractfile(name):
    if not line.endswith(b'\n'):continue
    d=json.loads(line);k=d['phase'],d['model']
    step=counts[k]
    assert step<100 and step//5==d['sequence'] and d['order'][step%5]==d['arm'],(step,k)
    counts[k]+=1
with open('schedule.sh','w') as f:
 for i in range(10):
  for m in ['Qwen','LFM']:
   n=counts['wide'+str(i),m]
   if n<100:print('batch',m,'wide'+str(i),'FITMN 1',n,0,file=f)
print('complete',sum(counts.values()),'of 2000',flush=True)
