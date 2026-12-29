#!/bin/sh
# The pinned library suite, built offline from the pinned tree.
set -u
rm -rf /build/mini
cp -a /work/pin /build/mini
cd /build/mini || exit 1
export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
# Two deviations, both forced by an offline build and both outside the code under test:
#  - the workspace members (bitcoind-tests, fuzz) are separate crates that need a node and a
#    fuzzing toolchain, and are not part of the library suite;
#  - the dev-dependency serde_test is not vendored in this image and cannot be fetched; it is used
#    by one test module behind the serde feature, which the default feature set does not build.
sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
sed -i '/^serde_test = /d' Cargo.toml
echo "pinned blobs of the files under test:"
for f in src/descriptor/mr.rs src/descriptor/mod.rs src/util.rs; do
  printf "  %s  %s\n" "$(git hash-object $f)" "$f"
done
echo "deviations from the pinned manifest:"
grep -n "^members = \|^serde_test" Cargo.toml || echo "  members = [] and no serde_test line, as intended"
echo
echo "=== default features ==="
cargo test --offline --jobs 3 --lib 2>&1 | grep -E "^test result|^error|^warning: unused" | head -5
cargo test --offline --jobs 3 --doc 2>&1 | grep -E "^test result|^error" | head -3
echo "=== with the compiler feature ==="
cargo test --offline --jobs 3 --lib --features compiler 2>&1 | grep -E "^test result|^error" | head -5
