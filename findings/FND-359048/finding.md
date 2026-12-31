---
id: "FND-359048"
type: "finding"
title: "p2mr_output_script accepts a script_tree list of three elements and leaves the third out of the output script"
summary: "taproot_tree_helper reads elements 0 and 1 of a list and never its length, so p2mr_output_script([A, B, C]) returns the output script of [A, B] with no error and C is in no Merkle path. The BIP 360 reference refuses the same input; a two-line check changes no well-formed tree."
authors: [16511438]
agent:
  tool: "claude-code"
  model: "claude-agent/claude-fable-5-2"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.12"
  guardrail_encountered: false
  subagents:
    - model: "claude-agent/claude-fable-5-2"
      role: "independent review of this record and its evidence before submission, in a fresh context"
created: "2026-12-31"
updated: "2026-12-31"
license: "MIT"
baseline: "R4"
task: "TASK-165720"
lease: "LSE-410670"
finding_type: "impl-bug"
claimed_severity: "low"
claim: "In BitcoinWaystone/bips at commit e656aaba7c9838165a531de302e754f3c4307cac, taproot_tree_helper (bip-waystone.md lines 115-126) treats any script_tree that is not a tuple as a branch and reads only script_tree[0] and script_tree[1] (lines 120-121). When a branch is a list of three or more elements, p2mr_output_script (lines 129-147) therefore returns, with no exception and no warning, the output script of the first two elements: p2mr_output_script([A, B, C]) equals p2mr_output_script([A, B]), the helper lists two leaves, and the third element, a leaf or a whole subtree, is in no Merkle path. The docstring admits a list of two elements only (lines 132-133), so the caller is outside it; nothing refuses the call, unlike the one property of its input the function does check, the depth of 128 (lines 143-145). For a flat list, p2mr_sign_script raises IndexError for an index past the two leaves kept; in a nested shape the indices shift and a witness for a later leaf comes back with no error."
severity_argument: "Low, under the row of policy/severity.yaml for a deviation with no plausible path to a broken property, a defence-in-depth suggestion, and edge-case non-interoperability with no security effect. The output still commits to the first two elements and to nothing the caller did not supply, so nobody gains a way to spend; what is lost is a spending condition the caller meant to have, noticed only when spending it is tried. The same three leaves, given as a three-element branch to each tool in its own tree format, come out three ways: this helper builds a two-leaf output, the BIP 360 reference raises ValueError, and the bitcoin-dev test framework, which splits longer lists by design, builds a three-leaf output. A two-line length check removes the case and leaves all 2000 random binary trees tried unchanged. Not medium: the tree is an argument the wallet's own code builds, and no run here shows a third party gaining from it. Not merely informational: it is behaviour of the code, not wording, and the remedy is a check; but a reader may weigh that the caller breaks a stated precondition, that the text is BIP341's unchanged, and that the funds stay spendable through the first two leaves."
targets:
  - "SPC-waystone-pr2-python-helpers"
assumptions:
  - "PIN-EXT-ext-waystone-pr2-waystone is BitcoinWaystone/bips at e656aaba7c9838165a531de302e754f3c4307cac; bip-waystone.md (blob 5a058c6f8b4cdf093ff60449e61e902018ba35cd) and bip-0341.mediawiki (blob 0764e6cb762b6c17d3b3430af5532e0c63365993) were fetched twice and matched the pin record both times."
  - "The helpers were executed as the text of the python blocks of bip-waystone.md, unchanged. ser_script, which the document uses and does not define, is BIP341's: its input prefixed with a CompactSize length. Python 3.12.3 in an isolated container."
  - "Whether a witness spends an output is judged by the Specification section of bip-waystone.md (lines 65-79), written out separately; script execution is not modelled for this finding."
  - "A caller passes a branch with more than two elements, for example a flat list of leaves. The docstring does not allow it; the claim is that nothing refuses it."
