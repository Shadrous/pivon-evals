import tarfile,glob,csv,json,collections,statistics as st
orig={(d['suite'],d['id'],d['arm']):d for d in csv.DictReader(open('../pivon-next/wide-attempts.csv')) if d['model']=='Qwen'}
groups=collections.defaultdict(dict)
for archive in sorted(glob.glob('records*.tgz')):
 t=tarfile.open(archive)
 for n in t.getnames():
  if n.endswith('.jsonl') and n.startswith(('replay','pilot')):
   for line in t.extractfile(n):
    if not line.endswith(b'\n'):continue
    d=json.loads(line);k=d['suite'],d['id'];a=d['arm']
    assert a not in groups[k]
    o=orig[(*k,'I')];assert (o['sha'],o['memo'])==(d['sha'],d['memo'])
    groups[k][a]=d
print(sum(map(len,groups.values())),len(groups))
for key in ['all','nonfile','file','gsm8k','loss','control']:
 data=[g for k,g in groups.items() if key=='all' or key=='nonfile' and k[0]!='files' or key=='file' and k[0]=='files' or key==k[0] or key=='loss' and k[0]!='files' and orig[(*k,'I')]['strict']=='0' and orig[(*k,'N')]['strict']=='1' or key=='control' and k[0]!='gsm8k' and orig[(*k,'N')]['strict']==orig[(*k,'I')]['strict']=='1']
 print(key,end=' ')
 for a in 'IJAN':
  rows=[g[a] for g in data if a in g]
  if rows:print(a,sum(d['strict'] for d in rows),len(rows),int(st.median(d['ms'] for d in rows)),end=' | ')
 print()
with open('paired-replay.csv','w') as f:
 w=csv.writer(f);w.writerow('suite id old_I old_N I J A N'.split())
 for k,g in sorted(groups.items()):
  w.writerow([*k,*[orig[(*k,a)]['strict'] for a in 'IN'],*[g[a]['strict'] if a in g else None for a in 'IJAN']])
