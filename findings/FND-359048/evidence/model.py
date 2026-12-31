"""Executable model of the pinned texts.

- The four Python helpers are taken verbatim from the ```python blocks of the pinned
  bip-waystone.md (commit e656aaba) and executed; nothing of them is retyped here.
- p2mr_verify() is written from the prose rules of bip-waystone.md lines 65-80,
  with its own hashing code, so that it shares nothing with the helpers.
- checksig() is written from bip-wayscript.md (commit 411ae094) lines 150-199 and
  the key-type rule of lines 118-137. Signature verification itself is not
  modelled: a check that reaches it is reported as REACHES_VERIFY and decided by
  the caller-supplied oracle.
"""
import hashlib
import re

WAYSTONE = '/work/src/pr2/bip-waystone.md'


def compact_size(n):
    if n < 0xfd:
        return bytes([n])
    if n <= 0xffff:
        return b'\xfd' + n.to_bytes(2, 'little')
    if n <= 0xffffffff:
        return b'\xfe' + n.to_bytes(4, 'little')
    return b'\xff' + n.to_bytes(8, 'little')


def ser_script(script):
    # BIP341: "ser_script refers to a function that prefixes its input with a
    # CompactSize-encoded length."
    return compact_size(len(script)) + script


def python_blocks(path=WAYSTONE):
    text = open(path, encoding='utf-8').read()
    return re.findall(r"```python\n(.*?)```", text, re.S)


def load_helpers(path=WAYSTONE, with_env=True):
    ns = {'hashlib': hashlib, 'ser_script': ser_script} if with_env else {}
    for block in python_blocks(path):
        exec(block, ns)
    return ns


# ---------------------------------------------------------------- P2MR rules
def _th(tag, msg):
    t = hashlib.sha256(tag).digest()
    return hashlib.sha256(t + t + msg).digest()


class Fail(Exception):
    pass


def witness_size(witness):
    return len(compact_size(len(witness))) + sum(len(compact_size(len(e))) + len(e) for e in witness)


def p2mr_verify(spk, witness, oracle=None, trace=None):
    """Returns ('fail', reason), ('ok', 'undefined-leaf') or ('ok', 'executed')."""
    if trace is None:
        trace = {}
    try:
        if not (len(spk) == 34 and spk[0] == 0x52 and spk[1] == 0x20):
            raise Fail('not-p2mr')
        r = spk[2:]
        w = list(witness)
        annex = None
        if len(w) >= 2 and len(w[-1]) >= 1 and w[-1][0] == 0x50:
            annex = w.pop()
        trace['annex'] = annex
        if len(w) < 2:
            raise Fail('witness-too-short')
        c = w[-1]
        if len(c) < 1 or (len(c) - 1) % 32 != 0 or (len(c) - 1) // 32 > 128:
            raise Fail('control-length')
        m = (len(c) - 1) // 32
        s = w[-2]
        v = c[0]
        trace['v'] = v
        trace['m'] = m
        k = _th(b'TapLeaf', bytes([v]) + compact_size(len(s)) + s)
        for j in range(m):
            e = c[1 + 32 * j:33 + 32 * j]
            k = _th(b'TapBranch', k + e) if k < e else _th(b'TapBranch', e + k)
        if k != r:
            raise Fail('merkle-mismatch')
        if v != 0xc2:
            return ('ok', 'undefined-leaf')
        exec_wayscript(s, w[:-2], witness_size(witness), oracle, trace)
        return ('ok', 'executed')
    except Fail as e:
        return ('fail', str(e))


# ------------------------------------------------------------ Wayscript rules
SCHEMES = [(0x01, 32, 64, 50), (0x02, 66, 131, 131), (0x40, 48, None, None)]
HASH_TYPES = (0x01, 0x02, 0x03, 0x81, 0x82, 0x83)
REACHES_VERIFY = 'reaches-verify'
SKIPPED = 'skipped-unknown-type'
EMPTY = 'empty-sig'


def is_defined(t):
    return t != 0 and (t & ~0x43) == 0


def expected_key_size(t):
    return sum(ks for bit, ks, _, _ in SCHEMES if t & bit)


