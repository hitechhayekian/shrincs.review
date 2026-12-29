// The port of FND-050386, which reports on a fork of this crate that a short or empty proprietary
// entry displaces a valid signature in MrLeaf::satisfy and that finalization then wipes the real
// one. The same two functions are in the pinned tree, so the claim is put to it here by running.
//
// Each test prints the witness it got, so the output says what happened and not only that an
// assertion held.
use std::str::FromStr;

use miniscript::bitcoin::psbt::Psbt;
use miniscript::bitcoin::taproot::TapLeafHash;
use miniscript::bitcoin::{
    absolute::LockTime, transaction::Version, Amount, OutPoint, Transaction, TxIn, TxOut,
};
use miniscript::descriptor::{DefiniteDescriptorKey, MrLeaf, MrLeafVersion};
use miniscript::psbt::{PsbtExt, PsbtInputExt};
use miniscript::{Descriptor, DescriptorPublicKey};

fn hex(bytes: &[u8]) -> String {
    let mut s = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        s.push_str(&format!("{:02x}", b));
    }
    s
}

/// A two-leaf tree whose first leaf is `multi_mr(1, shrincs(A), shrincs(B))`: one signature of the
/// two is enough, which is where a shorter entry can displace a longer one.
const A: [u8; 48] = [1; 48];
const B: [u8; 48] = [2; 48];

fn descriptor() -> Descriptor<DefiniteDescriptorKey> {
    let s = format!(
        "mr({{multi_mr(1,shrincs({}),shrincs({})),pk_mr(p521({}))}})",
        hex(&A),
        hex(&B),
        hex(&[3u8; 66])
    );
    Descriptor::<DescriptorPublicKey>::from_str(&s)
        .expect("the descriptor parses")
        .at_derivation_index(0)
        .expect("it has no wildcard")
}

/// A PSBT spending that output, with the leaf scripts filled in by the crate itself.
fn psbt_for(desc: &Descriptor<DefiniteDescriptorKey>) -> Psbt {
    let spk = desc.script_pubkey();
    let mut psbt = Psbt::from_unsigned_tx(Transaction {
        version: Version::TWO,
        lock_time: LockTime::ZERO,
        input: vec![TxIn { previous_output: OutPoint::null(), ..Default::default() }],
        output: vec![TxOut { value: Amount::from_sat(1000), script_pubkey: spk.clone() }],
    })
    .expect("an unsigned transaction");
    psbt.inputs[0].witness_utxo = Some(TxOut { value: Amount::from_sat(2000), script_pubkey: spk });
    psbt.inputs[0]
        .update_with_descriptor_unchecked(desc)
        .expect("the descriptor's leaves go into the input");
    psbt
}

/// The multi_mr leaf of that tree, with its hash.
fn multi_leaf(desc: &Descriptor<DefiniteDescriptorKey>) -> (MrLeaf, TapLeafHash) {
    let mr = match desc {
        Descriptor::Mr(mr) => mr,
        _ => unreachable!(),
    };
    for info in mr.leaves() {
        if let Some(leaf) = MrLeaf::parse_script(&info.script, MrLeafVersion::Pqc) {
            if leaf.keys().len() == 2 {
                return (leaf, info.leaf_hash);
            }
        }
    }
    unreachable!("the tree has a two-key SHRINCS leaf")
}

/// Puts `sig` in the PSBT as the signature of the `n`th key of the leaf.
fn put_sig(psbt: &mut Psbt, leaf: &MrLeaf, lh: &TapLeafHash, n: usize, sig: Vec<u8>) {
    let key = leaf.keys()[n];
    psbt.inputs[0].proprietary.insert(key.psbt_sig_key(lh), sig);
}

fn finalize(psbt: &Psbt) -> Result<Psbt, String> {
    let secp = miniscript::bitcoin::secp256k1::Secp256k1::verification_only();
    psbt.clone().finalize(&secp).map_err(|e| format!("{:?}", e.1))
}

fn witness_of(psbt: &Psbt) -> Vec<Vec<u8>> {
    psbt.inputs[0]
        .final_script_witness
        .as_ref()
        .map(|w| w.iter().map(|i| i.to_vec()).collect())
        .unwrap_or_default()
}

fn describe(psbt: &Psbt) -> String {
    let w = witness_of(psbt);
    format!(
        "{} items, sizes {:?}, proprietary entries left {}",
        w.len(),
        w.iter().map(|i| i.len()).collect::<Vec<_>>(),
        psbt.inputs[0].proprietary.len()
    )
}

