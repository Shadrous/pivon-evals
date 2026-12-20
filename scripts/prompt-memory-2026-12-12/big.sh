source env.sh
python big.py
cd pivon-evals
cargo build --release --locked -j 3 --bin big
FAST_FTS=1 target/release/big >/content/big.jsonl
