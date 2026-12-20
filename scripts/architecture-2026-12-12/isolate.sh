set -e
cd /content
while pgrep -f '^bash continue4.sh$' >/dev/null; do sleep 10; done
grep -q '^done' continue4.log
source env.sh
python isolate.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
source <(head -n11 series.sh)
run_batch Qwen devLastQ off EKOPR 28 40 gsm8k,mmlu,files
run_batch LFM devLastL off JKOPR 28 40 gsm8k,mmlu,files
echo done
