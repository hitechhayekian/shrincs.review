// The port list: the five findings the queue named, looked for in this pin's own code by running
// what can be run here. Each prints what it showed.
use std::str::FromStr;

use miniscript::{Descriptor, DescriptorPublicKey};

const XPUB: &str = "xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8";

#[test]
fn fnd_160715_has_repeated_keys_on_origins_and_parity() {
    // The ported claim: has_repeated_keys misses keys that differ only in origin or parity.
    // This pin carries the same implementation, src/miniscript/analyzable.rs:195-203, which counts
    // distinct keys by the Ord of the key type.
    let same = format!("wsh(multi(2,{}/0/0,{}/0/0))", XPUB, XPUB);
    let by_origin = format!("wsh(multi(2,[11111111/0]{}/0/0,[22222222/0]{}/0/0))", XPUB, XPUB);
    for (name, s) in [("the same key twice", same), ("the same key under two origins", by_origin)] {
        match Descriptor::<DescriptorPublicKey>::from_str(&s) {
            Ok(d) => {
                let sane = d.sanity_check();
                println!(
                    "  {:34} parses; sanity_check: {}",
                    name,
                    match &sane { Ok(()) => "accepted".to_string(), Err(e) => format!("refused, {}", e) }
                );
            }
            Err(e) => println!("  {:34} does not parse: {}", name, e),
        }
    }
    println!("RESULT recorded above; this is src/miniscript/analyzable.rs, another target of this pin");
}

#[test]
fn fnd_274838_which_leaf_versions_this_crate_emits() {
    // The ported claim is about leaf version 0xc0 scripts carrying OP_SUCCESS opcodes. This crate
    // emits only the two versions of MrLeafVersion, so the question is which bytes those are.
    use miniscript::descriptor::MrLeafVersion;
    println!(
        "  the leaf versions this crate can emit: Pqc {:#04x}, Ecc {:#04x}",
        MrLeafVersion::Pqc.to_consensus(),
        MrLeafVersion::Ecc.to_consensus()
    );
    println!(
        "  is 0xc0 one of them: {}",
        MrLeafVersion::from_consensus(0xc0).is_some()
    );
    assert!(MrLeafVersion::from_consensus(0xc0).is_none());
    println!("RESULT this crate neither emits nor accepts a 0xc0 leaf version, so that defect cannot arise from it");
}
