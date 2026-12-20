set -e
cd /content
while ! grep -qs Finished build.log || [ ! -s emb/model_quantized.onnx ]; do sleep 4; done
source env.sh
python patch.py
python iterate.py
python shorten.py
python pi.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
source <(head -n11 series.sh)
run_batch LFM devPi off AKTUV 0 24 mmlu,gsm8k,files
echo done
