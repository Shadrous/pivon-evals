import csv,sys,collections
for phase in sys.argv[1:]:
 groups=collections.defaultdict(list)
 for x in csv.DictReader(open(phase+'-attempts.csv')):
  if x['suite'] not in ('files','ordinary','override'):groups[x['model'],x['arm']].append(x)
 for k,g in sorted(groups.items()):
  print(k,len(g),sum(int(r['strict']) for r in g),sum(bool(r['ops']) for r in g),sum(int(r['expanded']) for r in g),collections.Counter(t for r in g for t in r['ops'].split(',') if t).most_common(3))