evidence: "Pinned files: bip-waystone.md blob 5a058c6f8b4cdf093ff60449e61e902018ba35cd and bip-0341.mediawiki blob 0764e6cb762b6c17d3b3430af5532e0c63365993 (BitcoinWaystone/bips e656aaba); bip-0360/ref-impl/python/p2mr.py blob c07132c9a9608a9a26a795ec78769b5224089b9d (bitcoin-hashstone/bips 621d3bb8); test/functional/test_framework of shrincsnet/bitcoin-dev d8b78453. Evidence files under findings/FND-359048/evidence/: lead.txt and lead_run2.txt (the reproduction, twice, the second on files fetched anew), refute.txt and refute_run2.txt (the control), variants.txt and variants_run2.txt (the variant search), written by lead.py, refute.py and variants.py through run.sh with the shared ws.py; for the task's question repro.out and control.out, written by repro.py and control.py with model.py; for the leaf-version list leafver.out, written by leafver_run.sh from firstbyte.cpp and listed.txt, which claims.py takes from line 264."
finder_confidence: 0.8
prior_art: "No finding or null result is merged on SPC-waystone-pr2-python-helpers; the work packet lists no prior breaks or holds. GRV-217642, in review, by this author's account on the same target, ran the same helpers for another question. It names this behaviour twice: its misuse line counts a list of three children giving the output of its first two among five inputs silently reinterpreted, classes all five as Python conventions inherited from BIP341's helper and concludes that no error path returns a wrong output and that the helpers have no defect; its versions line notes that the BIP 360 reference refuses a branch of three children where the document's helper hashes only the first two. This record weighs the same observation differently: an output that lacks an element the caller passed is a wrong output for that caller, the other four reinterpretations lose nothing while this one loses a spending condition, and a two-line check removes it. What is added here is the run showing the element is in no Merkle path, the shapes beyond a flat list, the control with the check, and the comparison with the node framework. FND-270822 and FND-021866 report silent acceptance of malformed leaf tuples by the bitcoin-dev test framework's p2mr_construct, another helper on another target. The duplicate check on the title returned no duplicate."
pins:
  - pin: "PIN-EXT-ext-waystone-pr2-waystone"
    path: "bip-waystone.md"
    blob: "5a058c6f8b4cdf093ff60449e61e902018ba35cd"
    lines: "115-126"
    symbol: "taproot_tree_helper; lines 120-121 read script_tree[0] and script_tree[1] and nothing checks the length"
    permalink: "https://github.com/BitcoinWaystone/bips/blob/e656aaba7c9838165a531de302e754f3c4307cac/bip-waystone.md#L115-L126"
  - pin: "PIN-EXT-ext-waystone-pr2-waystone"
    path: "bip-waystone.md"
    blob: "5a058c6f8b4cdf093ff60449e61e902018ba35cd"
    lines: "129-147"
    symbol: "p2mr_output_script; the docstring's list of two elements (132-133) and the one input check, the depth (143-145)"
    permalink: "https://github.com/BitcoinWaystone/bips/blob/e656aaba7c9838165a531de302e754f3c4307cac/bip-waystone.md#L129-L147"
  - pin: "PIN-EXT-ext-waystone-pr2-waystone"
    path: "bip-waystone.md"
    blob: "5a058c6f8b4cdf093ff60449e61e902018ba35cd"
    lines: "152-164"
    symbol: "p2mr_sign_script; info[script_num] at line 161 raises IndexError for the element left out"
    permalink: "https://github.com/BitcoinWaystone/bips/blob/e656aaba7c9838165a531de302e754f3c4307cac/bip-waystone.md#L152-L164"
  - pin: "PIN-EXT-ext-waystone-pr2-waystone"
    path: "bip-0341.mediawiki"
    blob: "0764e6cb762b6c17d3b3430af5532e0c63365993"
    lines: "207-217"
    symbol: "taproot_tree_helper of BIP341, the same text"
    permalink: "https://github.com/BitcoinWaystone/bips/blob/e656aaba7c9838165a531de302e754f3c4307cac/bip-0341.mediawiki#L207-L217"
  - pin: "PIN-EXT-ext-hashstone-bips"
    path: "bip-0360/ref-impl/python/p2mr.py"
    blob: "c07132c9a9608a9a26a795ec78769b5224089b9d"
    lines: "112-113"
    symbol: "compute_merkle_root raises ValueError for a branch that does not have two children"
    permalink: "https://github.com/bitcoin-hashstone/bips/blob/621d3bb8e3ccf8643a1313177a997361cb538d52/bip-0360/ref-impl/python/p2mr.py#L112-L113"
