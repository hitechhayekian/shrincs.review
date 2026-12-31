"""Repro for the question: of the 256 values the first byte of an unprefixed 32-byte
key can take, how many are unknown key types, and what does a signature check on
such a key do? Every case is built with the pinned helpers p2mr_output_script and
p2mr_sign_script and judged by the model of the prose rules. Writes repro.out."""
import hashlib
import sys
from collections import Counter

sys.path.insert(0, '/work/repro')
import model

H = model.load_helpers()
out = open('/work/repro/repro.out', 'w')


def P(*a):
    print(*a, file=out)


def sig_of(n, last=None):
    b = hashlib.shake_256(b'sig%d' % n).digest(n) if n else b''
    if n and last is not None:
        b = b[:-1] + bytes([last])
    return b


SIGS = [('len0', b''), ('len1=00', b'\x00'), ('len1=01', b'\x01'), ('len2', sig_of(2)),
        ('len64', sig_of(64)), ('len65/ht01', sig_of(65, 1)), ('len132/ht01', sig_of(132, 1)),
        ('len520', sig_of(520)), ('len521', sig_of(521)), ('len6000', sig_of(6000)),
        ('len6001', sig_of(6001))]
NONEMPTY_OK = [n for n, s in SIGS if 0 < len(s) <= 6000]

other_leaf = (0xc2, bytes([0x51]))
per_byte = {}
reasons = Counter()
for b in range(256):
    key32 = bytes([b]) + hashlib.sha256(bytes([b])).digest()[:31]
    script = bytes([0x20]) + key32 + bytes([0xac])          # <32-byte key> OP_CHECKSIG, as in BIP342
    res = {}
    for tree, idx, tag in (((0xc2, script), 0, 'depth0'), ([other_leaf, (0xc2, script)], 1, 'depth1')):
        spk = H['p2mr_output_script'](tree)
        for name, sig in SIGS:
            wit = H['p2mr_sign_script'](tree, idx, [sig])
            trace = {}
            r = model.p2mr_verify(spk, wit, oracle=None, trace=trace)
            res[(tag, name)] = (r, tuple(trace.get('events', [])))
    per_byte[b] = res

unknown, defined_fail, other = [], [], []
for b in range(256):
    res = per_byte[b]
    acc = {n for (tag, n), (r, ev) in res.items() if r[0] == 'ok'}
    acc0 = {n for (tag, n), (r, ev) in res.items() if tag == 'depth0' and r[0] == 'ok'}
    acc1 = {n for (tag, n), (r, ev) in res.items() if tag == 'depth1' and r[0] == 'ok'}
    if acc0 == set(NONEMPTY_OK) and acc1 == set(NONEMPTY_OK):
        unknown.append(b)
        assert all(ev == (model.SKIPPED,) for (tag, n), (r, ev) in res.items() if r[0] == 'ok')
    elif not acc:
        defined_fail.append(b)
    else:
        other.append(b)
    for (tag, n), (r, ev) in res.items():
        if r[0] == 'fail':
            reasons[(('unknown' if not model.is_defined(b) else 'defined'), n, r[1])] += 1

P('leaf: 0x20 <32-byte key, no type byte> OP_CHECKSIG under leaf version 0xc2; witness = [sig, script, control]')
P('signatures tried per first byte, at depth 0 and depth 1:', ', '.join(n for n, _ in SIGS))
P()
P('first bytes for which EVERY non-empty signature of 1..6000 bytes spends the output, no verification run:')
P('  count =', len(unknown))
P('  the other first bytes:', ' '.join('0x%02x' % b for b in range(256) if b not in unknown))
P('first bytes for which NO signature spends the output (script fails):')
P('  count =', len(defined_fail), ':', ' '.join('0x%02x' % b for b in defined_fail))
P('first bytes with any other pattern: count =', len(other))
P()
P('why the failing cases fail (key class, signature, reason) -> cases:')
for k in sorted(reasons):
    P('  %-8s %-12s %-18s %d' % (k[0], k[1], k[2], reasons[k]))
P()

# the same key with its type byte: 0x01 || key, 33 bytes
reach = 0
short_fail = 0
short_reasons = Counter()
for b in range(256):
    key33 = bytes([0x01, b]) + hashlib.sha256(bytes([b])).digest()[:31]
    script = bytes([0x21]) + key33 + bytes([0xac])
    tree = (0xc2, script)
    spk = H['p2mr_output_script'](tree)
    tr = {}
    r = model.p2mr_verify(spk, H['p2mr_sign_script'](tree, 0, [sig_of(65, 1)]), oracle=lambda pk, s: False, trace=tr)
    if model.REACHES_VERIFY in tr.get('events', []) and r == ('fail', 'verify-failed'):
        reach += 1
    tr2 = {}
    r2 = model.p2mr_verify(spk, H['p2mr_sign_script'](tree, 0, [b'\x01']), oracle=lambda pk, s: True, trace=tr2)
    if r2[0] == 'fail' and model.REACHES_VERIFY not in tr2.get('events', []):
        short_fail += 1
        short_reasons[r2[1]] += 1
P('control, the same 256 keys prefixed with 0x01 (33 bytes):')
P('  a 65-byte signature reaches BIP340 verification and fails when that fails:', reach, 'of 256')
P('  a 1-byte signature fails before any verification:', short_fail, 'of 256', dict(short_reasons),
  '(the 41-byte witness is under the cost of 50)')
P()
exp = (len(unknown) == 249 and len(defined_fail) == 7 and not other and reach == 256 and short_fail == 256
       and defined_fail == [0x01, 0x02, 0x03, 0x40, 0x41, 0x42, 0x43])
P('RESULT: unknown_first_bytes=%d of 256 (%.4f%%), failing_first_bytes=%d, other=%d, prefixed_reach_verify=%d, '
  'prefixed_short_sig_fail=%d; as_the_text_implies=%s'
  % (len(unknown), 100 * len(unknown) / 256, len(defined_fail), len(other), reach, short_fail, 'yes' if exp else 'NO'))
out.close()
sys.exit(0 if exp else 1)
