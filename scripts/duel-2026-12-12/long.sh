source env.sh
cp long.rs pivon-evals/src/bin/
cd pivon-evals
cargo build --locked --bin long
target/debug/long scale >/content/scale.csv &
target/debug/long lexical >/content/lexical.csv &
target/debug/long hybrid >/content/hybrid.csv &
wait
