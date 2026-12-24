"""Write public benchmark samples as eval suites: prepare.py <data dir> <out dir>.

The data dir holds the files download.sh fetches. Samples are fixed by a seed.
HotpotQA: the ten paragraphs of each question are the documents `search` finds.
DROP: the passage is a file the model has to read.
BFCL: the functions are offered as external tools next to Pivon's own.
IFEval: the prompt as it is; grade.py runs the official checks.
"""
import json, random, re, sys
data, out = sys.argv[1:]
q = lambda s: json.dumps(s, ensure_ascii=False).replace('\x7f', '\\u007F')
def write(name, cases): open(f'{out}/{name}.toml', 'w').write('\n'.join(cases))
def lines(name): return [json.loads(l) for l in open(f'{data}/{name}') if l.strip()]
def case(id, category, prompt, extra=''): return f'[[case]]\nid = {q(id)}\ncategory = {q(category)}\nprompt = {q(prompt)}\n{extra}'
R = random.Random(20261225)

rows = [r for r in json.load(open(f'{data}/hotpot.json')) if r['answer'].lower() not in ('yes', 'no')]
write('hotpotqa', [case(r['id'], r['type'],
    f"Use web search to answer this question: {r['question']}",
    'expect_tools = ["search"]\nanswer_any = [' + q(r['answer']) + ']\n' + 'corpus = [\n' + ''.join(
        f"  {{ title = {q(t)}, text = {q(' '.join(x.strip() for x in s))} }},\n"
        for t, s in zip(r['context']['title'], r['context']['sentences'])) + ']\n')
    for r in R.sample(rows, 100)])

rows = [r for r in json.load(open(f'{data}/drop.json')) if r['answers_spans']['spans']]
picked = []
for r in R.sample(rows, len(rows)):
    spans = list(dict.fromkeys(r['answers_spans']['spans']))
    if len(spans) == 1 and r['section_id'] not in {p['section_id'] for p, _ in picked}: picked.append((r, spans[0]))
    if len(picked) == 100: break
write('drop', [case(r['query_id'], 'number' if re.fullmatch(r'[\d.]+', a) else 'span',
    f"Read passage.txt and answer: {r['question']}",
    'expect_tools = ["read_file"]\n' + ('answer_number_forms' if re.fullmatch(r'[\d.]+', a) else 'answer_any') + f' = [{q(a)}]\n'
    + f"[case.tools.read_file]\noutputs = [{q(r['passage'].strip())}]\n") for r, a in picked])

def schema(p):
    kinds = {'dict': 'object', 'float': 'number', 'tuple': 'array', 'any': 'string'}
    p = {k: v for k, v in p.items() if k in ('type', 'description', 'properties', 'required', 'items', 'enum', 'default')}
    if 'type' in p: p['type'] = kinds.get(p['type'], p['type'])
    if 'properties' in p: p['properties'] = {k: schema(v) for k, v in p['properties'].items()}
    if isinstance(p.get('items'), dict): p['items'] = schema(p['items'])
    return p
cases = []
for name, n in (('BFCL_v3_live_multiple', 60), ('BFCL_v3_multiple', 30), ('BFCL_v3_irrelevance', 30)):
    rows = [r for r in lines(name + '.json') if len(r['question'][0]) == 1 and len(r['function']) <= 12]
    for r in R.sample(rows, n):
        tools = ''.join(f"[[case.external_tools]]\nname = {q(f['name'].replace('.', '_'))}\ndescription = {q(f['description'])}\nparameters = {q(json.dumps(schema(f['parameters']), ensure_ascii=False))}\noutputs = [\"Done.\"]\n" for f in r['function'])
        cases.append(case(r['id'], name, r['question'][0][0]['content'], tools))
write('bfcl', cases)

write('ifeval', [case(f"ifeval-{r['key']}", 'instructions', r['prompt']) for r in R.sample(lines('ifeval.jsonl'), 100)])
