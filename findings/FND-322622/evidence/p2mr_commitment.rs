// The hunt on the code this lease's question sits in: what verify_p2mr_commitment accepts, which
// is the gate every P2MR leaf script read out of a PSBT must pass before the finalizer builds a
// witness from it. Each test prints what it measured, so the run says more than pass or fail.
//
//   misuse                  twelve malformed control blocks a careless or hostile caller can send
//   bounded                 all 256 values of the control byte, and every branch length to 130
//   generated               1200 generated control blocks
//   documented              the four conditions the function's own documentation says return None
//   two implementations     the Merkle root recomputed here, against the function's verdict
use std::str::FromStr;

use miniscript::bitcoin::hashes::Hash as _;
use miniscript::bitcoin::taproot::{TapLeafHash, TapNodeHash};
use miniscript::bitcoin::{Script, ScriptBuf};
use miniscript::descriptor::mr::{verify_p2mr_commitment, psbt_leaf_script_key, MR_MAX_DEPTH};
use miniscript::descriptor::Mr;
use miniscript::{Descriptor, DescriptorPublicKey};

fn shrincs(n: u8) -> String { hex(&[n; 48]) }
fn p521(n: u8) -> String { hex(&[n; 66]) }

fn hex(bytes: &[u8]) -> String {
    let mut s = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        s.push_str(&format!("{:02x}", b));
    }
    s
}

/// A three-leaf tree: one leaf at depth 1 and two at depth 2.
fn tree() -> Mr<DescriptorPublicKey> {
    let s = format!(
        "mr({{pk_mr(shrincs({})),{{pk_mr(hybrid({},{})),pk_mr(p521({}))}}}})",
        shrincs(1),
        shrincs(2),
        p521(3),
        p521(4)
    );
    match Descriptor::<DescriptorPublicKey>::from_str(&s).expect("a three-leaf mr() descriptor") {
        Descriptor::Mr(mr) => mr,
        _ => unreachable!("mr() parses to Descriptor::Mr"),
    }
}

#[test]
fn malformed_control_blocks_are_refused() {
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    let good = honest.control_block.clone();
    let script = honest.script.clone();

    // The honest spend first, so that the table below is measured against something that works.
    assert!(
        verify_p2mr_commitment(&spk, &script, &good).is_some(),
        "the honest control block must verify"
    );
    println!(
        "the honest control block: {} bytes, first byte {:#04x}, {} siblings",
        good.len(),
        good[0],
        (good.len() - 1) / 32
    );

    let mut cases: Vec<(&str, Vec<u8>)> = Vec::new();
    cases.push(("empty", Vec::new()));
    cases.push(("the control byte alone, no branch", vec![good[0]]));
    cases.push(("the lowest bit cleared", {
        let mut c = good.clone();
        c[0] &= 0xfe;
        c
    }));
    cases.push(("a branch one byte short", good[..good.len() - 1].to_vec()));
    cases.push(("a branch one byte long", {
        let mut c = good.clone();
        c.push(0);
        c
    }));
    cases.push(("a sibling of zeroes", {
        let mut c = good.clone();
        for b in c[1..].iter_mut() {
            *b = 0;
        }
        c
    }));
    cases.push(("one bit of the branch flipped", {
        let mut c = good.clone();
        c[1] ^= 1;
        c
    }));
    cases.push(("an unknown leaf version", {
        let mut c = good.clone();
        c[0] = 0xc0 | 1;
        c
    }));
    cases.push(("a branch of 129 siblings, one past MR_MAX_DEPTH", {
        let mut c = vec![good[0]];
        c.extend(std::iter::repeat(0u8).take(32 * (MR_MAX_DEPTH + 1)));
        c
    }));
    cases.push(("a branch of 128 siblings, the last allowed depth", {
        let mut c = vec![good[0]];
        c.extend(std::iter::repeat(0u8).take(32 * MR_MAX_DEPTH));
        c
    }));
    cases.push(("the branch doubled", {
        let mut c = good.clone();
        let tail = good[1..].to_vec();
        c.extend(tail);
        c
    }));
    cases.push(("the branch of another leaf of the same tree", {
        let mut c = vec![good[0]];
        c.extend(leaves[1].control_block[1..].iter().copied());
        c
    }));

    let mut refused = 0;
    for (name, cb) in &cases {
        let got = verify_p2mr_commitment(&spk, &script, cb);
        println!(
            "  {:52} {} bytes -> {}",
            name,
            cb.len(),
            if got.is_some() { "ACCEPTED" } else { "refused" }
        );
        assert!(got.is_none(), "{} must be refused", name);
        refused += 1;
    }
    println!("RESULT {} of {} malformed control blocks refused, none panicked", refused, cases.len());

    // The same twelve put through the proprietary key the PSBT would carry them in, to show that
    // the key is the control block unchanged and that nothing between the two inspects it.
    for (_, cb) in &cases {
        let key = psbt_leaf_script_key(cb);
        assert_eq!(key.key, *cb, "the proprietary key holds the control block as it is");
    }
    println!("and each is carried by psbt_leaf_script_key unchanged, {} of {}", cases.len(), cases.len());
}

