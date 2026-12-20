source env.sh
python narrow.py
cp probe.rs pivon-evals/src/bin/
cd pivon-evals
cargo build --locked --release -j 4 --bin probe
target/release/probe >/content/narrow.jsonl
cd ../pivon/rust
THIN=1 FAST_FTS=1 cargo test -p pivon-memory --lib > /content/narrowtests.log 2>&1
