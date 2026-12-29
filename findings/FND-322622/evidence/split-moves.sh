#!/bin/sh
# Each move of the hunt into an output file of its own, so that a reader can take any one line of
# the Method to the run behind it. The harness is one file; the moves are groups of its tests, and
# each group is run on its own here against a fresh copy of the pinned tree.
set -u

prepare() {
  rm -rf /build/mv
  cp -a /work/pin /build/mv
  cd /build/mv || exit 1
  export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
  sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
  sed -i '/^serde_test = /d' Cargo.toml
  cp /work/repro/p2mr_commitment.rs tests/p2mr_commitment.rs
  cp /work/repro/p521_codec.rs tests/p521_codec.rs
}

run_group() {
  out="$1"; title="$2"; shift 2
  {
    echo "######## $title"
    echo "ran at $(date -u +%H:%M:%SZ) against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
    echo
    for t in "$@"; do
      cargo test --offline --jobs 3 --test p2mr_commitment -- --nocapture --exact "$t" 2>&1 \
        | grep -vE "^\s*(Compiling|Finished|Running)|^warning|^$|^ *\||^ *=|^help|^[0-9]+ \|" | head -40
      echo
    done
  } > "/work/repro/$out" 2>&1
  printf "  %-34s %s\n" "$out" "$(grep -c '^test result: ok' "/work/repro/$out") groups ok"
}

prepare
run_group move2-limits.out \
  "move 2: the gate with its settings at their limits" \
  every_value_of_the_control_byte every_branch_length_to_one_past_the_maximum
run_group move3-documented.out \
  "move 3: the four refusals the gate's documentation promises" \
  the_documented_none_conditions
run_group move5-two-implementations.out \
  "move 5: the Merkle root recomputed independently of the function under test" \
  the_root_recomputed_here_agrees_with_the_function
run_group move6-fuzz.out \
  "move 6: 1200 generated control blocks" \
  generated_control_blocks
run_group move9-bounded.out \
  "move 9: the inputs that reach the root comparison, enumerated and taken to their boundaries" \
  a_root_that_agrees_on_its_first_half_is_refused \
  a_single_leaf_tree_is_refused_even_when_its_root_is_the_leaf \
  a_branch_one_past_the_maximum_depth_is_refused_even_when_its_root_matches
run_group move13-misuse.out \
  "move 13: the gate called as a careless or hostile caller would call it" \
  malformed_control_blocks_are_refused \
  the_script_the_commitment_proves_is_not_checked_to_be_a_leaf_template

# The Reach, Variants and Refute runs used to live here and clobbered the better ones
# written by fix-runs.sh and refute.sh, which gate their conclusions on cargo's own exit
# status. They were removed from this file so that it writes the six move outputs only.