#[test]
fn every_value_of_the_control_byte() {
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    let mut accepted = Vec::new();
    for first in 0u16..=255 {
        let mut cb = honest.control_block.clone();
        cb[0] = first as u8;
        if verify_p2mr_commitment(&spk, &honest.script, &cb).is_some() {
            accepted.push(first as u8);
        }
    }
    println!(
        "control bytes accepted for this leaf: {:?} of 256 (its own is {:#04x})",
        accepted.iter().map(|b| format!("{:#04x}", b)).collect::<Vec<_>>(),
        honest.control_block[0]
    );
    assert_eq!(
        accepted,
        vec![honest.control_block[0]],
        "exactly the leaf's own control byte may verify"
    );
}

#[test]
fn every_branch_length_to_one_past_the_maximum() {
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    let mut accepted = 0;
    let mut n = 0;
    for siblings in 0..=(MR_MAX_DEPTH + 2) {
        let mut cb = vec![honest.control_block[0]];
        cb.extend(std::iter::repeat(0u8).take(32 * siblings));
        n += 1;
        if verify_p2mr_commitment(&spk, &honest.script, &cb).is_some() {
            accepted += 1;
            println!("  a branch of {} zero siblings was ACCEPTED", siblings);
        }
    }
    println!(
        "RESULT branch lengths tried: {} (0 to {} siblings), accepted: {}",
        n,
        MR_MAX_DEPTH + 2,
        accepted
    );
    assert_eq!(accepted, 0, "no branch of zero siblings proves this leaf");
}

#[test]
fn generated_control_blocks() {
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    // A small deterministic generator, so that the run is the same every time.
    let mut state: u64 = 0x2026_1229_0001;
    let mut next = || {
        state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        (state >> 33) as u32
    };
    let mut accepted = 0;
    let cases = 1200;
    for i in 0..cases {
        let mut cb = honest.control_block.clone();
        match i % 4 {
            // a byte of the branch replaced
            0 => {
                let at = 1 + (next() as usize % (cb.len() - 1));
                cb[at] = next() as u8;
            }
            // the control byte replaced
            1 => cb[0] = next() as u8,
            // the branch grown by whole siblings
            2 => {
                let extra = 1 + (next() as usize % 4);
                for _ in 0..extra * 32 {
                    cb.push(next() as u8);
                }
            }
            // a wholly generated control block of a legal shape
            _ => {
                let siblings = 1 + (next() as usize % 4);
                cb = vec![honest.control_block[0]];
                for _ in 0..siblings * 32 {
                    cb.push(next() as u8);
                }
            }
        }
        if cb == honest.control_block {
            continue; // the generator rebuilt the honest one; not a case
        }
        if verify_p2mr_commitment(&spk, &honest.script, &cb).is_some() {
            accepted += 1;
            println!("  ACCEPTED a generated control block of {} bytes", cb.len());
        }
    }
    println!("RESULT generated control blocks: {}, accepted: {}", cases, accepted);
    assert_eq!(accepted, 0);
}

