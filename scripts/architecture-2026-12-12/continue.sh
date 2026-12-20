set -e
cd /content
while ! grep -qs Finished build.log || [ ! -d ms/minisweagent ] || [ ! -s emb/model_quantized.onnx ]; do sleep 5; done
source env.sh
python patch.py
python iterate.py
python shorten.py
python continuation.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
source <(head -n11 series.sh)
run_batch LFM confirmL off KJ 40 100 gsm8k,mmlu,files
python patch.py
python iterate.py
python shorten.py
python compact.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
run_batch Qwen devSpeedQ off KEOP 16 28 gsm8k,mmlu,files
run_batch LFM devSpeedL off KJOP 16 28 gsm8k,mmlu,files
echo done
