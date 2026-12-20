import csv
rows=list(csv.DictReader(open("summary.csv")))
d={(x["model"],x["suite"],x["arm"]):x for x in rows}
labels=dict(arc="ARC-Challenge",easy="ARC-Easy",boolq="BoolQ",commonsense="CommonsenseQA",copa="COPA",files="Memo files",gsm8k="GSM8K",hellaswag="HellaSwag",mmlu="MMLU",openbook="OpenBookQA",rte="RTE",sciq="SciQ",truthful="TruthfulQA MC1",winogrande="WinoGrande")
with open("table.md","w") as f:
 def line(*xs): print("| "+" | ".join(map(str,xs))+" |",file=f)
 line("Model","Condition","Exact /166","Accuracy","Median time","Median first input","All input","Decoded","Requests")
 line("---","---",*[ "---:" ]*7)
 for m in ['LFM','Qwen']:
  for a in 'BPM':
   r=d[m,"all",a]
   line(m,a,r["passed"],f"{100*int(r['passed'])/166:.1f}%",f"{float(r['ms'])/1000:.2f} s",f"{float(r['first']):,g}",*[f"{int(r[x]):,}" for x in ("input","decoded","requests")])
 print("\n## Correct answers by suite\n",file=f)
 line("Suite","N","LFM B","LFM P","LFM M","Qwen B","Qwen P","Qwen M")
 line("---",*["---:"]*7)
 for s,label in sorted(labels.items(),key=lambda v:v[1]):
  line(label,d['LFM',s,'B']['n'],*[d[m,s,a]["passed"] for m in ['LFM','Qwen'] for a in 'BPM'])
