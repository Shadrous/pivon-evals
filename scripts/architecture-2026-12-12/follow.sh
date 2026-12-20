set -e
cd /content
while pgrep -f '^bash confirm.sh$' >/dev/null; do sleep 10; done
grep -q '^done' confirm.log
source env.sh
python patch.py
python iterate.py
python shorten.py
python compact.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
source <(head -n11 series.sh)
q=$(python freeze.py devQ)
l=$(python freeze.py devL)
run_batch Qwen devSpeedQ off "${q}OP" 16 28 gsm8k,mmlu,files
run_batch LFM devSpeedL off "${l}OP" 16 28 gsm8k,mmlu,files
echo done