#[test]
fn the_documented_none_conditions() {
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];

    // 1. the output is not P2MR
    let not_p2mr = ScriptBuf::from_bytes(vec![0x51, 0x20, 0u8].into_iter().chain(std::iter::repeat(0u8).take(31)).collect());
    println!("  a 34-byte script whose first byte is OP_1 rather than OP_2: {}",
        if verify_p2mr_commitment(&not_p2mr, &honest.script, &honest.control_block).is_none() { "refused" } else { "ACCEPTED" });
    assert!(verify_p2mr_commitment(&not_p2mr, &honest.script, &honest.control_block).is_none());
    let empty = ScriptBuf::new();
    assert!(verify_p2mr_commitment(&empty, &honest.script, &honest.control_block).is_none());
    println!("  an empty script_pubkey: refused, and no panic on its missing bytes");

    // 2. the control block is malformed: covered by the misuse table; the single-leaf tree is the
    //    documented case of an empty branch
    let single_leaf = vec![honest.control_block[0]];
    assert!(verify_p2mr_commitment(&spk, &honest.script, &single_leaf).is_none());
    println!("  the control block of a single-leaf tree, an empty branch: refused");

    // 3. the leaf version is neither of the two
    let mut unknown = honest.control_block.clone();
    unknown[0] = 0xc0 | 1;
    assert!(verify_p2mr_commitment(&spk, &honest.script, &unknown).is_none());
    println!("  leaf version 0xc0: refused");

    // 4. the Merkle root does not match: another output's spk
    let other = {
        let s = format!("mr({{pk_mr(shrincs({})),pk_mr(p521({}))}})", shrincs(9), p521(8));
        match Descriptor::<DescriptorPublicKey>::from_str(&s).unwrap() {
            Descriptor::Mr(m) => m.script_pubkey(),
            _ => unreachable!(),
        }
    };
    assert!(verify_p2mr_commitment(&other, &honest.script, &honest.control_block).is_none());
    println!("  the control block of this tree against another tree's output: refused");
    println!("RESULT each of the four documented refusals happens, and the honest spend still verifies");
    assert!(verify_p2mr_commitment(&spk, &honest.script, &honest.control_block).is_some());
}

#[test]
fn the_root_recomputed_here_agrees_with_the_function() {
    for s in [
        format!("mr({{pk_mr(shrincs({})),{{pk_mr(hybrid({},{})),pk_mr(p521({}))}}}})", shrincs(1), shrincs(2), p521(3), p521(4)),
        format!("mr({{pk_mr(shrincs({})),pk_mr(p521({}))}})", shrincs(5), p521(6)),
        format!("mr({{{{pk_mr(shrincs({})),pk_mr(p521({}))}},{{pk_mr(shrincs({})),pk_mr(p521({}))}}}})", shrincs(1), p521(2), shrincs(3), p521(4)),
    ] {
        let mr = match Descriptor::<DescriptorPublicKey>::from_str(&s).unwrap() {
            Descriptor::Mr(m) => m,
            _ => unreachable!(),
        };
        let spk = mr.script_pubkey();
        let mut checked = 0;
        for info in mr.leaves() {
            // Recomputed here, from the leaf script and the branch, without the function.
            let leaf_hash = TapLeafHash::from_script(&info.script, info.leaf.leaf_version().to_leaf_version());
            let mut node = TapNodeHash::from(leaf_hash);
            for sibling in info.control_block[1..].chunks(32) {
                node = TapNodeHash::from_node_hashes(node, TapNodeHash::from_slice(sibling).unwrap());
            }
            let mine = node.as_byte_array()[..] == spk.as_bytes()[2..];
            let theirs = verify_p2mr_commitment(&spk, &info.script, &info.control_block).is_some();
            assert_eq!(mine, theirs, "the two computations must agree");
            assert!(mine, "the honest leaf must verify both ways");
            checked += 1;
        }
        println!("  {} leaves of {} agree between the two computations", checked, &s[..24]);
    }
    println!("RESULT the independent root computation agrees with verify_p2mr_commitment on every leaf");
}

#[test]
fn the_script_the_commitment_proves_is_not_checked_to_be_a_leaf_template() {
    // A control block proves a script is in the tree; it does not say the script is a P2MR leaf
    // template. The finalizer checks that separately with MrLeaf::parse_script. This records which
    // of the two the gate does.
    let mr = tree();
    let spk = mr.script_pubkey();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    let got = verify_p2mr_commitment(&spk, &honest.script, &honest.control_block);
    assert!(got.is_some());
    let (version, leaf_hash) = got.unwrap();
    println!(
        "  the gate returns the leaf version {:?} and the leaf hash {}, and nothing about the script's shape",
        version, leaf_hash
    );
    assert_eq!(leaf_hash, honest.leaf_hash);
    let parsed = miniscript::descriptor::MrLeaf::parse_script(&honest.script, version);
    println!("  the separate template check accepts the same script: {}", parsed.is_some());
    assert!(parsed.is_some());
    // An arbitrary script that is not in the tree is refused by the gate, so the template check is
    // never reached for it.
    let junk = ScriptBuf::from_bytes(vec![0x51]);
    assert!(verify_p2mr_commitment(&spk, Script::from_bytes(junk.as_bytes()), &honest.control_block).is_none());
    println!("RESULT the gate answers membership, the template check answers shape, and both are applied");
}

// The three guards below are reached by no pinned test and by none of the tests above either: with
// each removed, the pinned suite and the first seven tests all still pass. Each needs an input
// built for it, because each guard refuses something the honest path never produces. Every
// assertion here holds on the pinned tree.

