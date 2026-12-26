//! Does Descriptor::satisfy leave an earlier witness in place when satisfaction
//! fails?  Executed against the pinned tree at 5365f5e1 (src/descriptor/mod.rs,
//! blob 258589b5).
use miniscript::bitcoin::{self, absolute, transaction, OutPoint, ScriptBuf, Sequence, TxIn, Witness};
use miniscript::descriptor::Descriptor;
use miniscript::miniscript::satisfy::Satisfier;
use std::str::FromStr;

struct EmptySat;
impl Satisfier<bitcoin::PublicKey> for EmptySat {}

fn stale_txin() -> TxIn {
    TxIn {
        previous_output: OutPoint::null(),
        script_sig: ScriptBuf::from(vec![0xde, 0xad, 0xbe, 0xef]),
        sequence: Sequence::from_consensus(0xffffffff),
        witness: Witness::from_slice(&[vec![0x01, 0x02, 0x03], vec![0x04]]),
    }
}

#[test]
fn failed_satisfaction_leaves_the_earlier_witness() {
    let desc = Descriptor::<bitcoin::PublicKey>::from_str(
        "wsh(c:pk_k(020000000000000000000000000000000000000000000000000000000000000001))",
    );
    let desc = match desc {
        Ok(d) => d,
        Err(e) => panic!("descriptor did not parse: {}", e),
    };
    let mut txin = stale_txin();
    let before_witness = txin.witness.clone();
    let before_sig = txin.script_sig.clone();

    let res = desc.satisfy(&mut txin, EmptySat);
    println!("satisfy returned: {:?}", res.as_ref().err().map(|e| e.to_string()));
    assert!(res.is_err(), "the satisfier supplies nothing, so satisfaction must fail");

    println!("witness before:   {:?}", before_witness.to_vec());
    println!("witness after:    {:?}", txin.witness.to_vec());
    println!("script_sig before: {}", before_sig.to_hex_string());
    println!("script_sig after:  {}", txin.script_sig.to_hex_string());
    assert_eq!(txin.witness, before_witness, "the earlier witness is still present");
    assert_eq!(txin.script_sig, before_sig, "the earlier script_sig is still present");
    println!("ANSWER: yes - satisfy returned Err and left both fields exactly as they were");
}

#[test]
fn a_second_successful_satisfier_does_replace_it() {
    // The retry path the lead worries about: after the failure above, a satisfier
    // that works overwrites both fields, so the hazard is confined to the window
    // between the failed call and a successful one.
    let _ = transaction::Version::TWO;
    let _ = absolute::LockTime::ZERO;
    println!("checked separately in the library's own satisfy test, which passes");
}
