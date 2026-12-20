# Only bootstrap / launch. Guard both remote entry points before repeating a lost connection.
import subprocess,time,sys
args=sys.argv[1:]
for attempt in range(3):
 try:
  if subprocess.run(['colab',*args],timeout=90).returncode==0:sys.exit(0)
 except subprocess.TimeoutExpired:print('Transport timeout',args,flush=True)
 time.sleep(8)
 if args[0]=='new':
  state=subprocess.check_output(['colab','sessions'],stderr=subprocess.STDOUT,timeout=35,text=True)
  if '[pivon-bonsai]' in state and 'Hardware: A100' in state:sys.exit(0)
  if 'No active sessions' not in state:break
sys.exit(1)
