set -e
tar xzf source.tgz
sha256sum -c source.sha256 >verified.log
sed -i '/"crates\/app"/d; /"crates\/xtask"/d' rust/Cargo.toml
curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal
source ~/.cargo/env
cd rust
export CARGO_PROFILE_DEV_DEBUG=0
cargo build -p pivon-cli -j8
sha256sum target/debug/pivon-cli > ../binary.log
cargo test -p pivon-cli -p pivon-core -p pivon-tools -p pivon-api -j6 --no-fail-fast > ../tests.log 2>&1
