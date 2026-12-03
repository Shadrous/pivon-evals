# Pivon Evals & Benchmarks

Standalone evaluation harnesses, test suites, and historical benchmark/eval reports for [Pivon](../pivon).
Kept in a sibling repository so users cloning and building Pivon do not have to pull eval fixtures or report JSONs.

## Layout

- `src/bin/` — runnable harnesses (`eval_harness`, `chore_bench`, `shipped_bench`, `m3_recall_eval`, `decision_report`, `engine_bench`, `bench_onnx_embedder`)
- `suites/` — TOML eval suites (`cases.toml`, `regression.toml`, `context.toml`, `decisions.toml`, `auto_thinking_train.toml`, `chores/`)
- `reports/evals/` — saved eval JSONs and milestone write-ups
- `reports/benchmarks/` — saved engine & shipped-path benchmark JSONs
- `docs/AB_TESTING_GUIDE.md` — A/B testing workflow

## Running Evals (expects `../pivon` next to this repo)

```sh
# SLM harness evals
cargo run --bin eval_harness -- --cases suites/regression.toml --repeat 3 --concurrency 3

# Real-profile M3 episodic recall eval
cargo run --bin m3_recall_eval -- \
  --engine llama_cpp \
  --model "$HOME/Projects/local-model-storage/gguf/LFM3-1.7B-Q8_0.gguf" \
  --server "$PWD/../pivon/bin/llama-macos-arm64-b12387/llama-server"

# Real-profile 10-chore / unseen-chore suite
cargo run --bin chore_bench -- --suite suites/chores/unseen_release_chores.toml
```
