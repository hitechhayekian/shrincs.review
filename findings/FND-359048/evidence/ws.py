"""Shared by lead.py, refute.py and variants.py. Takes the Python helpers verbatim from the
python blocks of bip-waystone.md (nothing is retyped) and judges a witness by the prose
rules of the Specification section (bip-waystone.md lines 65-79), written here separately
with its own hashing. Script execution is not modelled: a 0xc2 leaf whose Merkle proof is
accepted is reported as 'proof accepted, script would run'."""
import hashlib, re

def compact_size(n):
    if n < 0xfd: return bytes([n])
    if n <= 0xffff: return b'\xfd' + n.to_bytes(2, 'little')
    if n <= 0xffffffff: return b'\xfe' + n.to_bytes(4, 'little')
    return b'\xff' + n.to_bytes(8, 'little')

def ser_script(s):      # BIP341: "prefixes its input with a CompactSize-encoded length"
    return compact_size(len(s)) + s

def blocks(path):
    return re.findall(r"```python\n(.*?)```", open(path, encoding='utf-8').read(), re.S)

def helpers(path, patch=None):
    ns = {'hashlib': hashlib, 'ser_script': ser_script}
    for b in blocks(path):
        if patch: b = patch(b)
        exec(b, ns)
    return ns

def th(tag, m):
    t = hashlib.sha256(tag).digest(); return hashlib.sha256(t + t + m).digest()

def leaf_hash(leaf):
    v, s = leaf; return th(b'TapLeaf', bytes([v]) + compact_size(len(s)) + s)

def judge(spk, witness):
    """Lines 65-79. Returns 'proof accepted, script would run', 'accepted, undefined leaf version' or 'fail: <why>'."""
    r = spk[2:]; w = list(witness)
    if len(w) >= 2 and len(w[-1]) >= 1 and w[-1][0] == 0x50: w.pop()
    if len(w) < 2: return 'fail: fewer than two witness elements'
    c = w[-1]
    if len(c) < 1 or (len(c) - 1) % 32 or (len(c) - 1) // 32 > 128: return 'fail: control block length'
    s = w[-2]; k = th(b'TapLeaf', bytes([c[0]]) + compact_size(len(s)) + s)
    for j in range((len(c) - 1) // 32):
        e = c[1 + 32 * j:33 + 32 * j]
        k = th(b'TapBranch', k + e) if k < e else th(b'TapBranch', e + k)
    if k != r: return 'fail: Merkle root differs'
    return 'proof accepted, script would run' if c[0] == 0xc2 else 'accepted, undefined leaf version'

def key_leaf(i):
    key = hashlib.sha256(b'key%d' % i).digest()
    return (0xc2, b'\x21\x01' + key + b'\xac')      # <0x01 || 32-byte key> OP_CHECKSIG
