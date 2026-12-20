import csv,json,tarfile,glob,collections,statistics
rows=list(csv.DictReader(open('paired-replay.csv')))
for k in ['I','N']:
 print(k,collections.Counter((x['old_'+k],x[k]) for x in rows))
for a in 'IJAN':
 d=[r for r in csv.DictReader(open('replay-sensitivity.csv')) if r['arm']==a]
 print(a,[(s,len(q),sum(int(x['strict']) for x in q),sum(int(x['extracted']) for x in q)) for s,q in [('public',[x for x in d if x['suite']!='files']),('files',[x for x in d if x['suite']=='files'])]])
