from tasks import *
import time,sys,tempfile,re,concurrent.futures,os
from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.local import LocalEnvironment
from minisweagent.models.litellm_model import LitellmModel
class Restricted(LocalEnvironment):
 def execute(self,action,**kwargs):
  cmd=action.get("command","").strip()
  self.commands.append(cmd)
  if re.fullmatch(r"""(?:echo|printf) [-_A-Za-z0-9 .,:'+%"\\]+(?:(?:;|&&|\n) *(?:echo|printf) [-_A-Za-z0-9 .,:'+"\\]+)?""",cmd) and '%' not in cmd:
   return super().execute(action,**kwargs)
  if re.fullmatch(r"echo [a-zA-Z0-9_ .,+:-]+(?:[;\n] *echo [a-zA-Z0-9_ .,+:-]+)?",cmd):
   return super().execute(action,**kwargs)
  if cmd in ('ls','ls -la','cat memo.txt','cat ./memo.txt'):return super().execute(action,**kwargs)
  return dict(output="Restricted benchmark. Use echo for submission, cat memo.txt for files.",returncode=1,exception_info="")
def run(task):
 id,q,ans=task
 with tempfile.TemporaryDirectory() as root:
  env=Restricted(cwd=root);env.commands=[]
  model=LitellmModel(model_name="openai/benchmark",cost_tracking="ignore_errors",model_kwargs=dict(api_base="http://127.0.0.1:18102/v1",api_key="unused",max_tokens=4096,extra_body=dict(chat_template_kwargs=dict(enable_thinking=False)),timeout=900,num_retries=0))
  a=DefaultAgent(model,env,system_template="You are a helpful assistant that can interact with a computer.",instance_template="""{{task}}

Use the bash tool to submit your final answer. Run exactly this command replacing ANSWER with your answer:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT; echo ANSWER
The first line of output ends the task. Only echo and read-only ls or cat memo.txt are available.""",step_limit=8,cost_limit=0,wall_time_limit_seconds=0)
  start=time.monotonic()
  try:r=a.run(task=q)
  except Exception as e:r=dict(exit_status=type(e).__name__,submission="")
  usage=[m['extra']['response'].get('usage') for m in a.messages if 'response' in m.get('extra',{})]
  direct=[m['extra']['response']['choices'][0]['message'].get('content') for m in a.messages if 'response' in m.get('extra',{})]
  record(id,q,ans,direct=[v.strip() for v in direct if v and re.fullmatch(r'[A-Z]|-?[0-9.,]+',v.strip())],answer=r.get('submission','').strip(),status=r.get('exit_status'),ms=round(1000*(time.monotonic()-start)),usage=usage,calls=a.n_calls,commands=env.commands)
with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("SLOTS","3"))) as pool:list(pool.map(run,cases()))
