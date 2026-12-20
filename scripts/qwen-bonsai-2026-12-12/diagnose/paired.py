import csv,tarfile,glob,json,collections,statistics
db=collections.defaultdict(dict)
for f in sorted(glob.glob('../pivon-next/records*.tgz')):
 t=tarfile.open(f)
 for name in t.getnames():
  if name.startswith('wide') and name.endswith('.jsonl'):
   for line in t.extractfile(name):
    d=json.loads(line)
    db[d['model'],d['suite'],d['id']][d['arm']]=d
with open('discordance.csv','w') as out:
 w=csv.writer(out);w.writerow(['model','suite','id','P','mini','operations','P_calls','mini_calls','P_tokens','mini_tokens','P_answer','mini_answer','gold'])
 for model in ['Qwen','LFM']:
  cnt=collections.Counter()
  for (m,k,i),v in sorted(db.items()):
   if m!=model:continue
   p,n=v['I'],v['N']; diff=p['strict']-n['strict'];group='file' if k in ('files','override') else 'ops' if p['tools'] else 'plain'
   cnt[group,diff]+=1
   if diff:
    tally=lambda r:sum(x['completion_tokens'] for x in r['usage'])
    w.writerow([m,k,i,p['strict'],n['strict'],','.join(p['tools']),p['requests'],n['requests'],tally(p),tally(n),p['answer'],n['answer'],p['gold']])
    if m=='Qwen' and diff==-1:print(k,i,p['gold'],repr(p['answer'][-80:]),n['requests'])
  print(model,cnt)
