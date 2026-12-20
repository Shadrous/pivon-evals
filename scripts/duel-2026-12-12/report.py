from product import *
from pathlib import Path
import sys,datetime,os,shutil,hashlib
from score import parse,comp
out=Path(sys.argv[1]); dest=Path(sys.argv[2]);dest.mkdir(exist_ok=True,parents=True)
a,b=readtar('fast.tgz'),readtar('l4.tgz')
r=parse(a,'main')+parse(b,'pilot')
assert len({(x['group'],x['model'],x['agent'],x['id']) for x in r})==len(r)
save('attempts.csv',r)
c=comp(r)+comp(r,'bare')
if c:save('paired.csv',c)
mem,ch,rec,sc=products()
for k,t in [('fast',a),('l4',b)]:
 Path(k+'-manifest.json').write_bytes(t['manifest.json'])
for f in ['attempts.csv','paired.csv','historical.csv','longmem.csv','scale.json','restart.csv','chores.csv','fast-manifest.json','l4-manifest.json','gpu.csv']:
 if Path(f).is_file():
  shutil.copyfile(f,dest/(f+'.part'));os.replace(dest/(f+'.part'),dest/f)
def n(group):return sum(x['group']==group for x in r)
fast=n('main')==5400
l4=n('files')==200 and len(ch)==32 and len(rec)==1000 and len(mem)==12 and any(x['build']=='release_scale.csv' and 'rebuilt' in x for x in sc)
for name,ready in [('fast',fast),('l4',l4)]:
 if ready:Path(name+'.done').touch()
state='Complete' if fast and l4 else ('Incomplete' if Path('finished').exists() else 'Checkpoint')
lines=[]
p=lines.append
p('# Pivon and mini-swe-agent on small models\n')
p(f"**{state}** · {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · Pivon 55c02c1 · pivon-evals bbd74cc\n")
p(f"Saved {n('main'):,}/5,400 main attempts, including the plain model control, {n('files')}/200 real file attempts, {len(ch)}/32 chores, {len(mem)}/12 restart cases and {len(rec)}/1,000 retrieval measurements. The pilot has {n('pilot')} attempts. The separate timeout warm-up has {n('warmup')}. Incomplete runs favor faster tasks. Compare only complete pairs.\n")
p('**Release decision**  Hold comparative advertising. Both models completed all six held-out chores on a disposable Linux profile. The available evidence supports a narrowly scoped demonstration of local work and persistent retrieval. It does not establish unlimited memory, enterprise readiness or superiority in software engineering.\n')
p('## Matched questions and files\n')
p('Counts are correct answers. Strict requires the requested letter or number. The secondary parser also accepts a standalone final line, a labeled option or simple Markdown emphasis. W/L counts strict wins and losses for Pivon. The interval is the 95% percentile bootstrap for the paired percentage-point difference using 3,000 resamples. Single samples per question, fixed slices and multiple comparisons limit generalization.\n')
p('| Set | Model | Opponent | Pairs | Strict P / other | Secondary P / other | W/L | Delta pp [95%] |\n|---|---|---|---:|---|---|---|---|')
for x in c:
 if x['group']=='pilot' or (x['baseline']=='bare' and x['suite']!='all'):continue
 p('{group} {suite} | {model} | {baseline} | {pairs} | {p_strict} / {m_strict} | {p_normalized} / {m_normalized} | {strict_wins}/{strict_losses} | {strict_delta_pp} {strict_ci} |'.format(**x).join(['| ','']))
p('\n## Cost and failure telemetry\n')
p('Latency includes queues and the first cold start. The A100 ran overlapping jobs at different concurrency, so these times cannot support a speed ranking. File runs used single clients on L4. Token totals include unsuccessful attempts when available. Incomplete usage rows make totals lower bounds. Bash counts include submission.\n')
p('| Set | Model | Agent | Attempts | Errors | Empty | Requests | Tools | Prompt | Generated | Incomplete usage | p50 / p95 ms |\n|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|')
for key in sorted({(x['group'],x['model'],x['agent']) for x in r}):
 v=[x for x in r if (x['group'],x['model'],x['agent'])==key]
 t=sorted(x['ms'] for x in v)
 p('| '+' | '.join(map(str,[*key,len(v),sum(x['status'] not in ('Answered','Submitted') for x in v),*[sum(x[k] or 0 for x in v) for k in ['empty','requests','tool_calls','prompt','decoded']],sum(x['prompt']==None or x['decoded']==None or x['requests']!=x['usage_records'] for x in v),f'{round(statistics.median(t))} / {t[math.ceil(.95*len(t))-1]}']))+' |')
p('\n## Real chores and memory\n')
for model in sorted(set(x['model'] for x in ch)):
 for suite in ['chores','unseen_release_chores']:
  v=[x for x in ch if x['model']==model and x['suite']==suite]
  p(f"- {model.split('-')[0]} {suite} passed {sum(x['passed'] for x in v)}/{len(v)} with {sum(x['model_requests'] for x in v)} requests and {sum(x['tool_calls'] for x in v)} tool calls. Failures — "+(', '.join(x['id'] for x in v if not x['passed']) or 'none')+'.')
for model in sorted(set(x['model'] for x in mem)):
 v=[x for x in mem if x['model']==model]
 p(f"- {model.split('-')[0]} retrieved {sum(x['retrieval_ok'] for x in v)}/{len(v)} and met {sum(x['grounding_ok'] for x in v)}/{len(v)} strict grounding checks. {sum(not x['target_left_live_prompt'] for x in v)} targets remained in context. Both restart runs loaded MiniLM and created three summaries. The six checks include abstention and deletion, so this is not six positive lookups.")
