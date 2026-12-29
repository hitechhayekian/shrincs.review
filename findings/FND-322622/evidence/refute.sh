#!/bin/sh
# The Refute: this record's own claim attacked in the way that would break it fastest. If anything
# in the package called either to_bytes, deleting it outright would stop the crate from building.
# Every exit status below is cargo's own, taken before any pipe.
set -u
prepare() {
  rm -rf /build/ref
  cp -a /work/pin /build/ref
  cd /build/ref || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  find src -name '*.rs' -exec touch {} +
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
}
echo "######## Refute: each accessor deleted outright, not argued about"
echo "ran at $(date -u +%H:%M:%SZ)"
echo
for pair in "src/descriptor/mr.rs:P521Pk" "src/descriptor/mux.rs:ShrincsPk"; do
  file=${pair%%:*}; type=${pair##*:}
  case $file in *mr.rs) enum=MrKey ;; *) enum=MuxKey ;; esac
  prepare
  before=$(grep -c "pub const fn to_bytes" "$file")
  echo "--- $type::to_bytes deleted from $file ---"
  echo "  the line that will be deleted:"
  grep -n "pub const fn to_bytes(self) -> \[u8; [A-Z0-9_]*PUBLIC_KEY_SIZE\] { self.0 }" "$file" | sed 's/^/    |/'
  echo "  and the lines it must not touch: the sibling as_bytes, and the encoder of the key enum"
  echo "  this module defines, which differ from it in signature:"
  grep -n "pub const fn as_bytes" "$file" | sed 's/^/    as_bytes      |/'
  grep -n "pub fn to_bytes(&self)" "$file" | sed "s|^|    ${enum}::to_bytes |"
  sed -i '/pub const fn to_bytes(self) -> \[u8; [A-Z0-9_]*PUBLIC_KEY_SIZE\] { self.0 }/d' "$file"
  after=$(grep -c "pub const fn to_bytes" "$file")
  echo "  occurrences of 'pub const fn to_bytes' in the file: $before -> $after"
  echo "  the file is now blob $(git hash-object $file)"
  cargo build --offline --jobs 3 --lib > /tmp/ref-build.log 2>&1
  echo "  cargo build exit status: $?   (taken before any pipe)"
  tail -1 /tmp/ref-build.log | sed 's/^/    /'
  cargo test --offline --jobs 3 --lib > /tmp/ref-test.log 2>&1
  echo "  cargo test exit status: $?   (taken before any pipe)"
  grep -E "^test result|^error" /tmp/ref-test.log | head -3 | sed 's/^/    /'
  echo "  and that as_bytes survived the deletion:"
  grep -c "pub const fn as_bytes" "$file" | sed 's/^/    as_bytes definitions still present: /'
  echo
done
echo "A package that builds and passes its whole library suite with a public accessor deleted has"
echo "no caller for it anywhere in itself, which is what this record claims."
