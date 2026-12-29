#!/bin/sh
# Move 7: the harnesses under Miri and under the address sanitizer, both of which rustc offers
# only on a nightly toolchain, and this image carries one. Every exit status is the tool's own,
# taken before any pipe, and the reason Miri stops on one harness is kept in full.
set -u
rm -rf /build/san
cp -a /work/pin /build/san
cd /build/san || exit 1
export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
sed -i '/^serde_test = /d' Cargo.toml
cp /work/repro/p521_codec.rs tests/p521_codec.rs
cp /work/repro/p2mr_commitment.rs tests/p2mr_commitment.rs
cp /work/repro/port_050386.rs tests/port_050386.rs
echo "######## move 7: Miri and the address sanitizer"
echo "ran at $(date -u +%H:%M:%SZ) against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
echo "nightly: $(rustup run nightly-2026-12-01 rustc --version 2>&1)"
echo "miri:    $(rustup run nightly-2026-12-01 cargo miri --version 2>&1 | head -1)"
echo
for t in p521_codec p2mr_commitment port_050386; do
  echo "--- Miri over tests/$t.rs ---"
  MIRIFLAGS="-Zmiri-disable-isolation" rustup run nightly-2026-12-01 \
    cargo miri test --offline --test "$t" > /tmp/miri-$t.log 2>&1
  echo "  cargo miri exit status: $?   (taken before any pipe)"
  grep -E "^test result|Undefined Behavior|unsupported operation|can't call foreign function" /tmp/miri-$t.log \
    | head -4 | sed 's/^/  /'
  echo
done
echo "Miri executes the pure Rust of this crate but not the C library behind secp256k1, which is"
echo "why the third harness stops: the message above names the foreign function it will not call."
echo
for t in p521_codec p2mr_commitment port_050386; do
  echo "--- AddressSanitizer over tests/$t.rs (RUSTFLAGS=-Zsanitizer=address) ---"
  RUSTFLAGS="-Zsanitizer=address" rustup run nightly-2026-12-01 \
    cargo test --offline --jobs 2 --target aarch64-unknown-linux-gnu --test "$t" > /tmp/asan-$t.log 2>&1
  echo "  cargo exit status: $?   (taken before any pipe)"
  grep -E "^test result|ERROR: AddressSanitizer|SUMMARY: AddressSanitizer" /tmp/asan-$t.log | head -3 | sed 's/^/  /'
  echo
done
echo "Only the address sanitizer was set; the undefined-behaviour sanitizer was not run."
