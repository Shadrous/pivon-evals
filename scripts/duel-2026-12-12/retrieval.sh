source env.sh
cp retrieval.rs pivon-evals/src/bin/
cd pivon-evals
cargo build --locked --release --bin retrieval
for i in 0 1 2 3; do
 target/release/retrieval lexical "$i" >/content/lex-$i.csv &
 target/release/retrieval hybrid "$i" >/content/sem-$i.csv &
done
wait
