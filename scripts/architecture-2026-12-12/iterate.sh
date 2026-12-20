set -e
cd /content
while ! grep -qx done series.log; do sleep 10; done
source <(head -n 11 series.sh | sed '/^run_batch /d')
run_batch Qwen iterQ off EFGH 2 8 gsm8k,mmlu,files
run_batch LFM iterL off EFGH 2 8 gsm8k,mmlu,files
echo done
