export LD_LIBRARY_PATH=$(find /content/cudart-lib -type d | paste -sd:):/content/lib/llama-b12387:$LD_LIBRARY_PATH
export PIVON_ONNX_EMBEDDER_DIR=/content/emb
export server=/content/lib/llama-b12387/llama-server
source ~/.cargo/env
export CARGO_PROFILE_DEV_DEBUG=0
