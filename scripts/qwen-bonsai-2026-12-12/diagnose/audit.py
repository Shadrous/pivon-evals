exec(open('paired.py').read().split("with open('discordance")[0])
import re
def attrs(d):
 gold=d['gold']
 def simple(s):
  pattern=r"""^\s*(?:bash|sh)\s+-c\s+(['"])(.*)\1\s*$"""
  m=re.fullmatch(pattern,s.strip(),re.S)
  if not m:return False
  cmd=m[2].replace('"','').replace("'","")
  return bool(re.fullmatch(r'echo\s+COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT\s*(?:;|&&|\n)\s*echo\s+'+re.escape(gold)+r'\s*;?',cmd))
 return [int(any(simple(s) for s in d['tools'])), int(any(s.startswith(('bash ','sh ')) for s in d['tools'])), int(any('COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT' in s and gold in s.split('COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT')[-1] for s in d['tools']))]
with open('empties.csv','w') as f:
 w=csv.writer(f);w.writerow('model suite id arm status pivon_strict simple_wrapped_correct any_wrapper loose_match commands'.split())
 for m in ['Qwen','LFM']:
  for a,b in [('N','I'),('M','F')]:
   results=[]
   for (model,k,i),g in db.items():
    if model!=m or g[a]['answer'].strip():continue
    r=attrs(g[a]);results.append([g[b]['strict']]+r)
    w.writerow([m,k,i,a,g[a]['status'],*results[-1],json.dumps(g[a]['tools'])])
   print(m,a,len(results),list(map(sum,zip(*results))))
