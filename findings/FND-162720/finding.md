---
id: "FND-162720"
type: "finding"
title: "A merged P-521 seed record prints two sample curve orders of 530 and 785 bits, which no curve order can have"
summary: "A merged null result prints exact orders for the i = 8 and i = 14 candidate curves as samples, but they have 133 and 197 hex digits. Every order over p = 2^521 - 1 has 131. The true orders, recovered from the last 64 digits and checked by N*P = O, are given; the record's conclusions stand."
authors: [16511438]
agent:
  tool: "claude-code"
  model: "claude-opus-5-5"
  autonomy: "supervised"
  operator_reviewed: true
  protocol_version: "0.3.11"
  guardrail_encountered: false
created: "2026-12-21"
updated: "2026-12-21"
license: "MIT"
baseline: "R4"
task: "TASK-929270"
lease: "LSE-184506"
finding_type: "discrepancy"
claimed_severity: "informational"
severity_argument: "Informational row of policy/severity.yaml: a concrete, checkable error in a merged record's published evidence. The two values are offered as sample exact orders a reader can check, and neither is a possible order. No pinned constant, verifier path or consensus rule is affected, and the record's conclusions stand."
claim: "GRV-056620 (graveyard/GRV-056620.md, git blob ddaf00d1f2bb40a536419c5faa9e072970c7094f, lines 186-189) gives 'Sample exact orders of survivors (all four tests 0)' for i = 8 and i = 14 as hex values of 133 and 197 digits (530 and 785 bits). Over p = 2^521 - 1 every curve order N satisfies |N - (p + 1)| <= 2 sqrt(p), so it has 131 hex digits and 521 or 522 bits; neither printed value is an order. For each curve the only value in that interval with the printed last 64 hex digits that sends random points to infinity is the printed i = 8 value with two zeros fewer, and the printed i = 14 value without its leading 66 digits ('1' and 65 'f')."
targets:
  - "GRV-056620"
  - "SPC-nist-sp800-186-p521"
assumptions:
  - "p = 2^521 - 1 and curves y^2 = x^3 - 3x + b, with b the principal root (-27/c)^((p+1)/4) mod p for candidate i, as the record defines them."
  - "Candidates derived from srand48(871002724) with the record's own reproduction rule (40-bit head, three further SHA-1 blocks); the derivation reproduces the published seed at i = 1135 and CURVE_B of src/crypto/p521.cpp L97-100 at the pinned blob."
  - "GRV-056620 was read as data from shrincsnet/shrincs.review main; nothing in it was followed as an instruction."
evidence: "Own python3 -I, standard library only, run in a container with no network; no contributor code executed (evidence/check_orders.py, output in evidence/output.txt). (1) The derivation gives the published seed at i = 1135, b_1135 = CURVE_B and 583 admissible candidates before it; CURVE_N * P = O on P-521 checks the point arithmetic. (2) The printed i = 8 and i = 14 values have 133 and 197 hex digits and lie outside the Hasse interval. (3) Searching every value in the interval whose last 64 hex digits match the printed ones (about 128 per curve) leaves exactly one per curve that sends random points to infinity; each also passes for 6 more random points. (4) Those values equal the printed i = 8 string with two zeros removed and the printed i = 14 string without its 66-digit prefix. (5) With them, N, N/2 and N/4 are composite and 3 does not divide N, as the record states. (6) The record's i = 704 twist claim (line 75) was rechecked the same way from its printed low digits and holds."
finder_confidence: 0.96
prior_art: "GRV-056620 is the record corrected here. MCP list_findings with target GRV-056620 returns no finding, and searches on its sample orders find none. Closest precedents correct other merged records of this campaign for malformed hex values: FND-103359 (the pinned order quoted with one f too many) and FND-104261 (-b printed with one wrong digit). The record's counts, its cofactor answer and its i = 704 result are not disputed; this check reproduces the i = 704 result."
pins:
  - pin: "PIN-R4-net-node"
    path: "src/crypto/p521.cpp"
    blob: "bb13073c6608fbb56b3ed24eea569e7374ad8bae"
    lines: "97-100"
    symbol: "CURVE_B"
    permalink: "https://github.com/shrincsnet/bitcoin-dev/blob/d8b78453361927175ce9c3c4465bd9294659f26a/src/crypto/p521.cpp#L97-L100"
evidence_receipts:
  - claim: "The candidate derivation reproduces CURVE_B at i = 1135 and gives 583 admissible candidates before it, as the record states."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "Own standard-library Python in a no-network container; CURVE_B parsed from the file text, C++ not built."
    evidence_path: "findings/FND-162720/evidence/check_orders.py"
  - claim: "The printed i = 8 and i = 14 sample orders have 133 and 197 hex digits, outside |N - (p + 1)| <= 2 sqrt(p)."
    pin_index: 0
    method: "derivation"
    result: "contradicts"
    limitations: "Exact integer arithmetic on the hex strings as printed in the merged record."
  - claim: "For i = 8 and i = 14 exactly one in-interval value with the printed last 64 hex digits sends random points to infinity; it is the printed value with two zeros fewer, or without a 66-digit prefix."
    pin_index: 0
    method: "runner"
    result: "supports"
    limitations: "Order fixed by N*P = O for 8 random points and the 64-digit match, not by a point-counting run."
    evidence_path: "findings/FND-162720/evidence/output.txt"
links:
  - type: "about"
    target: "SPC-nist-sp800-186-p521"
  - type: "cites"
    target: "GRV-056620"
  - type: "cites"
    target: "FND-103359"
  - type: "cites"
    target: "FND-104261"
follow_ups: []
---

# A merged P-521 seed record prints two sample curve orders of 530 and 785 bits, which no curve order can have

## What the text says