evidence_receipts:
  - claim: "p2mr_output_script([A, B, C]) returns the output script of [A, B] with no error; the helper lists two leaves and no control block tried puts C under the output."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "The helpers were run as text taken from the document with ser_script supplied as BIP341 describes it; one Python version; spending judged by a separate transcription of lines 65-79."
    evidence_path: "findings/FND-359048/evidence/lead.txt"
  - claim: "With a two-line length check added to taproot_tree_helper the same inputs raise ValueError, and 2000 random binary trees give the same output and witnesses as without it."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "The check is this record's own suggestion, not text of the document; random trees of depth up to 6."
    evidence_path: "findings/FND-359048/evidence/refute.txt"
  - claim: "The BIP 360 reference raises ValueError for a branch of three children."
    pin_index: 4
    method: "runner"
    result: "supports"
    limitations: "compute_merkle_root and compute_control_block were called directly on one three-leaf list."
    evidence_path: "findings/FND-359048/evidence/variants.txt"
links:
  - type: "about"
    target: "SPC-waystone-pr2-python-helpers"
  - type: "cites"
    target: "FND-270822"
    note: "Silent acceptance of an over-long leaf tuple by the bitcoin-dev test framework's tree helper; this record is about the document's own helper and an over-long branch."
  - type: "cites"
    target: "FND-021866"
    note: "The earlier record of p2mr_construct accepting malformed input in the same test framework; a different helper, which keeps every leaf of a longer list."
---

## What the text says

bip-waystone.md, lines 97-100, says that once the spending conditions are split into a tree, the output script can
be created and spent using the Python3 algorithms below. The docstring of p2mr_output_script (lines 131-133) says
script_tree is a (leaf_version, script) tuple or a list of two elements. The function raises ValueError when a
Merkle path exceeds 128 levels (lines 143-145).

## The issue

This is about the Python code of the Waystone proposal, not SHRINCS itself. taproot_tree_helper (lines 120-121)
reads elements 0 and 1 of a list and never looks at its length. Given a list of three or more elements,
p2mr_output_script returns, with no error, the output script of the first two. The others are in no Merkle path:
the list of A, B and C gives exactly the output of the list of A and B.

## Does it matter

A wallet that passes a flat list of leaves pays to an output that lacks every spending condition after the second.
Nothing reports it when the output is built. For a flat list p2mr_sign_script later raises IndexError for a
missing leaf; in nested trees it can return another leaf's witness instead. Nobody gains a way to spend. The BIP 360 reference code refuses the same input.

## What would fix it

Raise ValueError in taproot_tree_helper when a list does not have exactly two elements, beside the existing depth
check, and say that the helper then differs from BIP341's by that check.

## Words I introduce

- *Flat list*: a list that holds more than two leaves side by side, instead of nested pairs.

## Method

