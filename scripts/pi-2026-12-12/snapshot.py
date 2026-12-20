import glob,json,os,tarfile
with tarfile.open('/next.tmp','w:gz') as t:
 for f in glob.glob('*.jsonl')+glob.glob('*.log'):
  if f.endswith('.jsonl') or os.stat(f).st_size<200000:t.add(f)
os.replace('/next.tmp','/proof.tgz')