def checksig(pubkey, sig, state, oracle=None):
    """Steps 1-5 of 'Signature opcodes'. Returns True for a successful check,
    False for a failed check (empty sig); raises Fail when the script fails."""
    ev = state.setdefault('events', [])
    if len(pubkey) == 0:
        raise Fail('empty-pubkey')
    t = pubkey[0]
    key_data = pubkey[1:]
    if len(sig) > 0:
        if is_defined(t):
            fixed = sum(ss for bit, _, ss, _ in SCHEMES if t & bit and ss is not None)
            cost = sum(c for bit, _, _, c in SCHEMES if t & bit and c is not None)
            if t & 0x40:
                rem = len(sig) - 1 - fixed
                if rem < 0:
                    ev.append('negative-shrincs-remainder')
                cost += rem
        else:
            cost = 0
        state['budget'] -= cost
        if state['budget'] < 0:
            raise Fail('budget')
    if is_defined(t) and len(sig) > 0:
        if len(key_data) != expected_key_size(t):
            raise Fail('key-data-length')
        hash_type = sig[-1]
        body = sig[:-1]
        if hash_type not in HASH_TYPES:
            raise Fail('hash-type')
        fixed = sum(ss for bit, _, ss, _ in SCHEMES if t & bit and ss is not None)
        if len(body) < fixed or (len(body) > fixed and not t & 0x40):
            raise Fail('sig-length')
        ev.append(REACHES_VERIFY)
        if oracle is None or not oracle(pubkey, sig):
            raise Fail('verify-failed')
    if not is_defined(t) and len(sig) > 0:
        ev.append(SKIPPED)
    if len(sig) == 0:
        ev.append(EMPTY)
        return False
    return True


OP_SUCCESS = set([80, 98] + list(range(126, 130)) + list(range(131, 135)) + [137, 138, 141, 142]
                 + list(range(149, 154)) + list(range(187, 255)))


def decode(script):
    ops = []
    i = 0
    while i < len(script):
        op = script[i]
        i += 1
        if op in OP_SUCCESS:
            ops.append(('success', op))
            continue
        if 1 <= op <= 0x4b:
            n = op
        elif op == 0x4c:
            if i + 1 > len(script):
                raise Fail('bad-push')
            n = script[i]
            i += 1
        elif op == 0x4d:
            if i + 2 > len(script):
                raise Fail('bad-push')
            n = int.from_bytes(script[i:i + 2], 'little')
            i += 2
        else:
            ops.append(('op', op))
            continue
        if i + n > len(script):
            raise Fail('bad-push')
        ops.append(('push', script[i:i + n]))
        i += n
    return ops


def num(b):
    if len(b) > 4:
        raise Fail('num-size')
    if not b:
        return 0
    v = int.from_bytes(b, 'little')
    if b[-1] & 0x80:
        v = -(v & ~(0x80 << (8 * (len(b) - 1))))
    return v


def enc(n):
    if n == 0:
        return b''
    neg = n < 0
    a = abs(n)
    out = bytearray()
    while a:
        out.append(a & 0xff)
        a >>= 8
    if out[-1] & 0x80:
        out.append(0x80 if neg else 0)
    elif neg:
        out[-1] |= 0x80
    return bytes(out)


def truthy(b):
    for i, x in enumerate(b):
        if x != 0:
            return not (i == len(b) - 1 and x == 0x80)
    return False


def exec_wayscript(script, stack, wsize, oracle, trace):
    """BIP342 from opcode decoding on, with the Wayscript changes, for the small
    opcode set the harnesses use. Any other opcode raises NotImplementedError:
    nothing is guessed."""
    ops = decode(script)  # a push that runs off the end fails only if no OP_SUCCESS came first
    if any(kind == 'success' for kind, _ in ops):
        trace['op_success'] = True
        return
    stack = list(stack)
    if len(stack) > 1000 or any(len(e) > 6000 for e in stack):
        raise Fail('initial-stack')
    state = {'budget': wsize, 'events': trace.setdefault('events', [])}
    trace['budget_start'] = wsize

    def pop():
        if not stack:
            raise Fail('stack-underflow')
        return stack.pop()

    for kind, val in ops:
        if kind == 'push':
            stack.append(val)
            continue
        op = val
        if op == 0x00:
            stack.append(b'')
        elif 0x51 <= op <= 0x60:
            stack.append(enc(op - 0x50))
        elif op == 0x76:  # OP_DUP
            x = pop()
            if len(x) > 520:
                raise Fail('large-element-copy')
            stack += [x, x]
        elif op == 0x75:  # OP_DROP
            pop()
        elif op == 0x9c:  # OP_NUMEQUAL
            b, a = pop(), pop()
            if len(a) > 520 or len(b) > 520:
                raise Fail('large-element-read')
            stack.append(enc(1 if num(a) == num(b) else 0))
        elif op in (0xac, 0xad):
            pk, sig = pop(), pop()
            ok = checksig(pk, sig, state, oracle)
            if op == 0xad:
                if not ok:
                    raise Fail('checksigverify')
            else:
                stack.append(b'\x01' if ok else b'')
        elif op == 0xba:
            if len(stack) < 3:
                raise Fail('stack-underflow')
            pk, cnt, sig = pop(), pop(), pop()
            n = num(cnt)
            ok = checksig(pk, sig, state, oracle)
            stack.append(enc(n + 1 if ok else n))
        else:
            raise NotImplementedError('opcode 0x%02x' % op)
        if len(stack) > 1000:
            raise Fail('stack-size')
    trace['budget_end'] = state['budget']
    if len(stack) != 1 or not truthy(stack[0]):
        raise Fail('eval-false')