#[test]
fn a_real_signature_alone_is_used() {
    // The control: one real signature, no corrupt entry.
    let desc = descriptor();
    let (leaf, lh) = multi_leaf(&desc);
    let mut psbt = psbt_for(&desc);
    put_sig(&mut psbt, &leaf, &lh, 0, vec![0xAA; 548]);
    let done = finalize(&psbt).expect("the input finalizes");
    println!("  control, one 548-byte signature: {}", describe(&done));
    let w = witness_of(&done);
    assert!(
        w.iter().any(|i| i.len() == 548),
        "the real signature must be in the witness"
    );
    println!("RESULT the real signature is spent when nothing shorter is offered");
}

#[test]
fn a_zero_byte_entry_displaces_the_real_signature() {
    let desc = descriptor();
    let (leaf, lh) = multi_leaf(&desc);
    let mut psbt = psbt_for(&desc);
    // The same real signature, and an empty entry for the other key of the same leaf.
    put_sig(&mut psbt, &leaf, &lh, 0, vec![0xAA; 548]);
    put_sig(&mut psbt, &leaf, &lh, 1, Vec::new());
    let before = psbt.inputs[0].proprietary.len();
    let done = finalize(&psbt).expect("the input finalizes");
    println!(
        "  a 548-byte signature and one empty entry (proprietary entries before: {}): {}",
        before,
        describe(&done)
    );
    let w = witness_of(&done);
    let kept_real = w.iter().any(|i| i.len() == 548);
    println!(
        "  the real signature is in the witness: {}; the PSBT still holds it: {}",
        kept_real,
        done.inputs[0].proprietary.len() > 0
    );
    // This is the claim being ported. If the pinned crate behaves as the fork does, the empty
    // entry wins on size, the real signature is dropped, and finalization still reports success.
    assert!(
        !kept_real,
        "PORT DID NOT HOLD: the real signature survived an empty entry"
    );
    println!("RESULT the empty entry displaced the 548-byte signature and the input still finalized");
}

#[test]
fn a_one_byte_entry_displaces_the_real_signature_too() {
    let desc = descriptor();
    let (leaf, lh) = multi_leaf(&desc);
    let mut psbt = psbt_for(&desc);
    put_sig(&mut psbt, &leaf, &lh, 0, vec![0xAA; 548]);
    put_sig(&mut psbt, &leaf, &lh, 1, vec![0x00]);
    let done = finalize(&psbt).expect("the input finalizes");
    println!("  a 548-byte signature and one 1-byte entry: {}", describe(&done));
    let w = witness_of(&done);
    assert!(!w.iter().any(|i| i.len() == 548), "the real signature was kept");
    println!("RESULT a one-byte entry displaces it as well");
}

#[test]
fn the_shorter_of_two_real_signatures_is_used_which_is_the_documented_intent() {
    // The second control, which separates "shorter wins" from "invalid wins": two real
    // signatures of different sizes. Choosing the shorter is what the documentation promises.
    let desc = descriptor();
    let (leaf, lh) = multi_leaf(&desc);
    let mut psbt = psbt_for(&desc);
    put_sig(&mut psbt, &leaf, &lh, 0, vec![0xAA; 5777]);
    put_sig(&mut psbt, &leaf, &lh, 1, vec![0xBB; 548]);
    let done = finalize(&psbt).expect("the input finalizes");
    println!("  a 5777-byte and a 548-byte signature: {}", describe(&done));
    let w = witness_of(&done);
    assert!(w.iter().any(|i| i.len() == 548));
    assert!(!w.iter().any(|i| i.len() == 5777));
    println!("RESULT the shorter of two real signatures is used, as the documentation says");
}

#[test]
fn what_finalization_leaves_behind() {
    // Whether the real signature is still recoverable from the PSBT after finalization.
    let desc = descriptor();
    let (leaf, lh) = multi_leaf(&desc);
    let mut psbt = psbt_for(&desc);
    put_sig(&mut psbt, &leaf, &lh, 0, vec![0xAA; 548]);
    put_sig(&mut psbt, &leaf, &lh, 1, Vec::new());
    let before: Vec<usize> = psbt.inputs[0].proprietary.values().map(|v| v.len()).collect();
    let done = finalize(&psbt).expect("the input finalizes");
    let after: Vec<usize> = done.inputs[0].proprietary.values().map(|v| v.len()).collect();
    println!("  proprietary value sizes before finalization: {:?}", before);
    println!("  proprietary value sizes after finalization:  {:?}", after);
    println!(
        "  final witness: {:?}",
        witness_of(&done).iter().map(|i| i.len()).collect::<Vec<_>>()
    );
    assert!(before.contains(&548), "the real signature was in the PSBT");
    println!(
        "RESULT after finalization the PSBT holds {} proprietary entries and the 548-byte signature is {}",
        after.len(),
        if after.contains(&548) { "still there" } else { "gone" }
    );
}
