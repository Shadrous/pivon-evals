source env.sh
python patch.py
cd pivon-evals
cargo build --locked --bin duel -j6
