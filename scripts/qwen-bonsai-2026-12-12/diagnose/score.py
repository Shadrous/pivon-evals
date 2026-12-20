"""Post-hoc sensitivity only. The parser sees the task type and returned text, never the label."""
import re,csv,glob,tarfile,json,collections,sys
def extract(suite,case,text):
 s=text.strip().replace('**','').replace('`','').strip()
 if not s:return '', 'empty'
 if suite not in ('files','ordinary','override','gsm8k'):
  letters=re.findall(r'(?im)^(?:answer\s*:\s*)?\(?([A-Z])\)?(?:[.:)]\s|\s*$)',s)
  if len(set(x.upper() for x in letters))==1:return letters[0].upper(),'option'
  return s,'ambiguous'
 if suite=='files' and case.startswith('file0-'):
  codes=set(re.findall(r'(?<!\d)\d{5}(?!\d)',s))
  if len(codes)==1:return codes.pop(),'unique-code'
  return s,'ambiguous'
 num=r'[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
 final=re.fullmatch(r'(?:####\s*)?('+num+r')\.?',s.splitlines()[-1].strip())
 if final and len(set(re.findall(r'(?m)^('+num+r')$',s)))<=1:return final[1].replace(',',''),'standalone'
 eq=re.fullmatch(r'\d+\s*\+\s*\d+\s*=\s*('+num+r')',s)
 if eq:return eq[1],'equation'
 return s,'ambiguous'
def main(prefix):
 rows=[];summary=collections.defaultdict(list)
 for f in sorted(glob.glob('records*.tgz')):
  t=tarfile.open(f)
  for n in t.getnames():
   if not n.startswith(prefix) or not n.endswith('.jsonl'):continue
   for line in t.extractfile(n):
    if not line.endswith(b'\n'):continue
    d=json.loads(line);k,i=d['suite'],d['id'];a=d['arm']
    pred,rule=extract(k,i,d['answer'])
    hit=int(pred==d['gold'])
    rows.append([d['model'],k,i,a,d['status'],d['strict'],hit,rule,pred,d['gold']])
    for group in ('all',k):
     summary[d['model'],a,group].append([d['strict'],hit,rule=='empty',d['ms'],len(d['usage'])])
 with open(prefix+'-sensitivity.csv','w') as f:
  w=csv.writer(f);w.writerow('model suite id arm status strict extracted rule prediction gold'.split());w.writerows(sorted(rows))
 for key,vals in sorted(summary.items()):
  if key[2]=='all':print(*key,len(vals),list(map(sum,zip(*vals))))
if __name__=='__main__':main(sys.argv[1])
