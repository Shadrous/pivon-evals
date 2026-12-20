import tarfile,json,collections
t=tarfile.open('proof.tgz')
rows=[json.loads(l) for n in t.getnames() if n.endswith('.jsonl') for l in t.extractfile(n) if l.endswith(b'\n')]
for ph in ('confirmL','confirmQ'):
 g=[r for r in rows if r['phase']==ph and r['arm']=='K' and r['id'].startswith('mmlu')]
 print(ph,collections.Counter((bool(r['denials']),r['status'],r['strict']) for r in g))
 print('invalid',collections.Counter((bool(r['denials']),r['requests'],r['usage'][-1]['completion_tokens']) for r in g if r['status']!='Answered'))
 print('first',collections.Counter(r['tools'][0] if r['tools'] else '-' for r in g))
 print('all',collections.Counter(x for r in g for x in r['tools']))
 print('find_skills,denial',collections.Counter(('find_skills' in r['tools'],bool(r['denials'])) for r in g))
