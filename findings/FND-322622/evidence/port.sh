#!/bin/sh
# The port of FND-050386 to the pinned tree, run twice from a clean copy.
set -u
for pass in 1 2; do
  echo "################ pass $pass, $(date -u +%H:%M:%SZ) ################"
  rm -rf /build/port
  cp -a /work/pin /build/port
  cd /build/port || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
  cp /work/repro/port_050386.rs tests/port_050386.rs
  find src tests -name '*.rs' -exec touch {} +
  echo "mr.rs blob $(git hash-object src/descriptor/mr.rs), psbt/mod.rs blob $(git hash-object src/psbt/mod.rs)"
  cargo test --offline --jobs 3 --test port_050386 -- --nocapture 2>&1 \
    | grep -vE "^\s*(Compiling|Finished|Running)|^$" | head -60
done
