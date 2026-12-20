import csv,collections,glob,tarfile,hashlib
from pathlib import Path
rows=list(csv.DictReader(open('attempts.csv')))
requests=list(csv.DictReader(open('requests.csv')))
keys=lambda r:(r['model'],r['suite'],r['id'],r['arm'])
assert len(rows)==996 and len(set(map(keys,rows)))==len(rows)
assert len(requests)==sum(int(r['requests']) for r in rows)
assert all(r['decoded'] and r['prompt'] for r in requests)
for model in ('LFM','Qwen'):
 for arm,number in [('B',16),('P',6),('M',1)]:
  runs=[r for r in rows if r['model']==model and r['arm']==arm]
  assert len(runs)==166
  assert sorted(collections.Counter(r['suite'] for r in runs).values())==[10]+[12]*13
  first=[r for r in requests if r['model']==model and r['arm']==arm and r['call']=='1']
  counts=collections.Counter(len(r['tools'].split(',')) for r in first)
  assert len(first)==166
  print(model,arm,'first request tool counts',counts,'statuses',collections.Counter(r['status'] for r in runs))
  if arm=='P':assert all('discover_tools' in r['tools'] and 'submit_answer' in r['tools'] for r in first)
  if arm=='B':assert all('discover_tools' not in r['tools'] and 'submit_answer' not in r['tools'] for r in first)
  print('non-file operation attempts',sum(bool(r['ops']) for r in runs if r['suite']!='files'),'file answers with read',sum(int(r['read'])*int(r['strict']) for r in runs if r['suite']=='files'))
print('Verified',len(rows),'unique attempts',len(requests),'requests')
for name in sorted(glob.glob('records*.tgz')):
 t=tarfile.open(name)
 print(name,t.extractfile('binary.log').read().decode().strip())
 print('manifest',hashlib.sha256(t.extractfile('manifest.log').read()).hexdigest())
 print('source verified',len(t.extractfile('verified.log').readlines()))
 for f in sorted(t.getnames()):
  if f.endswith('.log') and f.startswith(('LFM0','LFM1','Qwen0','Qwen1')):
   print(f,[l.decode().strip() for l in t.extractfile(f) if l.startswith(b'CLOSE')])
