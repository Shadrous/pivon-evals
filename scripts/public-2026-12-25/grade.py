"""Score public benchmark reports: grade.py <data dir> <report.json>...

HotpotQA and DROP: the answer holds the reference answer (the harness checks).
DROP numbers also count as words or with thousands commas ("four", "1,483").
BFCL: like its AST check, exactly the expected call with allowed values;
irrelevance passes when none of the offered functions is called. `first call`
scores only the first offered function called, since the stub reply "Done."
makes models retry.
IFEval: strict prompt accuracy from the official code in <data dir>/ife,
which needs absl-py, langdetect, nltk (with punkt_tab) and immutabledict.
"""
import json, os, re, sys
data, reports = sys.argv[1], sys.argv[2:]
def lines(name): return [json.loads(l) for l in open(f'{data}/{name}') if l.strip()]
answers = {r['id']: r['ground_truth'] for n in ('live_multiple', 'multiple') for r in lines(f'ans_BFCL_v3_{n}.json')}

def same(value, allowed):
    def norm(v):
        if isinstance(v, str): return ''.join(c for c in v.lower() if c not in " ,./-_*^'\"")
        if isinstance(v, bool) or v is None: return v
        if isinstance(v, (int, float)): return float(v)
        if isinstance(v, list): return [norm(x) for x in v]
        return v
    for a in allowed:
        if isinstance(value, dict) and isinstance(a, dict):
            if all(k in a and same(v, a[k]) for k, v in value.items()) and all(k in value or '' in v for k, v in a.items()): return True
        elif isinstance(value, list) and isinstance(a, list) and value and isinstance(value[0], dict):
            if len(value) == len(a) and all(same(x, [y]) for x, y in zip(value, a)): return True
        elif norm(value) == norm(a): return True
    return False
def bfcl(row, first=False):
    native = {'search', 'read_file', 'write_file', 'memory', 'compute', 'shell_exec', 'list_dir', 'schedule_task', 'list_scheduled_tasks', 'cancel_scheduled_task', 'knowledge_search', 'ripgrep_search', 'recall_history', 'read_result', 'page_reader', 'find_skills', 'read_skills'}
    calls = [(c['tool'], c['arguments']) for c in row['executed_calls'] if c['tool'] not in native][:1 if first else None]
    unique = [c for i, c in enumerate(calls) if c not in calls[:i]]
    if row['id'] not in answers: return not unique
    expected = [(n.replace('.', '_'), a) for e in answers[row['id']] for n, a in e.items()]
    return len(unique) == len(expected) and all(any(n == name and all(k in want and same(v, want[k]) for k, v in args.items()) and all(k in args or '' in v for k, v in want.items()) for n, args in unique) for name, want in expected)
WORDS = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
def contains(row): return not any(v is False for k, v in row['checks'].items() if k.startswith('answer'))
def drop():
    gold = {r['query_id']: r['answers_spans']['spans'][0] for r in json.load(open(f'{data}/drop.json')) if r['answers_spans']['spans']}
    def check(row):
        if contains(row) or row['category'] != 'number': return contains(row)
        text = re.sub(r'(?<=\d),(?=\d{3})', '', (row['answer'] or '').lower())
        found = {float(n) for n in re.findall(r'\d+(?:\.\d+)?', text)} | {float(i) for i, w in enumerate(WORDS) if re.search(rf'\b{w}\b', text)}
        return float(gold[row['id']]) in found
    return check
def ifeval():
    sys.path.insert(0, data)
    import types
    package = types.ModuleType('instruction_following_eval'); package.__path__ = [f'{data}/ife']; sys.modules['instruction_following_eval'] = package
    from instruction_following_eval import evaluation_lib as lib
    prompts = {f"ifeval-{r['key']}": r for r in lines('ifeval.jsonl')}
    def check(row):
        r = prompts[row['id']]
        example = lib.InputExample(key=r['key'], instruction_id_list=r['instruction_id_list'], prompt=r['prompt'], kwargs=[{k: v for k, v in kw.items() if v is not None} for kw in r['kwargs']])
        return lib.test_instruction_following_strict(example, {r['prompt']: row['answer'] or ''}).follow_all_instructions
    return check
for path in reports:
    rows = json.load(open(path))['cases']; name = os.path.basename(path)
    check = bfcl if 'bfcl' in name else ifeval() if 'ifeval' in name else drop() if 'drop' in name else contains
    results = {}
    for row in rows: results.setdefault(row['id'], []).append(bool(check(row)))
    passed = sum(sum(v) for v in results.values()); total = sum(map(len, results.values()))
    groups = {}
    for row, ok in ((r, bool(check(r))) for r in rows): groups.setdefault(row['category'], []).append(ok)
    print(name, f'{passed}/{total}', {k: f'{sum(v)}/{len(v)}' for k, v in groups.items()})
    if 'bfcl' in name:
        calls = [r for r in rows if r['id'] in answers]
        print('  first call', f'{sum(bfcl(r, True) for r in calls)}/{len(calls)}')
    json.dump({k: v for k, v in results.items()}, open(path.replace('.json', '.graded'), 'w'))