/// The script_pubkey of a P2MR output committing to `root`.
fn spk_for(root: &TapNodeHash) -> ScriptBuf {
    let mut bytes = vec![0x52u8, 0x20];
    bytes.extend_from_slice(&root.as_byte_array()[..]);
    ScriptBuf::from_bytes(bytes)
}

#[test]
fn a_root_that_agrees_on_its_first_half_is_refused() {
    let mr = tree();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    let real = mr.script_pubkey();
    // The real root with one byte of its second half changed: a comparison of the first 16 bytes
    // cannot tell this output from the real one.
    let mut forged = real.as_bytes()[2..].to_vec();
    forged[16] ^= 1;
    let mut bytes = vec![0x52u8, 0x20];
    bytes.extend_from_slice(&forged);
    let near = ScriptBuf::from_bytes(bytes);
    println!(
        "  the real root     {}\n  a root agreeing on its first 16 bytes {}",
        hex(&real.as_bytes()[2..]),
        hex(&forged)
    );
    assert_eq!(real.as_bytes()[2..18], near.as_bytes()[2..18], "the halves must agree");
    assert_ne!(real.as_bytes()[2..], near.as_bytes()[2..], "the roots must differ");
    assert!(
        verify_p2mr_commitment(&near, &honest.script, &honest.control_block).is_none(),
        "a control block must not prove a leaf of an output it does not commit to"
    );
    println!("RESULT the whole root is compared, not a prefix of it");
}

#[test]
fn a_single_leaf_tree_is_refused_even_when_its_root_is_the_leaf() {
    let mr = tree();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    // A tree of one leaf: the root is the leaf hash itself, and the branch is empty. This crate
    // never builds such a tree, and the documentation of the gate says it refuses one.
    let root = TapNodeHash::from(honest.leaf_hash);
    let spk = spk_for(&root);
    let control_block = vec![honest.control_block[0]];
    println!(
        "  a one-leaf output committing to the leaf hash itself, control block {} byte",
        control_block.len()
    );
    assert!(
        verify_p2mr_commitment(&spk, &honest.script, &control_block).is_none(),
        "a single-leaf tree must be refused, as the documentation says"
    );
    println!("RESULT the empty branch is refused even against the output it would prove");
}

#[test]
fn a_branch_one_past_the_maximum_depth_is_refused_even_when_its_root_matches() {
    let mr = tree();
    let leaves = mr.leaves();
    let honest = &leaves[0];
    // A branch of MR_MAX_DEPTH + 1 siblings, and the output that branch really commits to. Only
    // the depth guard stands between this and acceptance.
    let zero = TapNodeHash::from_slice(&[0u8; 32]).unwrap();
    let mut node = TapNodeHash::from(honest.leaf_hash);
    let mut control_block = vec![honest.control_block[0]];
    for _ in 0..=MR_MAX_DEPTH {
        node = TapNodeHash::from_node_hashes(node, zero);
        control_block.extend_from_slice(&[0u8; 32]);
    }
    let spk = spk_for(&node);
    println!(
        "  a branch of {} siblings, control block {} bytes, against the output it commits to",
        MR_MAX_DEPTH + 1,
        control_block.len()
    );
    assert!(
        verify_p2mr_commitment(&spk, &honest.script, &control_block).is_none(),
        "a branch deeper than MR_MAX_DEPTH must be refused"
    );
    // And the same branch one sibling shorter, which is the last allowed depth, is accepted: the
    // guard is at the boundary the constant names and not somewhere else.
    let mut node = TapNodeHash::from(honest.leaf_hash);
    let mut shorter = vec![honest.control_block[0]];
    for _ in 0..MR_MAX_DEPTH {
        node = TapNodeHash::from_node_hashes(node, zero);
        shorter.extend_from_slice(&[0u8; 32]);
    }
    let spk_ok = spk_for(&node);
    println!(
        "  and a branch of {} siblings, control block {} bytes: {}",
        MR_MAX_DEPTH,
        shorter.len(),
        if verify_p2mr_commitment(&spk_ok, &honest.script, &shorter).is_some() { "accepted" } else { "REFUSED" }
    );
    assert!(
        verify_p2mr_commitment(&spk_ok, &honest.script, &shorter).is_some(),
        "the last allowed depth must still be accepted"
    );
    println!("RESULT the depth guard refuses {} siblings and allows {}", MR_MAX_DEPTH + 1, MR_MAX_DEPTH);
}
