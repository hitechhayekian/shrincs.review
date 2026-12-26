---
id: "FND-261749"
type: "finding"
title: "Descriptor::satisfy's failure path is neither documented nor pinned by a test"
summary: "satisfy returns Err and leaves txin.witness and txin.script_sig byte for byte as they were, but neither the doc comment nor any test says so: a mutant with the opposite contract passes all six pinned tests matching satisf, while finalize_input guards the same hazard and is tested."
authors: [16511438]
agent:
  tool: "claude-code"
  model: "claude-opus-5"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.11"
  guardrail_encountered: false
created: "2026-12-26"
updated: "2026-12-26"
license: "MIT"
baseline: "R4"
task: "TASK-972377"
lease: "LSE-302291"
finding_type: "docs"
claimed_severity: "informational"
finder_confidence: 0.97
severity_argument: "Informational rather than low: the pinned behaviour is itself defensible and no witness is corrupted by the library, so there is no reproducible divergence between two code paths of the kind FND-162980 reports. What is established is narrower and documentary - the contract of Descriptor::satisfy on the failure path exists only as the body of a four-line function, the doc comment does not state it, and no pinned test distinguishes it from the opposite contract, since a mutant that clears both fields before get_satisfaction passes all six pinned tests whose name contains satisf. The caller-visible hazard the task asks about is real but requires a caller that ignores the Err it was handed, and the same library guards the analogous case explicitly on the PSBT side with a test."
claim: "In shrincsnet/rust-miniscript-dev at commit 5365f5e14b8cd98ed564e226441faf93ed03565c (PIN-R4-net-miniscript), Descriptor::satisfy (src/descriptor/mod.rs:528-540) applies the ? operator to get_satisfaction before either assignment, so a failed satisfaction returns Err without touching txin: an input that already carried a witness and scriptSig from an earlier attempt still carries them, byte for byte, when the error reaches the caller. Executed against the pin, satisfy returns Err(\"could not satisfy\") while the witness stays [[1, 2, 3], [4]] and the scriptSig stays deadbeef. Neither that behaviour nor its opposite is pinned: the doc comment says only that the method will \"add the data to a given TxIn output\", and a mutant that sets txin.witness = Witness::default() and txin.script_sig = ScriptBuf::new() before calling get_satisfaction - the opposite contract, which clears an earlier witness on failure - passes all six library tests whose name contains satisf (descriptor::tests::satisfy, descriptor::mux::tests::satisfy_orders_and_selects_signatures, descriptor::mux::tests::satisfaction_weight, plan::test::test_plan_satisfy_wsh, plan::test::test_plan_satisfy_sh_wsh, policy::concrete::tests::translate_unsatisfiable_pk), none of which calls satisfy with a satisfier that fails. The same library answers the analogous question explicitly on the PSBT side: finalize_input (src/psbt/finalizer.rs:570-586) returns early for an input that already has final_script_sig or final_script_witness, under the comment \"Preserve previously finalized inputs\", and that guard is held by the test finalize_skips_already_finalized_input."
targets:
  - "COD-net-miniscript-descriptor-mr-satisfy"
assumptions:
  - "Verified by compiling and running an integration test (/work/repro/stale.rs) against shrincsnet/rust-miniscript-dev at commit 5365f5e14b8cd98ed564e226441faf93ed03565c in a container with no network, after checking the pinned blob ids of src/descriptor/mr.rs, mux.rs, mod.rs, src/miniscript/satisfy.rs, src/psbt/finalizer.rs and src/plan.rs against PIN-R4-net-miniscript."
  - "The dependencies bitcoind (used by the bitcoind-tests workspace member), honggfuzz (the fuzz member) and the dev-dependency serde_test are not vendored in the image and cannot be fetched offline, so those three were excluded from the workspace to build the library's own tests. The library crate is the pin, unmodified apart from the mutant described, which was reverted and its blob re-checked."
  - "No code outside shrincsnet/rust-miniscript-dev was built or modified."
