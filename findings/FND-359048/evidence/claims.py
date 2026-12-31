"""Move 3: what bip-waystone.md states, checked against what its code and rules do.
Writes claims.out."""
import hashlib, random, re, sys
sys.path.insert(0, '/work/repro')
import model
H = model.load_helpers()
out = open('/work/repro/claims.out', 'w')
def P(*a): print(*a, file=out)
held = failed = 0
def claim(text, ok, detail):
    global held, failed
    if ok: held += 1
    else: failed += 1
    P('[%s] %s\n        %s' % ('holds' if ok else 'DOES NOT HOLD', text, detail))
rng = random.Random(1)
# L106: tagged_hash follows BIP340's hash_tag(x) = SHA256(SHA256(tag) || SHA256(tag) || x)
n = 0
for _ in range(1000):
    tag = ''.join(rng.choice('TapLeafBrnchSig/0123') for _ in range(rng.randrange(1, 20))); msg = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 100)))
    th = hashlib.sha256(tag.encode('ascii')).digest()
    if H['tagged_hash'](tag, msg) == hashlib.sha256(th + th + msg).digest(): n += 1
claim('L106 tagged_hash is the tagged hash of BIP340', n == 1000, '%d of 1000 random (tag, message) pairs equal SHA256(SHA256(tag)||SHA256(tag)||msg)' % n)
# L106: the code "copied here" runs as given?
bare = model.load_helpers(with_env=False); errs = []
try: bare['p2mr_output_script']((0xc2, b'\x51'))
except NameError as e: errs.append(str(e))
bare2 = dict(bare); bare2['hashlib'] = hashlib
try: bare2['p2mr_output_script']((0xc2, b'\x51'))
except NameError as e: errs.append(str(e))
P('[note ] L105-107 name tagged_hash and taproot_tree_helper as what the code relies on; run as printed it also needs: %s' % '; '.join(errs))
P('        (ser_script is described in BIP341 as prefixing a CompactSize length, and is not among the functions the text names)')
# L69 / L143-145: 128 levels
ok128 = True
def comb(d):
    t = (0xc2, b'\x51')
    for i in range(d): t = [t, (0xc2, b'\x51' + i.to_bytes(2, 'big'))]
    return t
try: H['p2mr_output_script'](comb(128))
except ValueError: ok128 = False
raised129 = False
try: H['p2mr_output_script'](comb(129))
except ValueError: raised129 = True
claim('L143-145 "Consensus limits the Merkle path to 128 sibling hashes"', ok128 and raised129, 'depth 128 is returned, depth 129 raises; L69 allows m from 0 to 128')
# L90: control block = full leaf version byte followed by the Merkle path
t = comb(5); w = H['p2mr_sign_script'](t, 0, []); info, _ = H['taproot_tree_helper'](t)
claim('L90 "the full leaf version byte followed by the Merkle path"', w[-1] == bytes([0xc2]) + info[0][1] and len(w[-1]) == 1 + 32 * 5, 'depth-5 leaf: control block is c2 || 5 hashes, %d bytes' % len(w[-1]))
# L95: 32 bytes shorter than a Taproot control block at the same depth; no extra 50
d = [(33 + 32 * m) - (1 + 32 * m) for m in range(129)]
claim('L95 "a P2MR control block is 32 bytes shorter than a Taproot control block" at the same depth', set(d) == {32}, 'BIP341 length 33+32m against 1+32m for m = 0..128: difference always %s' % sorted(set(d)))
key = bytes(range(32)); sig64 = bytes(64)
tap_wit = [sig64, b'\x20' + key + b'\xac', bytes(33)]
way_script = b'\x21\x01' + key + b'\xac'; way_wit = [sig64 + b'\x01', way_script, b'\xc2']
tap_budget = 50 + model.witness_size(tap_wit); tr = {}
r = model.p2mr_verify(H['p2mr_output_script']((0xc2, way_script)), H['p2mr_sign_script']((0xc2, way_script), 0, [sig64 + b'\x01']), oracle=lambda a, b: True, trace=tr)
claim('L94-95 the budget of a ported single-key leaf is lower (32 for the control block, 50 for the bonus)', tr['budget_start'] == model.witness_size(way_wit) and tap_budget - tr['budget_start'] == 82 - 2,
      'Tapscript: 50 + %d = %d; Wayscript: %d (the type byte and the hash-type byte give 2 back); after one check %d' % (model.witness_size(tap_wit), tap_budget, tr['budget_start'], tr['budget_end']))
