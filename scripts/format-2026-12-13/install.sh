set -e
curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal
source ~/.cargo/env
export CARGO_PROFILE_DEV_DEBUG=0
for version in before source; do
 tar xzf "$version.tgz"
 sha256sum -c source.sha256 >"$version-verified.log"
 sed -i '/"crates\/app"/d; /"crates\/xtask"/d' rust/Cargo.toml
 touch rust/crates/core/src/engine/{helpers,turn_loop}.rs
 cargo build --manifest-path rust/Cargo.toml -p pivon-cli -j8
 cp rust/target/debug/pivon-cli "$version-cli"
 sha256sum "$version-cli" >>hashes.log
done
cmp -s before-cli source-cli && exit 3
cp hashes.log binary.log
cd rust
cargo test -p pivon-cli -p pivon-core -p pivon-tools -p pivon-api -p pivon-memory -j6 --no-fail-fast > ../tests.log 2>&1
echo checks-ok
