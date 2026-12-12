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
def run(task,port,on,memo,clear=False):
 id,q,ans=task
 with tempfile.TemporaryDirectory() as root:
  if memo:Path(root,"memo.txt").write_text(memo)
  env=Restricted(cwd=root);env.commands=[]
  model=LitellmModel(model_name="openai/benchmark",cost_tracking="ignore_errors",model_kwargs=dict(api_base=f"http://127.0.0.1:{port}/v1",api_key="unused",max_tokens=4096,extra_body=dict(chat_template_kwargs=dict(enable_thinking=on,thinking_level=2),**(dict(thinking_budget_tokens=2048,reasoning_budget_message="\n\nI am out of thinking time, so I will answer now with what I have worked out.\n") if on else {})),timeout=900,num_retries=0))
  template="""{{task}}

Submit using the bash tool. Use echo to print COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT alone on the first line, then echo the requested final answer alone on the second line in the same command. Only echo and read-only ls or cat memo.txt are available.""" if clear else """{{task}}

Use the bash tool to submit your final answer. Run exactly this command replacing ANSWER with your answer:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT; echo ANSWER
The first line of output ends the task. Only echo and read-only ls or cat memo.txt are available."""
  a=DefaultAgent(model,env,system_template="You are a helpful assistant that can interact with a computer.",instance_template=template,step_limit=8,cost_limit=0,wall_time_limit_seconds=0)
  start=time.monotonic()
  try:r=a.run(task=q)
  except Exception as e:r=dict(exit_status=type(e).__name__,submission="")
  usage=[m['extra']['response'].get('usage') for m in a.messages if 'response' in m.get('extra',{})]
  return dict(answer=r.get('submission','').strip(),status=r.get('exit_status'),usage=usage,tools=env.commands,requests=a.n_calls)
