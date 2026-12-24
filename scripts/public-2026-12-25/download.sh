# download.sh <data dir>: fetch the public benchmark files prepare.py reads.
set -e; mkdir -p "$1/ife"; cd "$1"
b=https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/resolve/main
for f in live_multiple multiple irrelevance; do curl -fsSL $b/BFCL_v3_$f.json -o BFCL_v3_$f.json; done
for f in live_multiple multiple; do curl -fsSL $b/possible_answer/BFCL_v3_$f.json -o ans_BFCL_v3_$f.json; done
curl -fsSL https://huggingface.co/datasets/google/IFEval/resolve/main/ifeval_input_data.jsonl -o ifeval.jsonl
for f in instructions instructions_registry instructions_util evaluation_lib; do
  curl -fsSL https://raw.githubusercontent.com/google-research/google-research/master/instruction_following_eval/$f.py -o ife/$f.py
done
python3 - <<'P'
import json, time, urllib.request
def rows(dataset, config, step):
    found = []
    for i in range(10):
        url = f'https://datasets-server.huggingface.co/rows?dataset={dataset}&config={config}&split=validation&offset={i * 100 * step}&length=100'
        for attempt in range(4):
            try: found += [r['row'] for r in json.load(urllib.request.urlopen(url, timeout=60))['rows']]; break
            except Exception:
                if attempt == 3: raise
                time.sleep(3)
    return found
json.dump(rows('hotpotqa/hotpot_qa', 'distractor', 7), open('hotpot.json', 'w'))
json.dump(rows('ucinlp/drop', 'default', 9), open('drop.json', 'w'))
P
