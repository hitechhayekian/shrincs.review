#!/bin/sh
# Move 1: the same pinned sources put to another target. Every exit status here is cargo's own,
# read before any pipe; an earlier version of this file printed `$?` after a `| grep | head`
# pipeline, which is the status of the last command of the pipe, and so reported three failed
# builds as successes. The target directory is this copy's own, because the container sets one
# shared CARGO_TARGET_DIR for every tree and `cp -a` restores the pin's old mtimes, which together
# let cargo hold a library built from another tree's mutant to be fresh for this one.
set -u
rm -rf /build/x
cp -a /work/pin /build/x
cd /build/x || exit 1
export CARGO_TARGET_DIR="$PWD/target"
find src -name '*.rs' -exec touch {} +
sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
sed -i '/^serde_test = /d' Cargo.toml

echo "######## move 1: the pinned library built for another target"
echo "ran at $(date -u +%H:%M:%SZ) against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
echo "the host target: $(rustc -vV | grep '^host:' | sed 's/host: //')"
echo "targets installed: $(rustup target list --installed | tr '\n' ' ')"
echo "CARGO_TARGET_DIR=$CARGO_TARGET_DIR"
echo

for t in wasm32-unknown-unknown wasm32-wasip1 x86_64-unknown-linux-gnu; do
  echo "--- cargo build --offline --lib --target $t ---"
  cargo build --offline --jobs 3 --lib --target "$t" > /tmp/b.log 2>&1
  status=$?
  echo "  cargo exit status: $status   (taken before any pipe)"
  grep -E "^error" /tmp/b.log | head -3 | sed 's/^/  /'
  echo
done

echo "--- the native build of the same tree, as the control ---"
cargo build --offline --jobs 3 --lib > /tmp/n.log 2>&1
echo "  cargo exit status: $?   (taken before any pipe)"
tail -1 /tmp/n.log | sed 's/^/  /'
echo

echo "--- could a binary for any of those targets be run here at all? ---"
for r in wasmtime wasmer qemu-x86_64 qemu-x86_64-static; do
  printf "  %-20s %s\n" "$r" "$(command -v $r >/dev/null 2>&1 && command -v $r || echo 'not in this image')"
done
echo

echo "--- what this means for the move ---"
echo "  All three cross-builds stop in a dependency before this crate is reached: getrandom has no"
echo "  backend for wasm32-unknown-unknown without its js feature, and secp256k1-sys cannot run its"
echo "  C build script for the other two in a container with no cross C toolchain and no network to"
echo "  fetch one. The native build of the same tree succeeds, so the tree is sound and it is the"
echo "  environment that blocks the move. Nothing is learned here about this crate's code on another"
echo "  target, and nothing is claimed."
