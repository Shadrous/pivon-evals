import json,tarfile,glob,csv,collections,statistics as st
t=tarfile.open('records.tgz')
data={}
for name in t.getnames():
 if not name.endswith('.jsonl') or not name.startswith('format'):continue
 for line in t.extractfile(name):
  if not line.endswith(b'\n'):continue
  d=json.loads(line);k=(d['model'],d['suite'],d['id'],d['arm'])
  assert k not in data
  data[k]=d
print(len(data),'rows')
with open('attempts.csv','w') as f:
 w=csv.writer(f);w.writerow('model suite id arm strict answer expected ms calls decoded operations status prompt_sha256 fixture_sha256'.split())
 for k,d in sorted(data.items()):
  assert d['usage'] and d['recorded']
  if d['strict'] is not None:assert d['strict']==(d['gold']==d['answer'].strip())
  if k[-1]=='F' and (*k[:-1],'B') in data:
   z=data[(*k[:-1],'B')];assert all(z[x]==d[x] for x in ['sha','memo','order','gold'])
  w.writerow([*k,d['strict'],d['answer'],d['gold'],d['ms'],d['requests'],sum(u['completion_tokens'] for u in d['usage']),','.join(d['tools']),d['status'],d['sha'],d['memo']])
for m in ['Qwen','LFM']:
 for a in 'BF':
  rows=[d for (model,s,i,arm),d in data.items() if model==m and arm==a]
  if not rows:continue
  print(m,a,len(rows),'reads',sum('read_file' in d['tools'] for d in rows),'md',st.median(d['ms'] for d in rows),'calls',sum(d['requests'] for d in rows))
  for group in ['repeat','fresh']:
   x=[d for d in rows if d['suite']==group];print(group,sum(d['strict'] for d in x),len(x),[(d['id'],d['answer'][:60]) for d in x if not d['strict']][:6])
  if __import__('sys').argv[1:]:
   for d in rows:
    if d['strict'] is None:print(d['id'],d['gold'],d['answer'][:160])
