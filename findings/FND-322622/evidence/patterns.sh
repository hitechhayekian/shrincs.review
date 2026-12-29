#!/bin/sh
# Move 12: the shapes earlier findings on this pin came from, looked for in the module this
# question sits in. Each is searched for, not reasoned about; what is found is then read.
set -u
cd /work/pin || exit 1
P="src/descriptor/mr.rs src/descriptor/mux.rs src/psbt/finalizer.rs src/psbt/mod.rs"
echo "######## move 12: the patterns, in $P"
echo "ran at $(date -u +%H:%M:%SZ)"
echo
echo "--- 1. a length or count kept in one byte, which can pass 255 ---"
grep -nE "as u8|u8::try_from|\bu8\b.*len\(\)|len\(\) as " $P | sed 's/^/  /'
echo "  (each hit is read below)"
echo
echo "--- 2. an index or offset taken from parsed input ---"
grep -nE "\[[a-z_]+ as usize\]|\[(first|b|byte|n)\]|chunks\(|split_at|split_first" $P | sed 's/^/  /'
echo
echo "--- 3. an empty element counted as a valid one ---"
grep -nE "is_empty\(\)|len\(\) == 0|unwrap_or_default|Some\(&\[\]\)" $P | sed 's/^/  /'
echo
echo "--- 4. a slice indexed by a constant, where a shorter input would panic ---"
grep -nE "\[[0-9]+\.\.\]|\[\.\.[0-9]+\]|\[[0-9]+\]" $P | sed 's/^/  /'
echo
echo "--- 5. arithmetic that can wrap or overflow on a length ---"
grep -nE "wrapping_|saturating_|checked_|\+ 32|\* 32|/ 32|% 32" $P | sed 's/^/  /'
echo
echo "--- 6. every public function of the gate's module that takes untrusted bytes ---"
grep -nE "^pub fn .*(&\[u8\]|&Script|&Witness)" $P | sed 's/^/  /'
