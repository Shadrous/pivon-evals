import tarfile,glob,statistics as s,json,collections,sys
D=collections.defaultdict(list)
for f in glob.glob(sys.argv[1]+'/records*.tgz'):
 t=tarfile.open(f)
 for n in t.getnames():
  if not n.endswith('.jsonl'):continue
  for line in t.extractfile(n):
   d=json.loads(line);u=d['usage'];a=d['arm']
   if a=='M' or not u:continue
   if d['model']=='LFM' and d['suite']=='files' and not d['strict']:print(a,d['id'],d['gold'],repr(d['answer'][:100]),d['tools'][:5])
   D[d['model'],a].append([d['ms'],u[0]['cached_tokens'],u[0]['prompt_ms'],sum(m['predicted_ms'] or 0 for m in u),d['ms']-sum(m['elapsed_ms'] for m in u)])
for k,v in sorted(D.items()):print(k,len(v),[round(s.median(x)) for x in zip(*v)])
