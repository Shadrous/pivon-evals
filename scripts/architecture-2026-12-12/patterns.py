import csv,collections
ds=list(csv.DictReader(open('diagnostics.csv')))
def key(r):return tuple(r[k] for k in ('phase','id','arm','worker'))
a={key(r):r for r in csv.DictReader(open('attempts.csv'))}
assert len(ds)==len(a)
for phase in ('confirmQ','confirmL','devSpeedL','devSpeedQ','devLastL','devLastQ'):
 for arm in 'KOPR':
  rs=[r for r in ds if r['phase']==phase and r['arm']==arm and r['id'].startswith('mmlu')]
  if not rs:continue
  def show(v):return (sum(int(a[key(r)]['strict']) for r in v),len(v))
  print(phase,arm,'mmlu correct/total',show(rs),'any operation',show([r for r in rs if r['events']]),'read_file',show([r for r in rs if 'read_file' in r['events']]),'knowledge_search',show([r for r in rs if 'knowledge_search' in r['events']]),'no operation',show([r for r in rs if not r['events']]),'invalid',sum(a[key(r)]['status']=='No valid action submitted' for r in rs))
