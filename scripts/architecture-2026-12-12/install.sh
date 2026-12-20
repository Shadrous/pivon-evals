tar xzf source.tar.gz
cp -r common lib.rs pivon-evals/src/
cp duel.rs pivon-evals/src/bin/
sed -i '/crates.*app"/d; /crates.*cli"/d; /crates.*xtask"/d' pivon/rust/Cargo.toml
curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal
source ~/.cargo/env
cd pivon-evals
CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked --bin duel
