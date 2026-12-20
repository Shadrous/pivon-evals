from pathlib import Path
import json,csv,hashlib,sys
root=Path(sys.argv[1])
with open('historical.csv','w') as stream:
 w=csv.writer(stream);w.writerow(['file','hash','family','engine','model','records','recorded_passes','retrieval','grounding','wall_s'])
 for f in sorted(root.rglob('*.json')):
  d=json.load(f.open())
  k='chores' if 'chores' in d else 'memory' if 'retrieval_passed' in d else 'fixtures' if 'cases_file' in d else 'rescore' if 'd18' in d else 'runtime'
  r=d.get('cases',d.get('chores',[]))
  w.writerow([str(f.relative_to(root)),hashlib.sha256(f.read_bytes()).hexdigest(),k,d.get('engine'),Path(d.get('model') or '').name,len(r) if r else '',sum(x['passed'] for x in r) if r and all('passed' in x for x in r) else '',d.get('retrieval_passed'),d.get('grounding_passed'),d.get('wall_time_s')])
