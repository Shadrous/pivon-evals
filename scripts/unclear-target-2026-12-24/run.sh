# On a Colab GPU machine, with bundle.tgz, harness.tgz and any finished reports
# in done.tgz. One version at a time, so timings stay comparable. Finished
# reports are skipped, so a lost machine costs one report.
set -e
cd /content
for f in bundle harness done; do [ ! -f /$f.tgz ] || tar xzf /$f.tgz; done
mkdir -p out emb
fetch() { [ -f "$2" ] || { curl --retry 3 -fsSL "$1" -o "$2.part" && mv "$2.part" "$2"; }; echo "$3  $2" | sha256sum -c -; }
release=https://github.com/ggml-org/llama.cpp/releases/download/b12387
fetch $release/llama-b12387-bin-ubuntu-cuda-12.8-x64.tar.gz lib.tgz dd2231d2708a17d8f5e1b0455017d3cb7f446281607eaaece3935882e172a299
fetch $release/cudart-llama-b12387-bin-ubuntu-cuda-12.8-x64.tar.gz cudart.tgz 57c1f0e468422671fd49f88eb4fe444b0272a5977db23f31374250f7f08e180b
mkdir -p lib cudart-lib && tar xzf lib.tgz -C lib && tar xzf cudart.tgz -C cudart-lib
hub=https://huggingface.co
for f in tokenizer.json onnx/model_quantized.onnx; do
  curl --retry 3 -fsSL $hub/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/$f -o emb/${f##*/}
done
sha256sum emb/*
fetch $hub/LiquidAI/LFM3-1.7B-GGUF/resolve/cd0c74c575b5c416f3011b5b4c298077f26ca8c2/LFM3-1.7B-Q8_0.gguf LFM3-1.7B-Q8_0.gguf 8f6b24182258205e9e01e21f1f24a1f208c1e8115578825d202ce39976af20b6
fetch $hub/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-UD-Q4_K_XL.gguf Qwen3.5-4B-UD-Q4_K_XL.gguf b252c5610a42ca82d20fe2a12813e9d069eed89292907e26c783eeb0bc961bc7
export LD_LIBRARY_PATH=$(find /content/cudart-lib -type d | paste -sd:):/content/lib/llama-b12387:$LD_LIBRARY_PATH
export PIVON_ONNX_EMBEDDER_DIR=/content/emb
server=/content/lib/llama-b12387/llama-server
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | tee -a out/gpu.txt
for model in LFM3-1.7B-Q8_0 Qwen3.5-4B-UD-Q4_K_XL; do
  # The first load from a cold disk can outlast Pivon's 45-second start limit.
  "$server" -m $model.gguf -ngl 99 -c 4096 --port 18999 >warm-$model.log 2>&1 & warm=$!
  for _ in $(seq 150); do curl -fs localhost:18999/health >/dev/null && break; sleep 2; done
  kill $warm; wait $warm || true
  order="before after"
  for suite in hard harness_v2 cases; do
    for arm in $order; do
      report=out/$model/$arm-$suite
      mkdir -p out/$model
      [ -s $report.json ] && continue
      echo "$model $suite $arm $(date +%T)"
      (cd $arm/pivon-evals && /content/harness-$arm --engine llama_cpp --model /content/$model.gguf --server "$server" \
        --cases suites/$suite.toml --repeat 3 --concurrency 3) >$report.part 2>$report.log || { tail -5 $report.log; exit 1; }
      mv $report.part $report.json
      tar czf /pending.tgz out && mv /pending.tgz /records.tgz
    done
    order=$(echo $order | awk '{print $2, $1}')
  done
done
echo ALL-DONE
