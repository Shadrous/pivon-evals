import csv,json,collections
from pathlib import Path
data=collections.defaultdict(dict)
for d in csv.DictReader(open('../pivon-next/wide-attempts.csv')):
 if d['model']=='Qwen':data[d['suite'],d['id']][d['arm']]=d
keys=[k for k,g in data.items() if g['I']['strict']!=g['N']['strict'] or k[0]=='gsm8k']
controls=sorted([k for k,g in data.items() if all(g[a]['strict']=='1' for a in 'IN') and k[0] not in ['files','ordinary','override','gsm8k']],key=lambda k:data[k]['I']['sha'])[:10]
keys+=controls
print(len(keys),len(controls))
Path('replay.json').write_text(json.dumps(keys))
for k,g in data.items():
 if g['I']['strict']!=g['N']['strict']:print(*k,g['I']['strict'],g['I']['ops'][:42],g['I']['decoded'],g['N']['decoded'])
