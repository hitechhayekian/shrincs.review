#!/bin/sh
# The hunt's harness on the gate this lease's question sits in, run against the pinned tree.
set -u
rm -rf /build/hunt
cp -a /work/pin /build/hunt
cd /build/hunt || exit 1
export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
sed -i '/^serde_test = /d' Cargo.toml
cp /work/repro/p2mr_commitment.rs tests/p2mr_commitment.rs
echo "the tree this ran on: mr.rs blob $(git hash-object src/descriptor/mr.rs)"
echo "started at $(date -u +%H:%M:%SZ)"
echo
cargo test --offline --jobs 3 --test p2mr_commitment -- --nocapture 2>&1 \
  | grep -vE "^\s*Compiling|^\s*Finished|^\s*Running|^$" | head -120
echo
echo "finished at $(date -u +%H:%M:%SZ)"
