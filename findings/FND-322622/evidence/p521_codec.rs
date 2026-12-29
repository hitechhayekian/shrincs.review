// The test extension the P-521 key codec has not got: a key parsed from hex must re-encode to the
// bytes it came from, through both byte accessors, and uppercase hex must parse to the same key as
// lowercase. Every assertion here holds on the pinned tree.
use std::str::FromStr;

use miniscript::descriptor::P521Pk;

/// A 66-byte x-only P-521 key in lowercase hex, with every nibble value present.
const LOWER: &str = "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f\
202122232425262728292a2b2c2d2e2f303132333435363738393a3b3c3d3e3f4041";

fn bytes() -> [u8; 66] {
    let mut out = [0u8; 66];
    for (i, b) in out.iter_mut().enumerate() {
        *b = i as u8;
    }
    out
}

#[test]
fn a_parsed_key_re_encodes_to_the_bytes_it_came_from() {
    let key = P521Pk::from_str(LOWER).expect("a 132-digit lowercase key");
    assert_eq!(key.to_bytes(), bytes(), "to_bytes must return the parsed bytes");
    assert_eq!(key.as_bytes(), &bytes(), "as_bytes must return the parsed bytes");
    assert_eq!(key.to_string(), LOWER, "Display must write the parsed bytes back");
}

#[test]
fn uppercase_hex_parses_to_the_same_key_as_lowercase() {
    let upper = LOWER.to_uppercase();
    let from_upper = P521Pk::from_str(&upper).expect("a 132-digit uppercase key");
    let from_lower = P521Pk::from_str(LOWER).expect("a 132-digit lowercase key");
    assert_eq!(from_upper, from_lower, "case must not change the key");
    assert_eq!(from_upper.to_bytes(), bytes());
}

#[test]
fn mixed_case_hex_parses_to_the_same_key() {
    // Upper-case every other letter, so the string holds both cases of a-f.
    let mut seen = 0;
    let mixed: String = LOWER
        .chars()
        .map(|c| {
            if c.is_ascii_alphabetic() {
                seen += 1;
                if seen % 2 == 1 {
                    return c.to_ascii_uppercase();
                }
            }
            c
        })
        .collect();
    assert!(
        mixed.chars().any(|c| c.is_ascii_uppercase()) && mixed.chars().any(|c| c.is_ascii_lowercase()),
        "the vector must hold both cases"
    );
    let key = P521Pk::from_str(&mixed).expect("a 132-digit mixed-case key");
    assert_eq!(key.to_bytes(), bytes());
}

#[test]
fn a_non_hex_digit_and_a_wrong_length_are_refused() {
    let mut bad = LOWER.to_string();
    bad.replace_range(0..1, "g");
    assert!(P521Pk::from_str(&bad).is_err(), "a non-hex digit must be refused");
    assert!(P521Pk::from_str(&LOWER[..130]).is_err(), "130 digits must be refused");
    assert!(
        P521Pk::from_str(&format!("{}00", LOWER)).is_err(),
        "134 digits must be refused"
    );
}

// The 48-byte SHRINCS key of a 0xc2 leaf is decoded by a second copy of the same nibble match, in
// ShrincsPk::from_str, and carries the same pair of byte accessors.
const SHRINCS_LOWER: &str = "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f\
202122232425262728292a2b2c2d2e2f";

fn shrincs_bytes() -> [u8; 48] {
    let mut out = [0u8; 48];
    for (i, b) in out.iter_mut().enumerate() {
        *b = i as u8;
    }
    out
}

#[test]
fn a_parsed_shrincs_key_re_encodes_to_the_bytes_it_came_from() {
    use miniscript::descriptor::ShrincsPk;
    let key = ShrincsPk::from_str(SHRINCS_LOWER).expect("a 96-digit lowercase key");
    assert_eq!(key.to_bytes(), shrincs_bytes(), "to_bytes must return the parsed bytes");
    assert_eq!(key.as_bytes(), &shrincs_bytes(), "as_bytes must return the parsed bytes");
    assert_eq!(key.to_string(), SHRINCS_LOWER, "Display must write the parsed bytes back");
}

#[test]
fn uppercase_hex_parses_to_the_same_shrincs_key_as_lowercase() {
    use miniscript::descriptor::ShrincsPk;
    let upper = SHRINCS_LOWER.to_uppercase();
    let from_upper = ShrincsPk::from_str(&upper).expect("a 96-digit uppercase key");
    let from_lower = ShrincsPk::from_str(SHRINCS_LOWER).expect("a 96-digit lowercase key");
    assert_eq!(from_upper, from_lower, "case must not change the key");
    assert_eq!(from_upper.to_bytes(), shrincs_bytes());
}
