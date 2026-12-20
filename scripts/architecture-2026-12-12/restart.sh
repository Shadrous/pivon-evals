set -e
cd /content
while ! grep -q 'Finished' build.log || [ ! -d ms/minisweagent ]; do sleep 5; done
source env.sh
python patch.py
python iterate.py
(cd pivon-evals && cargo build --locked --bin duel -j6)
source <(head -n11 series.sh)
run_batch Qwen iterQ2 off ABEFGHJ 2 8 gsm8k,mmlu,files
run_batch LFM iterL2 off ABEFGHJ 2 8 gsm8k,mmlu,files
echo done
