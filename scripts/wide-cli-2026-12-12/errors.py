import glob,tarfile,json,collections
g=collections.defaultdict(collections.Counter)
for name in sorted(glob.glob('records*.tgz')):
 t=tarfile.open(name)
 for member in t:
  if not member.name.endswith('.jsonl'):continue
  for l in t.extractfile(member):
   if not l.endswith(b'\n'):continue
   r=json.loads(l);a=r['answer'].strip()
   if not r['strict']:
    reason='empty' if not a else 'multiline' if '\n' in a else 'other'
    g[r['model'],r['arm']][reason]+=1
    if r['suite']=='files' and r['arm']=='P':print(r['model'],r['id'],reason,len(a),r['tools'])
for key,v in sorted(g.items()):print(key,v)