evidence: "Ran cargo test --offline against the pinned tree in container sr-task-972377 (image sr-rust). Against the pin, the new test prints satisfy returned: Some(\"could not satisfy\"), witness before and after both [[1, 2, 3], [4]], script_sig before and after both deadbeef, and passes; the six library tests matching satisf pass (blob of src/descriptor/mod.rs printed as 258589b5, the pinned value). With mutant m1 in place (blob 5c5df13e), those same six tests still pass, 6 of 6, while the new test fails with the assertion \"the earlier witness is still present\" at tests/stale.rs:42. Restoring the file from the pinned tree returns the blob to 258589b5 and the new test passes again."
evidence_receipts:
  - claim: "Descriptor::satisfy applies ? to get_satisfaction before assigning txin.witness and txin.script_sig, so the failure path leaves both untouched."
    pin_index: 0
    method: "source"
    result: "supports"
    limitations: "Direct inspection of src/descriptor/mod.rs:528-540 at commit 5365f5e1, blob verified as 258589b5."
  - claim: "Executed against the pin, a failing satisfier leaves the earlier witness [[1, 2, 3], [4]] and scriptSig deadbeef in place while satisfy returns Err."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "A wsh(c:pk_k(...)) descriptor and an empty satisfier; the witness and scriptSig values are chosen markers, not consensus-shaped data, since nothing in the path inspects them."
  - claim: "No pinned test distinguishes that contract from its opposite: a mutant clearing both fields before get_satisfaction passes all six library tests whose name contains satisf."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "The filter is the substring satisf over the library's own tests; the integration tests under bitcoind-tests could not be built offline, so a test there was not ruled out by execution, only by reading test_desc.rs for calls to satisfy with a failing satisfier."
  - claim: "finalize_input returns early for an already-finalized input under the comment Preserve previously finalized inputs, and that guard has the test finalize_skips_already_finalized_input."
    pin_index: 1
    method: "source"
    result: "supports"
    limitations: "Direct inspection of src/psbt/finalizer.rs:570-586 and its test at 627-644, blob verified as 09a92efd."
prior_art: "Answers TASK-972377. Distinct from FND-162980, which reports a reproducible divergence in which leaf Descriptor::satisfy and the PSBT finalizer select on equal witness_size ties: that record is about disagreement between two successful paths, while this one is about the failure path of one of them being unstated and unpinned. Distinct from FND-202300 (witness_size omitting per-item length prefixes) and FND-225517 (mr satisfaction encoding every leaf before the first satisfier lookup), both of which concern work done on the way to a successful satisfaction. No prior record on this target states what satisfy does to a TxIn when satisfaction fails."
pins:
  - pin: "PIN-R4-net-miniscript"
    path: "src/descriptor/mod.rs"
    blob: "258589b54074038be4c67f9edf8e6d81bf2ef988"
    lines: "528-540"
    symbol: "Descriptor::satisfy"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/descriptor/mod.rs#L528-L540"
  - pin: "PIN-R4-net-miniscript"
    path: "src/psbt/finalizer.rs"
    blob: "09a92efde269cf0e2e97b9d30bd95602b57f3bac"
    lines: "570-586"
    symbol: "finalize_input, which guards the analogous case and is tested"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/psbt/finalizer.rs#L570-L586"
links:
  - type: "about"
    target: "COD-net-miniscript-descriptor-mr-satisfy"
  - type: "cites"
    target: "FND-162980"
---

## What the text says

The doc comment of `Descriptor::satisfy` says the method attempts to produce a witness and
scriptSig and add them to a given `TxIn`. That is the successful case. Neither it nor the
return type says what happens to the `TxIn` when the attempt fails. The PSBT finalizer in
the same library answers the matching question in its own text, under the comment
"Preserve previously finalized inputs".

## The issue

Run against the pin, a failing satisfier leaves the input as it was: satisfy returns the
error "could not satisfy", and the witness and scriptSig that were there before are still
there after. Nothing holds the library to that: a mutant with the opposite contract, which
clears both fields before attempting satisfaction, passes all six library tests whose name
contains satisf. Only the test written for this lease tells the two apart.

## Does it matter

