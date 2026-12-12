# Pivon Evals & Benchmarks

Standalone evaluation harnesses, test suites, and eval/benchmark reports for [Pivon](../pivon).
Kept in a sibling repository so users cloning and building Pivon do not have to pull eval fixtures or report JSONs.

## Layout

- `src/bin/` — runnable harnesses:
  - `eval_harness` — offline, deterministic SLM tool-use & reasoning harness (runs `suites/*.toml` through Pivon's production system prompt, tool schemas, router, loop guard, page reader, and structured tool outcomes)
  - `chore_bench` — end-to-end real-profile everyday chores via `pivon-api` (real SQLite, `PathPolicy`, approvals/denials, restarts)
  - `m3_recall_eval` — real-profile episodic recall & compaction eval
  - `decision_report` — zero-LLM deterministic tool-routing report on `suites/decisions.toml`
  - `shipped_bench`, `engine_bench`, `bench_onnx_embedder` — runtime & embedder benchmarks
- `suites/` — TOML evaluation suites:
  - `hard.toml` — high-difficulty multi-step, precedence, interval-scheduling, unit-conversion, Turkish, and security stress tests (16 cases)
  - `cases.toml` — core SLM capability & edge-case suite (44 cases)
  - `regression.toml` — active regression suite (5 cases; 19 cases that passed 100% across all models for 3 consecutive waves were retired)
  - `context.toml` — long-conversation recall, supersession, and grounding suite (12 cases)
  - `harness_v2.toml` — harness-v2 security/denial-semantics suite (10 cases; `max_calls` counts non-denied executed calls)
  - `routing_compare.toml` — routing on/off comparison suite (12 cases)
  - `multilingual_smoke.toml` — four-language structural tool-reachability smoke suite (4 cases)
  - `chores/chores.toml` & `chores/unseen_release_chores.toml` — real-profile end-to-end chore suites
  - `decisions.toml` — multilingual structural routing cases, including stored-result follow-ups
- `reports/evals/` — latest eval JSONs and [`README.md`](reports/evals/README.md) (older waves archived under `reports/evals/archive/`)
- `reports/benchmarks/` — latest benchmark JSONs (older waves archived under `reports/benchmarks/archive/`)
- `docs/AB_TESTING_GUIDE.md` — A/B testing workflow

## Running Evals (expects `../pivon` next to this repo)

### Production CLI suite runs (driver)

Runs of the built production pivon-cli against `suites/*.toml` use the shared driver in `scripts/driver/`, not the historical per-experiment workers:

    python3 scripts/driver/driver.py --cli <built pivon-cli> --suite suites/regression.toml --arm A=<profile-a.toml> --out-dir runs/<unique-name>

See `scripts/driver/README.md` for the profile, manifest/resume, scoring and privacy contract. The Rust harnesses below remain the offline deterministic harnesses.

All Pivon Extras default to off in `eval_harness`. To measure a module, run with and without its `--extra` flag and keep the model, cases and run settings fixed. Repeat the flag for multiple modules. The harness copies verified packs from the Pivon profile into its temporary data directory. Use `--extras-dir <directory>` to supply the directory containing the published `v1` JSON files on Colab and other headless hosts. The JSON report records `enabled_extras`. Use `--only case1,case2` to select a focused set of cases.

Supported module IDs are `en-tr-tool-routing`, `en-tr-action-notes`, `en-tr-citations` and `turkish-dates`. Explicitly enabling `en-tr-tool-routing` activates focused routing even with `--no-routing`. For a structural baseline, omit both flags. [Pivon Extras](https://github.com/Shadrous/pivon-extra)

```sh
# Hard SLM stress-test suite (batch concurrency 3, 3 repeats)
cargo run --release --bin eval_harness -- \
  --engine llama_cpp \
  --model "$HOME/Projects/local-model-storage/gguf/Qwen3.5-4B-UD-Q4_K_XL.gguf" \
  --server "$PWD/../pivon/bin/llama-macos-arm64-b12387/llama-server" \
  --cases suites/hard.toml --repeat 3 --concurrency 3 \
  > reports/evals/$(date +%F)-hard14-Qwen3.5-4B-x3.json

# Foundational regression suite
cargo run --release --bin eval_harness -- \
  --engine llama_cpp \
  --model "$HOME/Projects/local-model-storage/gguf/LFM3-1.7B-Q8_0.gguf" \
  --server "$PWD/../pivon/bin/llama-macos-arm64-b12387/llama-server" \
  --cases suites/regression.toml --repeat 3 --concurrency 3 \
  > reports/evals/$(date +%F)-regression24-LFM3-1.7B-x3.json

# Held-out deterministic router check (no LLM required)
cargo run --release --bin decision_report

# Real-profile M3 episodic recall eval
cargo run --release --bin m3_recall_eval -- \
  --engine llama_cpp \
  --model "$HOME/Projects/local-model-storage/gguf/LFM3-1.7B-Q8_0.gguf" \
  --server "$PWD/../pivon/bin/llama-macos-arm64-b12387/llama-server"

# Real-profile unseen chore suite
cargo run --release --bin chore_bench -- \
  --engine llama_cpp \
  --model "$HOME/Projects/local-model-storage/gguf/Qwen3.5-4B-UD-Q4_K_XL.gguf" \
  --server "$PWD/../pivon/bin/llama-macos-arm64-b12387/llama-server" \
  --chores suites/chores/unseen_release_chores.toml
```
