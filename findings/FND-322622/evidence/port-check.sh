#!/bin/sh
# The port list of this lease: each of the five findings read in full, then looked for in this
# pin's own code. What can be run here is run; what cannot is said to be unrunnable and why.
set -u
rm -rf /build/portchk
cp -a /work/pin /build/portchk
cd /build/portchk || exit 1
export CARGO_TARGET_DIR="$PWD/target"   # per-run, never the shared /build/target
sed -i 's|^members = \["bitcoind-tests", "fuzz"\]$|members = []|' Cargo.toml
sed -i '/^serde_test = /d' Cargo.toml
cp /work/repro/port_check.rs tests/port_check.rs
echo "######## the port list, against mr.rs blob $(git hash-object src/descriptor/mr.rs)"
echo "ran at $(date -u +%H:%M:%SZ)"
echo
echo "=== FND-050386, bdk-hashcover MrLeaf::satisfy picks short corrupt entries over valid signatures ==="
echo "  the same two functions are in this pin: lookup_mr_sig at src/psbt/mod.rs:283 and"
echo "  MrLeaf::satisfy at src/descriptor/mr.rs:624. Run against this pin in"
echo "  /work/repro/port-050386.out: the defect HOLDS here, and is already on the record for this"
echo "  pin as FND-261875 and FND-001018, so nothing is filed for it."
echo
echo "=== FND-160715 and FND-274838, run here ==="
cargo test --offline --jobs 3 --test port_check -- --nocapture 2>&1 \
  | grep -vE "^\s*(Compiling|Finished|Running)|^warning|^$|^ *\||^ *=|^help|^[0-9]+ \|" | head -24
echo
echo "=== FND-050113, bdk-hashcover P2MR PSBT signers honor any sighash type ==="
echo "  the subject is a signer. This crate has none: grep for its functions finds nothing."
grep -rn "fn sign_shrincs\|fn sign_ecc\|fn psbt_sighash_type" src/ | sed 's/^/    /'
echo "  (nothing above) It also never chooses a sighash type. Every mention of sighash_type in"
echo "  the whole of src/, nothing cut:"
grep -rn "sighash_type" src/ | sed 's/^/    /'
echo "  Read in place, those fall into three groups and none of them is a signer choosing a type:"
echo "    - src/psbt/mod.rs:409-416, :849-850, :867-868 and src/interpreter/mod.rs:221-269 read the"
echo "      type a signature or the PSBT input already carries and compare against it;"
echo "    - src/plan.rs:1184, :1225 and src/policy/compiler.rs:157 are placeholders and a weight"
echo "      estimate, which never reach a signature that is produced;"
echo "    - the rest, src/miniscript/mod.rs:1290, :1421, src/interpreter/mod.rs:1096, :1109,"
echo "      src/descriptor/mux.rs:762, src/descriptor/mod.rs:1337, :1603, :1607 and"
echo "      src/policy/compiler.rs:1401, are test fixtures building a signature with All or Default."
echo "  So this crate carries no code that signs, and so none that chooses the type it signs under,"
echo "  which is what FND-050113 is about; what it does with a type the PSBT already declares is a"
echo "  different question and is not what that record reports."
echo "  so there is nothing of that defect to find in this pin's code."
echo
echo "=== FND-003257, the state management guide gives no rule for multi-round signing ==="
echo "  the subject is documentation of the protocol, not this crate. Every .md file in the pinned"
echo "  tree, so that a reader can see there is no state-management guide among them:"
find . -name "*.md" | sort | sed 's/^/    /'
echo "  so the defect cannot be present in this pin's code."
