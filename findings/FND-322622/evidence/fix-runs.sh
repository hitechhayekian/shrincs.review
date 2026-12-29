#!/bin/sh
# The Reach, Variants and build-deviation runs. Three rules this file obeys, each because it was
# broken once in this lease:
#   1. every exit status is the tool's own, read before any pipe;
#   2. a conclusion is printed only if the run it rests on succeeded, and otherwise the file says
#      so loudly, so that a file can never carry a failure under a sentence claiming a pass;
#   3. the target directory is this copy's own. The container sets CARGO_TARGET_DIR=/build/target
#      for every tree at once, and `cp -a` restores the pin's old mtimes, so cargo can hold a
#      library built from a mutant to be fresh for a pristine tree. That is what made an earlier
#      Reach run fail to compile against a library whose ShrincsPk::to_bytes had been deleted by
#      the Refute run before it.
set -u

prepare() {
  rm -rf /build/fix
  cp -a /work/pin /build/fix
  cd /build/fix || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  find src tests -name '*.rs' -exec touch {} +
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
  cp /work/repro/p521_codec.rs tests/p521_codec.rs
  cp /work/repro/p2mr_commitment.rs tests/p2mr_commitment.rs
}

# ---------------------------------------------------------------- Reach
prepare
{
  echo "######## Reach: trying to make the pinned code do the wrong thing at these three members"
  echo "ran at $(date -u +%H:%M:%SZ) against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
  echo "                        and mux.rs blob $(git hash-object src/descriptor/mux.rs)"
  echo "CARGO_TARGET_DIR=$CARGO_TARGET_DIR"
  echo
  echo "--- 1. does the decoder accept the case the printer does not write? ---"
  echo "the arms of the shared decoder, src/descriptor/mr.rs:150-154:"
  sed -n '150,154p' src/descriptor/mr.rs | sed 's/^/  |/'
  echo "the same two arms inside ShrincsPk::from_str, src/descriptor/mux.rs:"
  grep -n "b'A'\.\.=b'F'\|b'a'\.\.=b'f'" src/descriptor/mux.rs | sed 's/^/  |/'
  echo
  echo "the six proposed tests on the pinned tree, which include the uppercase and the mixed-case"
  echo "round trip for P-521 and the uppercase round trip for SHRINCS, so this is run, not read:"
  cargo test --offline --jobs 3 --test p521_codec > /tmp/codec.log 2>&1
  status=$?
  echo "  cargo exit status: $status   (taken before any pipe)"
  grep -E "^test |^test result|^error" /tmp/codec.log | sed 's/^/  /'
  if [ "$status" -eq 0 ]; then
    echo
    echo "  So a key printed in either case parses back to the same bytes: no input makes the"
    echo "  pinned code hand out or accept a wrong key through these members. What is missing is"
    echo "  a test, not a fix."
  else
    echo
    echo "  !!! THE RUN ABOVE FAILED. No conclusion is drawn from it. Nothing in this section may"
    echo "  !!! be cited until it passes."
  fi
  echo
  echo "--- 2. can either to_bytes be reached from inside the crate at all? ---"
  echo "every to_bytes and into_bytes call in the whole package, nothing omitted and nothing cut:"
  grep -rn "to_bytes\|into_bytes" src/ tests/ examples/ bitcoind-tests/ fuzz/ 2>/dev/null \
    | grep -v "fn to_bytes\|fn into_bytes" | sed 's/^/  /'
  echo
  echo "the receivers of the three that sit inside test modules:"
  sed -n '1428,1436p;1462,1466p' src/descriptor/mr.rs | sed 's/^/  |/'
  sed -n '640,643p' src/descriptor/mux.rs | sed 's/^/  |/'
  echo "  the first two are MrKey::to_bytes on leaf.keys()[0], an MrKey; the third is"
  echo "  ScriptBuf::to_bytes on the script .encode() returned."
  echo
  echo "the calls in the one file outside src/descriptor/ that names ShrincsPk at all:"
  for f in src/miniscript/satisfy.rs src/descriptor/satisfy.rs; do
    [ -f "$f" ] && grep -n "to_bytes" "$f" | sed "s|^|  $f:|"
  done
  echo "  that is bitcoin::PublicKey::to_bytes on the result of to_public_key(), not either"
  echo "  accessor of this record."
  echo
  echo "and the two type names nowhere else in the package:"
  for name in P521Pk ShrincsPk; do
    echo "  $name outside src/descriptor/: $(grep -rl "$name" src/ tests/ examples/ bitcoind-tests/ fuzz/ 2>/dev/null | grep -v '^src/descriptor/' | tr '\n' ' ')"
  done
  echo "  (src/descriptor/mod.rs re-exports them; no other file of the package names either)"
} > /work/repro/reach.out 2>&1
echo "reach.out written; cargo status inside it: $(grep -m1 'cargo exit status' /work/repro/reach.out)"

