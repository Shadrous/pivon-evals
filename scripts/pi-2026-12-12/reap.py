from pathlib import Path
import os,time,signal
for _ in range(1200):
 for p in Path('/proc').glob('[0-9]*'):
  try:
   if (p/'exe').resolve()!=Path('/content/lib/llama-b12387/llama-server'):continue
   if (p/'stat').read_text().split()[3]!='1':continue
   args=(p/'cmdline').read_bytes().split(b'\0')
   if not any(str(i).encode() in args for i in [19200,19201,19202,19400,19401,19402]):continue
   print('stopping detached experiment server',p.name,flush=True)
   os.kill(int(p.name),signal.SIGTERM)
  except (FileNotFoundError,ProcessLookupError):pass
 time.sleep(10)
