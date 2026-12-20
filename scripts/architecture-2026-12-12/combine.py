import tarfile
from pathlib import Path
with tarfile.open('merge.tmp','w:gz') as out:
 names=set()
 for f in ['first.tgz','second.tgz','third.tgz','fourth.tgz','fifth.tgz']:
  with tarfile.open(f) as t:
   for m in t:
    if m.name in names:continue
    names.add(m.name);out.addfile(m,t.extractfile(m))
Path('merge.tmp').replace('proof.tgz')
