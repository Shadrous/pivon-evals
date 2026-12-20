set -e
cd /content
while pgrep -f '^bash restart.sh$' >/dev/null; do sleep 8; done
grep -q '^done' restart.log
grep -q Finished short.log
source <(head -n11 series.sh)
run_batch Qwen devQ off ABEKL 10 16 gsm8k,mmlu,files
run_batch LFM devL off ABEJKL 10 16 gsm8k,mmlu,files
echo done