# reuse of one signature: DUP <key> CHECKSIGVERIFY ... <key> CHECKSIG
def reuse(n): return (b'\x76\x21\x01' + key + b'\xad') * (n - 1) + b'\x21\x01' + key + b'\xac'
lim_way = 0
for nchk in range(1, 40):
    s = reuse(nchk)
    r = model.p2mr_verify(H['p2mr_output_script']((0xc2, s)), H['p2mr_sign_script']((0xc2, s), 0, [sig64 + b'\x01']), oracle=lambda a, b: True)
    if r[0] == 'ok': lim_way = nchk
    else: break
lim_tap = 0
for nchk in range(1, 40):
    s = (b'\x76\x20' + key + b'\xad') * (nchk - 1) + b'\x20' + key + b'\xac'
    if 50 + model.witness_size([sig64, s, bytes(33)]) - 50 * nchk >= 0: lim_tap = nchk
    else: break
claim('L94 "When porting a script that reuses a signature, recheck the signature operation budget"', lim_way < lim_tap,
      'one signature checked n times against one key at depth 0: Tapscript budget allows n <= %d, Wayscript n <= %d' % (lim_tap, lim_way))
# L91-92
unknown = [b for b in range(256) if not model.is_defined(b)]
claim('L92 "most types accept any nonempty signature"', len(unknown) == 249, '%d of 256 first bytes are unknown key types (repro.out runs each); the other 7 fail' % len(unknown))
# L138-140 docstring
t = [(0xc2, b'\x51'), (0xc0, b'\x00')]
r = model.p2mr_verify(H['p2mr_output_script'](t), H['p2mr_sign_script'](t, 1, []))
claim('L139-140 "For a 0xc0 leaf, nodes verify the Merkle proof without running the script"', r == ('ok', 'undefined-leaf'), 'a 0xc0 leaf holding OP_0 is spent with no inputs: %s' % (r,))
w = H['p2mr_sign_script'](t, 1, []); w2 = [w[0], w[1][:-1] + bytes([w[1][-1] ^ 1])]
r = model.p2mr_verify(H['p2mr_output_script'](t), w2)
claim('L140 "Anyone who knows the script and its Merkle path can spend"; a wrong path cannot', r == ('fail', 'merkle-mismatch'), 'one bit of the path flipped: %s' % (r,))
# L259 + L264: the leaf-version list
foot = [l for l in open(model.WAYSTONE, encoding='utf-8').read().split('\n') if l.strip().startswith('The values that comply are')][0]
vals = set()
for a, b in re.findall(r'0x([0-9a-f]{2})(?:(?: through |–)0x([0-9a-f]{2}))?', foot):
    lo = int(a, 16); hi = int(b, 16) if b else lo
    vals |= set(range(lo, hi + 1))
P('[note ] L264 lists %d leaf versions: %s' % (len(vals), ' '.join('%02x' % v for v in sorted(vals))))
excluded = {0x50, 0xc0, 0xc1, 0x02, 0x03, 0x04, 0x06, 0x07}
claim('L259-264 the listed values avoid 0x50, 0xc0, 0xc1 and the first bytes of a public key', not (vals & excluded), 'intersection with {50, c0, c1, 02, 03, 04, 06, 07}: %s' % sorted(vals & excluded))
claim('L264 includes 0xc2, the one defined leaf version', 0xc2 in vals, '0xc2 in the list')
open('/work/repro/leafver/listed.txt', 'w').write(' '.join('%02x' % v for v in sorted(vals)) + '\n')
r50 = model.p2mr_verify(H['p2mr_output_script']((0x50, b'\x00')), H['p2mr_sign_script']((0x50, b'\x00'), 0, []) + [b'\x50'])
P('[note ] L259 "It still cannot be 0x50": by L67-79 a leaf of version 0x50 is reached when the spender adds an annex: %s; without one the control block is taken for the annex' % (r50,))
P('RESULT: claims_checked=%d hold=%d do_not_hold=%d notes=3 %s' % (held + failed, held, failed, 'EXIT_0' if failed == 0 else 'EXIT_1'))
sys.exit(0 if failed == 0 else 1)
