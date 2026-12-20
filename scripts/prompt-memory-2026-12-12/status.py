import glob,json,collections,os,tarfile
for f in glob.glob('*.jsonl'):
 rows=[json.loads(x) for x in open(f) if x.endswith('}\n')]
 if not rows:continue
 if 'metrics' not in rows[0]:print(f,len(rows),[x['ms'] for x in rows if 'ms' in x]);continue
 print(f,len(rows),sum(bool(x['errors']) for x in rows),rows[-1]['id'],rows[-1]['arm'])
 if f=='q0.jsonl':print([(r['arm'],r['metrics'][0]['prompt_tokens'],len(r['metrics'][0]['tools_offered'])) for r in rows[:10] if r['metrics']])
with tarfile.open('/bundle.tmp','w:gz') as tar:
 for f in glob.glob('*.jsonl')+glob.glob('*.log'):
  if f.endswith('.jsonl') or os.stat(f).st_size<1000000:tar.add(f)
os.replace('/bundle.tmp','/ab-out.tgz')