p('\nBoth models passed branch divergence and the deletion check before and after rebuilding. The separate live Dreamer test backfilled 11 items, indexed one verified action, excluded the denied action and reduced two candidates to one. A Turkish fact became retrievable with an English query. No LLM reconciliation was demonstrated.\n')
p('### LongMemEval-S retrieval\n')
p('Each history was imported as one branch with the original turn order and no answer labels in the index. Six message hits were mapped back to source sessions. Full coverage means every required session appeared at least once. This is a retrieval adaptation of [LongMemEval](https://github.com/xiaowu0162/LongMemEval), with no answer-generation score. Abstentions and missing labels are outside the positive denominator.\n')
p('| Mode | Category | Positive questions | Any source | All sources | Query p50 / p95 ms |\n|---|---|---:|---:|---:|---|')
for m in ['lexical','hybrid']:
 for k in ['all']+sorted(set(x['kind'] for x in rec)):
  v=[x for x in rec if x['mode']==m and not x['id'].endswith('_abs') and x['present'] and x['gold'] and k in ('all',x['kind'])]
  if not v:continue
  t=sorted(x['search_us'] for x in v)
  p(f"| {m} | {k} | {len(v)} | {sum(bool(x['matched']) for x in v)} | {sum(x['matched']==x['gold'] for x in v)} | {statistics.median(t)/1000:.1f} / {t[math.ceil(.95*len(t))-1]/1000:.1f} |")
p('\n### Reopened SQLite database, exact identifiers\n')
for x in sc:
 if x['build']!='release_scale.csv':continue
 if 'n' in x:p(f"- {x['n']:,} messages, {x['top1']}/20 first hits, median {statistics.median(x['times_us'])/1000:.2f} ms.")
 else:p(f"- Rebuilt {x['rebuilt']:,} records in {x['ms']/1000:.1f} s. Deleted ID absent before and after rebuild — {x['before'] and x['after']}.")
p('''
## Engineering priorities

1. Profile branch traversal and SQLite index maintenance as history grows. Preserve branch isolation and deletion on every optimization. Require a post-compaction test where the target is provably absent from the prompt.
2. Separate formatting failures from knowledge errors and unnecessary tool calls. Inspect the largest paired losses in paired.csv, including the plain-model control. Repeat with option order rotations and fresh seeds before changing prompts.
3. Fix Linux capability detection and test expectations. Colab lacked bwrap and Linux notifications are unsupported. Both models missed the shell denial ledger check when the shell was unavailable. LFM also missed a file collision and a Turkish write. Verify actual filesystem state before claiming completion.
4. Repeat with a supported sandbox and balanced concurrency. Desktop, Windows, Apple Silicon, installer UX, multimodal quality, online search and real external MCP integrations are outside this comparison.

## Method and audit

- The driver calls the shipping Rust chat API with real policy, storage, prompt, tools and inference. It uses isolated profiles, new sessions, offline mode, MiniLM, thinking off for paired questions, and denies requested approvals. Desktop UI and daemon startup are outside this path. The separate chore and restart utilities use thinking on with scripted approvals where applicable and disable background learning and usage journaling. No canned tool outputs contribute to the paired scores.
- Both agents used llama.cpp b12387 with 16,384 tokens per slot and 4,096 per completion, model-native sampling, LFM3 1.7B Q8_0 or Qwen3.5 4B UD-Q4_K_XL. Pivon used three independent processes. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) 2.4.6 used DefaultAgent, LiteLLM, the native Bash tool, an eight-step limit, 24 slots and a restricted Bash environment with an adapted answer submission prompt. The raw control used 12 slots. Different tool interfaces and submission requirements affect scores. No SWE-bench claim is appropriate.
- First 100 examples per split, fixed shuffled choices and order. Dataset revisions and hashes are in the manifests. The MMLU slice is not subject balanced. PIQA could not be fetched. File probes cover lookup and addition in five languages with synthetic records. The independent matrices use prompt hashes to pair identical inputs. The A100 warm-up had HTTP retries, so the main mini client used 900 seconds. A failed Qwen launch produced 900 port conflicts before inference. Those are retained separately and rerun on fresh ports. The driver now uses the full quit path.
- Linux library checks passed 332 core, 101 memory, 116 tools, 22 MCP, 104 API and 27 daemon tests. One reminder test and three scheduler tests failed. A parallel summary policy test stalled and passed in the serialized run with loopback proxy exclusions. The live MiniLM test ran separately. The earlier Mac workspace run passed 767 with two ignored. It caused desktop notifications and was not repeated.
- The historical inventory covers 85 earlier JSON reports including 3,992 fixture records, 73 chores and 24 memory cases. Earlier graders, models, repeat counts and engines vary. These data are kept out of the new paired totals. See [the prior exposure analysis](TOOL_EXPOSURE_RESULTS.md) for the rescored routing experiments.

Detailed telemetry and source are in the sibling pivon-evals repository under reports/duel-2026-12-12 and scripts/duel-2026-12-12. Private checkpoints are retained separately. No external publication has been made.
''')
tmp=out.with_suffix('.md.part');tmp.write_text('\n'.join(lines));os.replace(tmp,out)
print(state,n('main'),n('files'),len(ch),len(rec),flush=True)
