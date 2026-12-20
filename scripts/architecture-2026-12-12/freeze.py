import glob,json,sys,hashlib
from collections import defaultdict
phase=sys.argv[1]
groups=defaultdict(dict)
for f in sorted(glob.glob(phase+'?.jsonl')):
 for line in open(f):
  d=json.loads(line)
  assert d['phase']==phase and d['mode']=='off' and d['usage']
  assert d['id'] not in groups[d['arm']]
  groups[d['arm']][d['id']]=d
assert set(groups)==set('ABEKL' if phase=='devQ' else 'ABEJKL')
ranks={}
for a,byid in groups.items():
 assert len(byid)==18
 for k,d in byid.items():
  assert all(d[x]==groups['A'][k][x] for x in ('sha','memo','gold','worker'))
  assert d['strict']==int(d['answer'].strip()==d['gold'])
 ranks[a]=(-sum(d['strict'] for d in byid.values()),-sum(d['strict'] for k,d in byid.items() if k.startswith('file')),sum(u['completion_tokens'] for d in byid.values() for u in d['usage']),a)
chosen=''.join(min(ranks[a] for a in groups if a in subset)[-1] for subset in ('ABKL','EJ'))
print(phase,ranks,chosen,file=sys.stderr,flush=True)
print(chosen)