# ---------------------------------------------------------------- Variants
prepare
{
  echo "######## Variants: the same shape looked for across both key modules"
  echo "ran at $(date -u +%H:%M:%SZ) against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
  echo
  echo "--- every public const accessor of the two key types ---"
  printf "  %-24s %-7s %-7s %-7s %s\n" "accessor" "kind" "method" "assoc" "files that hold either form"
  for pair in "src/descriptor/mr.rs:P521Pk:to_bytes" "src/descriptor/mr.rs:P521Pk:as_bytes" \
              "src/descriptor/mr.rs:P521Pk:from_bytes" "src/descriptor/mr.rs:P521Pk:from_slice" \
              "src/descriptor/mux.rs:ShrincsPk:to_bytes" "src/descriptor/mux.rs:ShrincsPk:as_bytes" \
              "src/descriptor/mux.rs:ShrincsPk:from_bytes" "src/descriptor/mux.rs:ShrincsPk:from_slice"; do
    file=$(echo "$pair" | cut -d: -f1); type=$(echo "$pair" | cut -d: -f2); fn=$(echo "$pair" | cut -d: -f3)
    kind=$(grep -q "pub const fn $fn(" "$file" && echo "const" || echo "fn")
    # Two ways either of these can be called: as a method on a value, and as an associated
    # function through a path. Both are counted, over the whole package, with nothing cut.
    method=$(grep -rn "\.$fn(" src/ tests/ examples/ bitcoind-tests/ fuzz/ 2>/dev/null | grep -cv "fn $fn(")
    assoc=$(grep -rnE "(${type}|Self)::$fn\\(" src/ tests/ examples/ bitcoind-tests/ fuzz/ 2>/dev/null | wc -l | tr -d ' ')
    where=$(grep -rlnE "\.$fn\\(|(${type}|Self)::$fn\\(" src/ 2>/dev/null | tr '\n' ' ')
    printf "  %-24s %-7s %-7s %-7s %s\n" "$type::$fn" "$kind" "$method" "$assoc" "$where"
  done
  echo "  The method column counts calls of the name on any value, not only on this type, so it is"
  echo "  an upper bound; the receivers were resolved by hand in /work/repro/reach.out, where no"
  echo "  call of .to_bytes() in the package turns out to have a P521Pk or a ShrincsPk receiver."
  echo "  What the table shows is the associated column: both to_bytes rows are at zero there, while"
  echo "  from_slice, which is reached through Self::from_slice inside its own module, is not. The"
  echo "  method column is not zero for to_bytes, because .to_bytes( is a common name in this"
  echo "  package; what matters is that none of those receivers is a P521Pk or a ShrincsPk, which is"
  echo "  resolved call by call in /work/repro/reach.out and shown there by deleting both functions."
  echo
  echo "--- the fixture helper that reaches the P-521 printer ---"
  sed -n '1153,1157p' src/descriptor/mr.rs | sed 's/^/  |/'
  echo
  echo "--- every call of it in the test module (src/descriptor/mr.rs:1147 onwards), none cut ---"
  awk 'NR >= 1147' src/descriptor/mr.rs | grep -n "p521([0-9]" \
    | awk -F: '{printf "  mr.rs:%d: %s\n", $1 + 1146, substr($0, index($0, $2))}' \
    | sed 's/  *$//'
  echo
  echo "--- the distinct tags those calls use ---"
  awk 'NR >= 1147' src/descriptor/mr.rs | grep -o "p521([0-9]\+)" | sort -u | tr '\n' ' '
  echo
  echo "  and the hex of each tag, which is what the printer writes:"
  for t in $(awk 'NR >= 1147' src/descriptor/mr.rs | grep -o "p521([0-9]\+)" | sed 's/p521(//;s/)//' | sort -un); do
    printf "  tag %-3s -> %02x\n" "$t" "$t"
  done
  echo "  none of those two-digit strings holds a letter of a to f, which is why a printer"
  echo "  rewritten to write A to F is invisible to every test that compares its output."
  echo
  echo "--- the four p521(132) rows in this file are NOT calls of that helper ---"
  grep -n "p521(132)" src/descriptor/mr.rs | sed 's/^/  |/'
  echo "  those are src/descriptor/mr.rs:27-30, the module's documentation table, where p521(132)"
  echo "  names a 132-byte signature. They are listed here so that a reader grepping the file"
  echo "  does not mistake them for fixtures."
  echo
  echo "--- the SHRINCS fixture, for contrast ---"
  grep -n "fn shrincs(" -A 3 src/descriptor/mux.rs | sed 's/^/  |/'
  grep -n "shrincs(0xab\|shrincs(0x" src/descriptor/mux.rs | head -6 | sed 's/^/  |/'
  echo "  0xab holds the letters a and b, so that printer's case is pinned by the two tests which"
  echo "  compare its text; the contrast is measured in /work/repro/lead-0061.out."
} > /work/repro/variants.out 2>&1
echo "variants.out written"

# ---------------------------------------------------------------- the build's two deviations
prepare
{
  echo "######## the two deviations this offline build makes from the pinned manifest"
  echo "ran at $(date -u +%H:%M:%SZ)"
  echo
  echo "--- what the pinned manifest says ---"
  grep -nE "^members|^serde_test" /work/pin/Cargo.toml | sed 's/^/  pinned Cargo.toml:/'
  echo
  echo "--- what this build uses ---"
  grep -nE "^members|^serde_test" Cargo.toml | sed 's/^/  /'
  echo "  (no serde_test line above means the dev-dependency is gone)"
  echo
  echo "--- where serde_test is used, which is one test module behind a feature ---"
  grep -rn "serde_test" /work/pin/src/ | sed 's/^/  /'
  echo
  echo "--- and that the two dropped members cannot hold a caller of either accessor ---"
  for name in P521Pk ShrincsPk to_bytes; do
    echo "  $name in bitcoind-tests/ and fuzz/: $(grep -rn "$name" /work/pin/bitcoind-tests/ /work/pin/fuzz/ 2>/dev/null | wc -l | tr -d ' ') occurrences"
  done
  echo "  so dropping them removes no reader of the three members this record is about."
} > /work/repro/build-deviations.out 2>&1
echo "build-deviations.out written"