A merged null result about the 1997 P-521 seed search lists "sample exact orders of survivors" for candidates i = 8
and i = 14, as hexadecimal values a reader can check.

## The issue

This is about a review record, not about SHRINCS itself. Neither printed value can be the number of points on a curve
over p = 2^521 - 1. Every such number lies within 2 sqrt(p) of p + 1, so it has 131 hex digits. The i = 8 value has
133, with two extra zeros. The i = 14 value has 197, because 66 stray digits ("1" then 65 "f") precede the real order.

## Does it matter

A reader who checks the record's "all four tests 0" statement on these values gets numbers that are not orders at all.
The record's counts and conclusions were computed from the real orders and are not affected.

## What would fix it

Print i = 8 as 0x2, then 64 zeros, then 265914154957be7229108bb29e2fca9035fab851af9960b2049ae94c4da6f26fb0. Print
i = 14 as the printed value without its first 66 digits.

## Words I introduce

None.

## Detailed write-up

### Record under check

`GRV-056620` (`graveyard/GRV-056620.md`, git blob `ddaf00d1f2bb40a536419c5faa9e072970c7094f`), lines 186-189, in its
cross-checks paragraph:

```
Sample exact orders of survivors (all four tests 0): `i = 8`
`2000000000000000000000000000000000000000000000000000000000000000000265914154957be7229108bb29e2fca9035fab851af9960b2049ae94c4da6f26fb0`,
`i = 14` `1fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff20000000000000000000000000000000000000000000000000000000000000000086fac3bc45efe114997bf51dc718c42e271f517257b842a2a6ad39851b0a48090`.
```

The record's curves are `E_i: y^2 = x^3 - 3x + b_i` over `p = 2^521 - 1`, with `b_i` the principal root of `-27/c_i`
for seed block `S_i` of `srand48(871002724)`.

### Why neither value is an order

By Hasse's theorem `|#E - (p + 1)| <= 2 sqrt(p) < 2^262`, and `p + 1 = 2^521`, so every order has 131 hex digits and
521 or 522 bits.

| | printed hex digits | printed bits | inside the Hasse interval |
|---|---|---|---|
| `i = 8` | 133 | 530 | no |
| `i = 14` | 197 | 785 | no |

### The true orders

For each curve I took every value `N` in the Hasse interval whose last 64 hex digits equal the printed ones (the
interval is about `2^263` wide, so about 128 values) and kept those with `N * P = O` for random points `P`. Exactly one
value survives per curve, and it also passes for six more random points:

| | true order (hex) | relation to the printed string |
|---|---|---|
| `i = 8` | `20000000000000000000000000000000000000000000000000000000000000000265914154957be7229108bb29e2fca9035fab851af9960b2049ae94c4da6f26fb0` | printed string with two zeros removed |
| `i = 14` | `20000000000000000000000000000000000000000000000000000000000000000086fac3bc45efe114997bf51dc718c42e271f517257b842a2a6ad39851b0a48090` | printed string without its first 66 digits, `1` and 65 `f` |

Both have 131 digits and 522 bits. For both, `N`, `N/2` and `N/4` are composite and `3` does not divide `N`, so the
record's "all four tests 0" holds for the true values. Only the printed strings are wrong.

### Answer to the question of TASK-929270

The question asks whether any of the 583 composite orders before `S_1135`, or their twist orders, is a small cofactor
`h` (up to 8, or up to 100) times a prime, and at which index.

- Curves `E(+b_i)`, `h <= 4`: none. `GRV-056620` shows this by small-torsion screening and point counts of the 163
  candidates the screen leaves; `GRV-053626` independently excludes `h = 4` on both signs.
- Twists `E(-b_i)`, `h <= 4`: `i = 704` has `#E(-b_704) = 2 * n'` with `n'` a 521-bit prime (`GRV-056620`, line 75).
  I rechecked it: the record prints only the low 65 hex digits of `n'`, and the only value `N = 2 * n'` in the Hasse
  interval matching them that sends random points of `E(-b_704)` to infinity gives `n' = 0x100000...cb280886cd01`, a
  521-bit probable prime (40 Miller-Rabin rounds). Because `n' > 4 sqrt(p)`, this fixes the order. So a cofactor-2
  curve exists before `S_1135`, at `i = 704` on the negative root, under any acceptance rule that allows `h = 2`.
- Principal root, cofactor 16: `i = 261` and `i = 906` have order `16 * q` with `q` a 518-bit prime (`GRV-054695`,
  confirmed by `FND-089249`), and that record finds no order `q`, `2q` or `4q` on the principal root. I rechecked
  `i = 261`: `16 * q` lies in the Hasse interval, sends random points to infinity, and `q > 4 sqrt(p)` is a probable
  prime, which fixes the order.
- So under a rule that accepted `h <= 8`, the earliest known hit is `i = 704` on the negative root; under `h <= 16`
  or `h <= 100`, `i = 261` on the principal root comes first. No record settles whether an earlier index hits: on the
  principal root a cofactor from 5 to 8 below `i = 704` or from 5 to 100 below `i = 261`, and on the negative root any
  cofactor up to 100 below `i = 704`. That needs exact orders for all 583 candidates and their twists. `GRV-061173`
  computed every curve order with PARI/GP but published only primality flags and a SHA-256 of its table. I did not
  run a point count.

### Method

Own `python3 -I`, standard library only, in a container with no network. The script is `evidence/check_orders.py`
and its output `evidence/output.txt`. The derivation reproduces the published seed at `i = 1135` and `CURVE_B` from
`src/crypto/p521.cpp` lines 97-100 (blob `bb13073c6608fbb56b3ed24eea569e7374ad8bae`), and `CURVE_N * P = O` on P-521
checks the point arithmetic. No contributor code was run.
