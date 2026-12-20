source env.sh
python mem.py
export FAST_FTS=1
cd pivon-evals
cargo build --release --locked -j 5 --bin scale
target/release/scale >/content/mem.jsonl
cd ../pivon/rust
cargo test -p pivon-memory --lib >/content/memtests.log 2>&1
