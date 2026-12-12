import csv,collections,statistics as st,sys
for phase in sys.argv[1:]:
 a=collections.defaultdict(list)
 for r in csv.DictReader(open(phase+'-requests.csv')):
  if r['call']=='1' and r['arm'] not in 'MN':a[r['model'],r['arm']].append([float(r[k] or -1) for k in ['start','first_delta','cached','uncached','prefill','decode','elapsed']])
 for k,v in sorted(a.items()):print(k,len(v),[round(st.median(x)) for x in zip(*v)])
