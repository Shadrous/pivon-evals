source env.sh
cp paired.rs pivon-evals/src/bin/
cd pivon-evals
cargo build --release --locked -j 3 --bin paired
target/release/paired >/content/paired.jsonl
