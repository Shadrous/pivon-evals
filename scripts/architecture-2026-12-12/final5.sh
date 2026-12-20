set -e
cd /content
while ! grep -qs Finished build.log || [ ! -d ms/minisweagent ] || [ ! -s emb/model_quantized.onnx ]; do sleep 5; done
source env.sh
python patch.py
python iterate.py
python shorten.py
python compact.py
python isolate.py
python resume5.py
(cd pivon-evals && cargo build --locked --bin duel -j5)
source <(head -n11 series.sh)
run_batch LFM devLastL off JKOPR 28 40 gsm8k,mmlu,files
echo done