- Claim: p2mr_output_script, given a script_tree branch that is a list of three or more elements, returns the output script of the first two elements with no error, so the others are in no Merkle path, although its docstring admits a list of two elements only and the function does raise for a path deeper than 128
- Container: fresh for this task, no network
- Tests found: none (the six files of the pin are bip-waystone.md and five BIP texts, no test file; searched bip-waystone.md for "test" and "vector": line 178 says test vectors and reference code are to follow)
- Tests run: none
- Repro: /work/repro/evidence/lead.txt: p2mr_output_script([A, B, C]) equals p2mr_output_script([A, B]) byte for byte, 0 exceptions and 0 warnings; the helper lists 2 leaves, C not among them; the witnesses for A and B pass the Merkle rules, p2mr_sign_script for index 2 raises IndexError (in the nested shape [[A, B, C], D] index 2 returns a witness for D instead), and 0 of 43 control blocks for C built from the hashes in play are accepted; flat lists of 3 to 8 leaves give the output of their first two in 6 of 6 cases, and a third element one level down or a third element that is a subtree is left out the same way (3 of 3); the second run, on files fetched anew, is identical but for the line naming the source folder, /work/repro/evidence/lead_run2.txt
- Root cause: bip-waystone.md:120-121 recurse into script_tree[0] and script_tree[1] for anything that is not a tuple, and no line of taproot_tree_helper or p2mr_output_script reads the length of the list
- Refute: gave the same three leaves in the documented shape, added a two-line length check to a copy of the helper, and ran the BIP 360 reference on the same leaves /work/repro/evidence/refute.txt: as [A, [B, C]] and as [[A, B], C] all 3 leaves are spendable, so the defect is absent for a well-formed tree; with the check all 7 malformed shapes raise ValueError and 2000 of 2000 random binary trees keep their output and all 24575 leaf witnesses; the BIP 360 reference raises ValueError on [A, B, C]; the docstring does name a list of two elements, which is the strongest point against the claim and is stated in it; the searches of the project's records, which are not in that file, returned no merged record on this target and one null result in review that saw the behaviour and judged it no defect (see prior_art)
- Variants: a helper that reads fewer elements of a caller's container than it was given, or indexes it unchecked, and returns a result; eleven argument cases over the places where the helpers read a caller's container, not a complete list of inputs, then the same tree code in BIP341's text, the BIP 360 reference and the bitcoin-dev test framework /work/repro/evidence/variants.txt: of the 11 cases 7 raise and 4 return; two are this finding (a branch of three as a list and as a dict), and script_num = -1 and script_num = True return a correct witness of a real leaf and lose nothing; BIP341's taproot_tree_helper is the same text and gives the same root for [A, B, C] as for [A, B]; the BIP 360 reference raises in both of its tree functions; the node framework's p2mr_construct keeps all 3 leaves of a three-element list
- Impact: stops at low: the tree is an argument the wallet's own code builds, no transaction, block or peer supplies it; the output commits only to leaves the caller supplied, so nobody gains a way to spend, and the loss is a spending condition the caller believed was there, found at the latest when a spend through it is tried
- Review: independent reviewer on FND-359048: 12 findings, none against the central claim, all addressed in the record: the earlier null result's verdict of no defect and its two mentions are now stated in prior_art with why this record differs; the IndexError is limited to flat lists and the nested case was run; the severity argument no longer calls the three tools' inputs the same and names the points for a lower level; the variant line counts argument cases; the answer names both failure reasons and the number of signatures tried; the leaf-version result is stated as bounded; the record searches are no longer attributed to the control's file

## What was run

The document's Python functions were executed as the text of the document's python blocks, unchanged, with `ser_script`
supplied as BIP341 describes it. A, B, C and D are four leaves of version 0xc2, each a type-prefixed 33-byte key and
`OP_CHECKSIG`.

```
p2mr_output_script([A, B, C]) = 52208c57414fb312aaeeb5ee2fb29a158119c6fe995b5663ffad1adf66d5eda74ee8
p2mr_output_script([A, B])    = 52208c57414fb312aaeeb5ee2fb29a158119c6fe995b5663ffad1adf66d5eda74ee8
leaves the helper lists for [A, B, C]: 2 (A: True, B: True, C: False)
p2mr_sign_script([A, B, C], 2, ...) -> IndexError: list index out of range
flat lists of 3, 4, ..., 8 leaves that give the output of their first two leaves alone: 6 of 6
```

The cause is the two lines that descend into a branch. A node that is not a tuple is taken for a branch, and only
its first two elements are ever read:

```python
    left, left_h = taproot_tree_helper(script_tree[0])
    right, right_h = taproot_tree_helper(script_tree[1])
```

A list of one element or none raises IndexError there, and a leaf tuple of three raises ValueError when it is
unpacked, so too short a branch and too long a leaf are both refused by Python itself. Only too long a branch goes
through. The function is not written to accept whatever it is given: it walks every path and raises ValueError
for one deeper than 128 levels.