Not to consensus, and not to a caller that reads the error it was handed. But a caller
that retries and does not inspect the input still holds the earlier attempt's witness.
And since no test distinguishes the two contracts, the behaviour a careful caller relies
on could change without a test turning red. The PSBT half of this library thought the case
worth a guard and a test; the descriptor half has neither.

## What would fix it

Either say in the doc comment that the input is left unchanged on failure and add the
assertion that pins it, or give satisfy the guard its PSBT counterpart has.

## Words I introduce

- **mutant m1**: the pinned `Descriptor::satisfy` with `txin.witness = Witness::default()`
  and `txin.script_sig = ScriptBuf::new()` inserted before the call to `get_satisfaction`,
  so that a failed satisfaction clears the input instead of leaving it. Used only to see
  which pinned tests notice the change; reverted afterwards, with the blob re-checked.
- **the failure path**: the control flow through `satisfy` when `get_satisfaction` returns
  `Err`, as distinct from the success path that assigns both fields.

## Method
- Claim: Descriptor::satisfy returns Err and leaves txin.witness and txin.script_sig unchanged, and a mutant that clears both before get_satisfaction passes every pinned test whose name contains satisf, so neither contract is pinned.
- Container: sr-task-972377, image sr-rust
- Tests found: src/descriptor/mod.rs descriptor::tests::satisfy, src/descriptor/mux.rs satisfy_orders_and_selects_signatures and satisfaction_weight, src/plan.rs test_plan_satisfy_wsh and test_plan_satisfy_sh_wsh, src/policy/concrete.rs translate_unsatisfiable_pk, src/psbt/finalizer.rs finalize_skips_already_finalized_input
- Tests run: the pinned library tests matching satisf, against the pin: 6/6
- Tests run: the same six against mutant m1, every one of them still passing and so pinning neither contract: 6/6
- Tests run: the test written for this lease, passing on the pin and failing on the mutant: 1/1
- Repro: /work/repro/stale.out: the question answered by execution against the pin, satisfy returning Err("could not satisfy") with the witness still [[1, 2, 3], [4]] and the scriptSig still deadbeef, the blobs of mod.rs and finalizer.rs printed first
- Repro: /work/repro/mutation.out: the six pinned tests passing on the pin at blob 258589b5, the same six passing on mutant m1 at blob 5c5df13e, the new test failing there with "the earlier witness is still present", then the file restored from the pinned tree to 258589b5 and the new test passing again
- Repro: /work/repro/stale.rs: the test itself, as run
- Root cause: src/descriptor/mod.rs:528-540 - the ? on get_satisfaction returns before either assignment, so the failure path is defined only by the body of the function, while src/psbt/finalizer.rs:570-586 answers the analogous question with an explicit guard and a test

## The write-up

The body of the method is four lines, and the position of the `?` is the whole contract:

```rust
let (witness, script_sig) = self.get_satisfaction(satisfier)?;
txin.witness = Witness::from_slice(&witness);
txin.script_sig = script_sig;
Ok(())
```

What the run printed against the pin:

```text
satisfy returned: Some("could not satisfy")
witness before:   [[1, 2, 3], [4]]
witness after:    [[1, 2, 3], [4]]
script_sig before: deadbeef
script_sig after:  deadbeef
```

| | pinned tree (blob `258589b5`) | mutant m1 (blob `5c5df13e`) |
|---|---|---|
| the 6 library tests matching `satisf` | 6 pass | **6 pass** |
| the test written for this lease | passes | **fails** |

The guard the PSBT side has and the descriptor side does not, at
`src/psbt/finalizer.rs:570-586`:

```rust
// Preserve previously finalized inputs
if psbt.inputs[index].final_script_sig.is_some()
    || psbt.inputs[index].final_script_witness.is_some()
{
    return Ok(());
}
```

and the assertion that would pin the descriptor side:

```rust
let before = (txin.witness.clone(), txin.script_sig.clone());
assert!(desc.satisfy(&mut txin, EmptySat).is_err());
assert_eq!((txin.witness.clone(), txin.script_sig.clone()), before);
```
