#!/bin/sh
# The measurement of this record, run whole in a fresh container: which of the six byte accessors and
# two printers of the two P2MR key types the pinned suite pins, and which it does not.
#
# Every run starts from a clean copy of the pinned tree, with every source file touched so that no
# stale artifact can hide a change, and prints the blob of the file it changed before it runs, so
# that the log says what was built rather than asserting it. Two passes.
#
#   M1..M3  the three changes the lead says survive the whole suite
#   C1..C4  the four contrasts that must fail, which is what shows the suite reaches this code
#   E0, E6  the pinned tree, before and after, as the controls for the pass itself
set -u

prepare() {
  rm -rf /build/mut
  cp -a /work/pin /build/mut
  cd /build/mut || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  # The two deviations an offline build forces, both outside the code under test: the workspace
  # members are separate crates needing a node and a fuzzing toolchain, and the dev-dependency
  # serde_test is not vendored and is used only by a test module behind the serde feature.
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
  cp /work/repro/p521_codec.rs tests/p521_codec.rs
  find src tests -name '*.rs' -exec touch {} +
}

report() {
  printf "  mr.rs blob %s   mux.rs blob %s\n" \
    "$(git hash-object src/descriptor/mr.rs)" "$(git hash-object src/descriptor/mux.rs)"
  printf "  the pinned blobs are 0c4f5d64599007ab1430218d594e7534c4b8be5a and 30c328b506f74a5de3cf6f6a0468747a2bf729ad\n"
  echo "  --- the pinned library suite ---"
  cargo test --offline --jobs 3 --lib 2>&1 \
    | grep -E "^test result|^test .*FAILED|^error\[|^error:" | head -10 | sed 's/^/  /'
  echo "  --- the pinned doc tests ---"
  cargo test --offline --jobs 3 --doc 2>&1 \
    | grep -E "^test result|^error\[|^error:" | head -3 | sed 's/^/  /'
  echo "  --- the six proposed tests ---"
  cargo test --offline --jobs 3 --test p521_codec 2>&1 \
    | grep -E "^test result|^test .*(ok|FAILED)|^error\[|^error:" | head -10 | sed 's/^/  /'
}

for pass in 1 2; do
  echo "################ pass $pass, started $(date -u +%H:%M:%SZ) ################"

  echo "=== E0 control: the pinned tree, unchanged ==="
  prepare; report; echo

  echo "=== M1: P521Pk::to_bytes returns a constant (mr.rs:181) ==="
  prepare
  sed -i 's|pub const fn to_bytes(self) -> \[u8; P521_PUBLIC_KEY_SIZE\] { self.0 }|pub const fn to_bytes(self) -> [u8; P521_PUBLIC_KEY_SIZE] { [0u8; P521_PUBLIC_KEY_SIZE] }|' src/descriptor/mr.rs
  grep -n "fn to_bytes(self) -> \[u8; P521_PUBLIC_KEY_SIZE\]" src/descriptor/mr.rs | sed 's/^/  |/'
  report; echo

  echo "=== M2: ShrincsPk::to_bytes returns a constant (mux.rs:99) ==="
  prepare
  sed -i 's|pub const fn to_bytes(self) -> \[u8; SHRINCS_PUBLIC_KEY_SIZE\] { self.0 }|pub const fn to_bytes(self) -> [u8; SHRINCS_PUBLIC_KEY_SIZE] { [0u8; SHRINCS_PUBLIC_KEY_SIZE] }|' src/descriptor/mux.rs
  grep -n "fn to_bytes(self) -> \[u8; SHRINCS_PUBLIC_KEY_SIZE\]" src/descriptor/mux.rs | sed 's/^/  |/'
  report; echo

  echo "=== M3: the P-521 printer writes uppercase hex (mr.rs:187-194) ==="
  prepare
  sed -i '187,193s|write!(f, "{:02x}", b)?;|write!(f, "{:02X}", b)?;|' src/descriptor/mr.rs
  sed -n '187,194p' src/descriptor/mr.rs | sed 's/^/  |/'
  report; echo

  echo "=== C1 contrast: P521Pk::as_bytes returns a constant ==="
  prepare
  sed -i 's|pub const fn as_bytes(&self) -> &\[u8; P521_PUBLIC_KEY_SIZE\] { &self.0 }|pub const fn as_bytes(\&self) -> \&[u8; P521_PUBLIC_KEY_SIZE] { \&[0u8; P521_PUBLIC_KEY_SIZE] }|' src/descriptor/mr.rs
  report; echo

  echo "=== C2 contrast: ShrincsPk::as_bytes returns a constant ==="
  prepare
  sed -i 's|pub const fn as_bytes(&self) -> &\[u8; SHRINCS_PUBLIC_KEY_SIZE\] { &self.0 }|pub const fn as_bytes(\&self) -> \&[u8; SHRINCS_PUBLIC_KEY_SIZE] { \&[0u8; SHRINCS_PUBLIC_KEY_SIZE] }|' src/descriptor/mux.rs
  report; echo

  echo "=== C3 contrast: the SHRINCS printer writes uppercase hex ==="
  prepare
  sed -i '118,125s|write!(f, "{:02x}", b)?;|write!(f, "{:02X}", b)?;|' src/descriptor/mux.rs
  report; echo

  echo "=== C4 contrast: the lowercase arm of parse_hex removed, which the suite must notice ==="
  prepare
  sed -i "/b'a'\.\.=b'f' => Some(c - b'a' + 10),/d" src/descriptor/mr.rs
  report; echo

  echo "=== E6 control: the pinned tree again ==="
  prepare; report; echo
  echo "################ pass $pass finished $(date -u +%H:%M:%SZ) ################"
done
