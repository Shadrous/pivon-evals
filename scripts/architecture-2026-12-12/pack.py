from pathlib import Path
import tarfile,subprocess
with tarfile.open('source.tar.gz','w:gz') as tar:
 for f in subprocess.check_output(['git','ls-files','rust/Cargo.toml','rust/config','rust/crates/core','rust/crates/api','rust/crates/daemon','rust/crates/tools','rust/crates/mcp-client','rust/crates/memory'],text=True).splitlines():
  if f.endswith(('.toml','.rs','.json')): tar.add(f,'pivon/'+f)
 for f in ['Cargo.toml','Cargo.lock','src/bin/m3_recall_eval.rs','src/bin/chore_bench.rs','suites/chores/chores.toml','suites/chores/unseen_release_chores.toml']:
  tar.add('../pivon-evals/'+f,'pivon-evals/'+f)
