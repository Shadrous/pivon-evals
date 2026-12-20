set -e
cd /content
while pgrep -f '^bash dev.sh$' >/dev/null; do sleep 10; done
grep -q '^done' dev.log
source <(head -n11 series.sh)
q=$(python freeze.py devQ)
l=$(python freeze.py devL)
echo "locked Qwen $q LFM $l"
python snapshot.py
run_batch Qwen confirmQ off "$q" 40 100 gsm8k,mmlu,files
run_batch LFM confirmL off "$l" 40 100 gsm8k,mmlu,files
echo done
