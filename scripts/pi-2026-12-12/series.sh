set -e
cd /content
function wait_idle() {
 while pgrep -x duel >/dev/null || pgrep -x llama-server >/dev/null; do sleep 5; done
}
function run_batch() {
 wait_idle
 echo "$(date) $*"
 bash launch.sh "$@"
 python snapshot.py
}
run_batch LFM lpilot off ABCDE 0 2 gsm8k,mmlu,files
run_batch Qwen qthink on ABCDE 0 2 gsm8k,mmlu,files
run_batch LFM lthink on ABCDE 0 2 gsm8k,mmlu,files
echo done