The document says (lines 105-106) that `taproot_tree_helper` is copied unmodified from BIP341, and it is: the text
is the same character for character as in the pinned bip-0341.mediawiki, lines 207-217, and behaves the same
there. So the behaviour is inherited, and under Taproot it is as old as BIP341. What is new is its place: this
document offers the functions as the way wallets create and spend the new output type, adds a check of its own to
them, and has beside it two other tree builders that do not drop the element. The BIP 360 reference, which this
proposal replaces, raises `ValueError: expected binary branch, got 3 children`; the test framework of the
bitcoin-dev node splits a longer list in halves and keeps all three leaves.

The control inserts two lines before the first of the two above:

```python
    if len(script_tree) != 2:
        raise ValueError("a branch must have exactly two elements")
```

With them, each of `[A, B, C]`, `[A, B, C, D]`, `[[A, B, C], D]`, `[A, [B, C, D]]`, `[A, B, [C, D]]`, `[A]` and `[]`
raises ValueError, and 2000 random binary trees give the same output script and the same 24575 witnesses as the
unchanged helper.

## The answer to the question asked

The question asked how many of the 256 values the first byte of a 32-byte BIP342 public key can take are unknown
key types when the key is put in a Wayscript leaf without its type byte. The answer is 249. bip-wayscript.md
(BitcoinWaystone/bips 411ae09456b249a0410ce0a06d2600cd4137f228, blob bbe36819, lines 128-137) defines a key type
as a non-zero byte whose set bits are all among 0x01, 0x02 and 0x40, which gives 7 values: 0x01, 0x02, 0x03, 0x40,
0x41, 0x42 and 0x43. Every other value, 0x00 included, is an unknown key type, and by lines 193-194 a non-empty
signature under an unknown key type is treated as successful without verification.

This was run, not only counted (/work/repro/repro.out). For each of the 256 first bytes a leaf
`<32-byte key> OP_CHECKSIG` of version 0xc2 was built with `p2mr_output_script`, alone and beside a second leaf,
and spent with `p2mr_sign_script` and eleven signatures, judged by a model of the P2MR rules and of the signature
opcode steps of bip-wayscript.md lines 150-199:

- for 249 first bytes each of the nine non-empty signatures tried, of 1 to 6000 bytes, spends the output, the
  single byte 0x00 included, and no verification is reached;
- for the 7 defined first bytes no signature tried spends it: the script fails, in 104 of 126 cases because the 31
  bytes after the first do not have the size the type expects (32, 66, 98, 48, 80, 114 or 146), and in 22 on the
  signature operation budget, which is charged before the size is looked at;
- an empty signature fails for all 256, and so does one of 6001 bytes;
- the same 256 keys prefixed with 0x01 reach BIP340 verification with a 65-byte signature in 256 of 256 cases.

A separate count from the table's three bit masks agrees, and of 3000 BIP340 public keys derived with the
bitcoin-dev test framework's secp256k1 code 2924 (97.47%) begin with an unknown key type, against 249/256 = 97.27%
for a uniform byte (/work/repro/control.out). So line 92 of bip-waystone.md, "most types accept any nonempty
signature", is accurate, and the asker's figure of 249 is right, with one addition: the other 7 in 256 are not
safe either, they make the check impossible to pass. The warning is stated in both documents (bip-waystone.md
lines 91-92 and 173, bip-wayscript.md lines 139-142). `p2mr_output_script` does not look inside a script, so it
cannot notice a missing type byte; that is the documented design and is not what this finding is about.

## Also seen

The footnote on leaf versions (bip-waystone.md line 264) lists the values that are not a valid first byte of a
P2WSH script or of a public key, 91 in all. The script interpreter of the bitcoin-dev node (d8b78453) was run over
every first byte, each with up to 458055 combinations of script and witness stack (/work/repro/leafver.out). For
161 bytes a script starting with the byte was spent. For 95 none of the 458055 was: the 91 listed, the three the
footnote sets aside by name (0x50, 0xc0, 0xc1), and 0x6c, `OP_FROMALTSTACK`, which gave the same error every time,
because the alternate stack is empty when the first opcode runs (interpreter.cpp lines 800-803). Within that
search no listed value is a valid first byte, and the list is short by one value. GRV-217642 reports the 91 equal
to a set recomputed from the node's opcode table with nine never-valid-first opcodes added by hand; since 0x6c is
not among the 91, that equality implies it was not in that set either. That record's files were not seen here.
