import time,glob,tarfile,os
while True:
 with tarfile.open('/pending.tgz','w:gz') as t:
  for f in glob.glob('*.jsonl')+glob.glob('*.log'):
   if f.endswith('.jsonl') or os.stat(f).st_size<400000:t.add(f)
 os.replace('/pending.tgz','/records.tgz')
 time.sleep(15)
