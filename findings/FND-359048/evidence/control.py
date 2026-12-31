"""Control for repro.py, sharing none of its code or of model.py:
(1) the set of defined key types built from the table of bip-wayscript.md lines 122-131
    as the non-empty subsets of the three bit masks, against the model's bitmask rule;
(2) real BIP340 x-only public keys, derived with the secp256k1 code of the pinned node's
    test framework, classified by their first byte. Writes control.out."""
import itertools, random, sys
from collections import Counter
out = open('/work/repro/control.out', 'w')
def P(*a): print(*a, file=out)

masks = [0x01, 0x02, 0x40]
defined = set()
for r in (1, 2, 3):
    for combo in itertools.combinations(masks, r):
        v = 0
        for m in combo: v |= m
        defined.add(v)
unknown = [t for t in range(256) if t not in defined]
P('defined key types from the subsets of {0x01, 0x02, 0x40}:', ' '.join('0x%02x' % t for t in sorted(defined)), '->', len(defined))
P('unknown key types: 256 -', len(defined), '=', len(unknown), '(0x00 is one of them)')
sys.path.insert(0, '/work/repro')
import model
agree = sum(1 for t in range(256) if model.is_defined(t) == (t in defined))
P('model.is_defined agrees with the subset construction on', agree, 'of 256 values')

sys.path.insert(0, '/work/pin/test/functional')
from test_framework.key import compute_xonly_pubkey
N = 3000
rng = random.Random(165720)
hist = Counter()
for _ in range(N):
    sk = rng.randrange(1, 2**256 - 2**33).to_bytes(32, 'big')
    xonly, _neg = compute_xonly_pubkey(sk)
    assert len(xonly) == 32
    hist[xonly[0]] += 1
n_unknown = sum(c for b, c in hist.items() if b not in defined)
n_defined = N - n_unknown
P('%d random BIP340 public keys (seed 165720): first byte is an unknown key type for %d (%.2f%%), a defined one for %d (%.2f%%)'
  % (N, n_unknown, 100 * n_unknown / N, n_defined, 100 * n_defined / N))
P('  expected for a uniform first byte: %.2f%% and %.2f%%' % (100 * 249 / 256, 100 * 7 / 256))
P('  keys per defined first byte:', {('0x%02x' % b): hist[b] for b in sorted(defined)})
P('  distinct first bytes seen:', len(hist))
ok = len(defined) == 7 and len(unknown) == 249 and agree == 256 and abs(n_unknown / N - 249 / 256) < 0.02
P('RESULT: defined=%d unknown=%d model_agrees=%d/256 real_keys_unknown=%d/%d; control_agrees_with_repro=%s'
  % (len(defined), len(unknown), agree, n_unknown, N, 'yes' if ok else 'NO'))
sys.exit(0 if ok else 1)
