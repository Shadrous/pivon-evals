import subprocess,tarfile,hashlib
from pathlib import Path
out=Path(__file__).parent
names=['rust/Cargo.toml','rust/Cargo.lock','rust/config']+['rust/crates/'+c for c in ['xtask','core','tools','api','memory','mcp-client','daemon']]
with tarfile.open(out/'source.tgz','w:gz') as t,open(out/'source.sha256','w') as f:
 for path in sorted(set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard',*names],text=True).splitlines())):
  if path.endswith(('.rs','.toml','.lock','.json')) and Path(path).is_file():
   t.add(path)
   print(hashlib.sha256(Path(path).read_bytes()).hexdigest(),path,file=f)
 f.flush()
 t.add(out/'source.sha256','source.sha256')
