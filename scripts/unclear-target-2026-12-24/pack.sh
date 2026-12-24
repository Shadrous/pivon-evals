# Usage: pack.sh <pivon commit to compare against>. Run from pivon-evals.
# Bundles that commit and the current Pivon checkout, each with these evals.
set -e
here=$(cd "$(dirname "$0")" && pwd); out=${OUT:?set OUT to an empty folder}; pivon=$PWD/../pivon
files() { git -C "$1" ls-files --cached --others --exclude-standard | while read -r f; do [ -f "$1/$f" ] && echo "$f"; done; }
mkdir -p "$out/before/pivon" "$out/after/pivon"
git -C "$pivon" archive "$1" | tar x -C "$out/before/pivon"
files "$pivon" | tar c -C "$pivon" -T - | tar x -C "$out/after/pivon"
for arm in before after; do
  mkdir -p "$out/$arm/pivon-evals"
  files "$PWD" | grep -E '^(src/|suites/|Cargo)' | tar c -T - | tar x -C "$out/$arm/pivon-evals"
  # The desktop app and xtask need GUI libraries and are not part of the evals.
  sed -i.bak '/"crates\/app"/d; /"crates\/xtask"/d' "$out/$arm/pivon/rust/Cargo.toml"
  rm -rf "$out/$arm/pivon/rust/Cargo.toml.bak" "$out/$arm/pivon/rust/crates/"{app,xtask}
done
COPYFILE_DISABLE=1 tar czf "$out/bundle.tgz" -C "$out" before after
shasum -a 256 "$out/bundle.tgz"
