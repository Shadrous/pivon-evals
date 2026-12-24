"""Score public benchmark reports: grade.py <data dir> <report.json>...

HotpotQA and DROP: the answer holds the reference answer (the harness checks).
BFCL: like its AST check, exactly the expected call with allowed values;
irrelevance passes when none of the offered functions is called.
IFEval: strict prompt accuracy from the official code in <data dir>/ife,
which needs absl-py, langdetect, nltk and immutabledict.
"""
import json, os, sys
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
def bfcl(row):
    native = {'search', 'read_file', 'write_file', 'memory', 'compute', 'shell_exec', 'list_dir', 'schedule_task', 'list_scheduled_tasks', 'cancel_scheduled_task', 'knowledge_search', 'ripgrep_search', 'recall_history', 'read_result', 'page_reader'}
    calls = [(c['tool'], c['arguments']) for c in row['executed_calls'] if c['tool'] not in native]
    unique = [c for i, c in enumerate(calls) if c not in calls[:i]]
    if row['id'] not in answers: return not unique
    expected = [(n.replace('.', '_'), a) for e in answers[row['id']] for n, a in e.items()]
    return len(unique) == len(expected) and all(any(n == name and all(k in want and same(v, want[k]) for k, v in args.items()) and all(k in args or '' in v for k, v in want.items()) for n, args in unique) for name, want in expected)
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
    check = bfcl if 'bfcl' in name else ifeval() if 'ifeval' in name else lambda row: not any(v is False for k, v in row['checks'].items() if k.startswith('answer'))
    results = {}
    for row in rows: results.setdefault(row['id'], []).append(bool(check(row)))
    passed = sum(sum(v) for v in results.values()); total = sum(map(len, results.values()))
    groups = {}
    for row, ok in ((r, bool(check(r))) for r in rows): groups.setdefault(row['category'], []).append(ok)
    print(name, f'{passed}/{total}', {k: f'{sum(v)}/{len(v)}' for k, v in groups.items()})
    json.dump({k: v for k, v in results.items()}, open(path.replace('.json', '.graded'), 'w'))
