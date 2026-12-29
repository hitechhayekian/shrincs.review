#!/bin/sh
# Move 4 on the gate this lease's question sits in: each guard of verify_p2mr_commitment removed or
# weakened in turn, and the pinned library suite and this lease's own harness each asked whether
# they notice. Every mutant is built from a copy of the pinned tree made anew, with every source
# file touched, and the blob of the changed file is printed before the run.
set -u

prepare() {
  rm -rf /build/gmut
  cp -a /work/pin /build/gmut
  cd /build/gmut || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
  cp /work/repro/p2mr_commitment.rs tests/p2mr_commitment.rs
  find src tests -name '*.rs' -exec touch {} +
}

report() {
  printf "  mr.rs blob now %s (pinned 0c4f5d64599007ab1430218d594e7534c4b8be5a)\n" \
    "$(git hash-object src/descriptor/mr.rs)"
  echo "  --- the pinned library suite ---"
  cargo test --offline --jobs 3 --lib 2>&1 \
    | grep -E "^test result|^test .*FAILED|^error\[|^error:" | head -40 | sed 's/^/  /'
  echo "  --- this lease's harness on the gate ---"
  cargo test --offline --jobs 3 --test p2mr_commitment 2>&1 \
    | grep -E "^test result|^test .*FAILED|^error\[|^error:" | head -40 | sed 's/^/  /'
}

echo "######## move 4: the guards of verify_p2mr_commitment, one at a time"
echo "started at $(date -u +%H:%M:%SZ)"
echo

for pass in 1 2; do
  echo "################ pass $pass ################"

  echo "=== G0 control: the pinned tree ==="
  prepare; report; echo

  echo "=== G1: the lowest-bit check dropped (first & 1 != 1) ==="
  prepare
  sed -i 's|    if first & 1 != 1 \|\| branch.is_empty() \|\| branch.len() % 32 != 0 {|    if branch.is_empty() \|\| branch.len() % 32 != 0 {|' src/descriptor/mr.rs
  grep -n "if first & 1 != 1\|if branch.is_empty()" src/descriptor/mr.rs | head -2 | sed 's/^/  |/'
  report; echo

  echo "=== G2: the empty-branch check dropped, which is the single-leaf tree the docs name ==="
  prepare
  sed -i 's|    if first & 1 != 1 \|\| branch.is_empty() \|\| branch.len() % 32 != 0 {|    if first \& 1 != 1 \|\| branch.len() % 32 != 0 {|' src/descriptor/mr.rs
  grep -n "if first & 1 != 1" src/descriptor/mr.rs | head -1 | sed 's/^/  |/'
  report; echo

  echo "=== G3: the depth guard dropped (branch.len() / 32 > MR_MAX_DEPTH) ==="
  prepare
  sed -i '/if branch.len() \/ 32 > MR_MAX_DEPTH {/,+2d' src/descriptor/mr.rs
  grep -c "MR_MAX_DEPTH" src/descriptor/mr.rs | sed 's/^/  MR_MAX_DEPTH mentions left: /'
  report; echo

  echo "=== G4: the leaf version no longer checked, Pqc assumed ==="
  prepare
  sed -i 's|    let version = MrLeafVersion::from_consensus(first & 0xfe)?;|    let version = MrLeafVersion::from_consensus(first \& 0xfe).unwrap_or(MrLeafVersion::Pqc);|' src/descriptor/mr.rs
  grep -n "let version = MrLeafVersion::from_consensus" src/descriptor/mr.rs | sed 's/^/  |/'
  report; echo

  echo "=== G5: the root compared on its first 16 bytes only ==="
  prepare
  sed -i 's|    if node.as_byte_array()\[..\] == script_pubkey.as_bytes()\[2..\] {|    if node.as_byte_array()[..16] == script_pubkey.as_bytes()[2..18] {|' src/descriptor/mr.rs
  grep -n "if node.as_byte_array()" src/descriptor/mr.rs | sed 's/^/  |/'
  report; echo

  echo "=== G6 control: the root check inverted, which every suite must notice ==="
  prepare
  sed -i 's|    if node.as_byte_array()\[..\] == script_pubkey.as_bytes()\[2..\] {|    if node.as_byte_array()[..] != script_pubkey.as_bytes()[2..] {|' src/descriptor/mr.rs
  report; echo

  echo "=== G7 control: the pinned tree again ==="
  prepare; report; echo
done
echo "finished at $(date -u +%H:%M:%SZ)"
