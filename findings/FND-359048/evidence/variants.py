"""Variants (argument cases over the places where the helpers read a caller's container; not a complete list of inputs).
 usage: variants.py <dir holding bip-waystone.md, bip-0341.mediawiki, p2mr.py> <node test/functional dir> <output file>
Pattern: a helper reads fewer elements of a caller's container than it was given, or indexes
it without a range check, and returns a result instead of an error. Every place where the
three helpers of bip-waystone.md read a container, then the same tree code in three sibling
sources: BIP341's text in the same repository, the BIP 360 reference, and the node's test framework."""
import re, sys
sys.path.insert(0, sys.path[0])
import ws
src, nodetf, outp = sys.argv[1], sys.argv[2], sys.argv[3]
out = open(outp, 'w')
def P(*a): print(*a, file=out)
H = ws.helpers(src + '/bip-waystone.md')
A, B, C = [ws.key_leaf(i) for i in range(3)]
silent = []; raised = []; cases = [0]
def site(name, fn, wrong_if_returns):
    cases[0] += 1
    try:
        r = fn(); P('%-74s returns %s' % (name, r)); silent.append(name)
    except Exception as e:
        P('%-74s %s' % (name, type(e).__name__)); raised.append(name)
P('-- the helpers of bip-waystone.md')
site('taproot_tree_helper: script_tree[0], script_tree[1] on a list of 3', lambda: 'the output of the first two' if H['p2mr_output_script']([A, B, C]) == H['p2mr_output_script']([A, B]) else 'another output', True)
site('taproot_tree_helper: script_tree[0], script_tree[1] on a list of 1', lambda: H['p2mr_output_script']([A]).hex(), True)
site('taproot_tree_helper: "leaf_version, script = script_tree" on a tuple of 3', lambda: H['p2mr_output_script']((0xc2, b'\x51', 0)).hex(), True)
site('taproot_tree_helper: "leaf_version, script = script_tree" on a tuple of 1', lambda: H['p2mr_output_script']((0xc2,)).hex(), True)
tree = [A, [B, C]]
site('p2mr_sign_script: info[script_num] with script_num = 3 (three leaves)', lambda: H['p2mr_sign_script'](tree, 3, []), True)
site('p2mr_sign_script: info[script_num] with script_num = -1', lambda: 'the witness of leaf 2' if H['p2mr_sign_script'](tree, -1, []) == H['p2mr_sign_script'](tree, 2, []) else 'something else', True)
w = H['p2mr_sign_script'](tree, -1, [])
P('    that witness is a correct one for a real leaf: %s' % ws.judge(H['p2mr_output_script'](tree), w))
site('p2mr_sign_script: script_tree = [A, B, C], script_num = 2', lambda: H['p2mr_sign_script']([A, B, C], 2, []), True)
site('bytes([leaf_version]) with leaf_version = 256', lambda: H['p2mr_output_script']((256, b'\x51')).hex(), True)
site('"inputs + [script, control_block]" with inputs a tuple', lambda: H['p2mr_sign_script'](tree, 0, (b'x',)), True)
site('p2mr_sign_script: info[script_num] with script_num = True', lambda: 'the witness of leaf 1' if H['p2mr_sign_script'](tree, True, []) == H['p2mr_sign_script'](tree, 1, []) else 'something else', True)
site('taproot_tree_helper: a branch given as a dict {0: A, 1: B, 2: C}', lambda: 'the output of the first two' if H['p2mr_output_script']({0: A, 1: B, 2: C}) == H['p2mr_output_script']([A, B]) else 'another output', True)
P('-- the same function in the pinned bip-0341.mediawiki (Taproot)')
t341 = open(src + '/bip-0341.mediawiki', encoding='utf-8').read()
m = re.search(r"(def taproot_tree_helper\(script_tree\):\n.*?)\n\ndef ", t341, re.S)
ns = {'ser_script': ws.ser_script, 'tagged_hash': H['tagged_hash']}; exec(m.group(1), ns)
same341 = ns['taproot_tree_helper']([A, B, C])[1] == ns['taproot_tree_helper']([A, B])[1]
P('taproot_tree_helper of BIP341 on [A, B, C]: Merkle root equals that of [A, B]: %s (the text is the same as in bip-waystone.md: %s)'
  % (same341, m.group(1) == [b for b in ws.blocks(src + '/bip-waystone.md') if b.startswith('def taproot_tree_helper')][0].rstrip('\n')))
P('-- the BIP 360 reference p2mr.py')
sys.path.insert(0, src)
import p2mr as hs
def to_hs(t): return {'leafVersion': t[0], 'script': t[1].hex()} if isinstance(t, tuple) else [to_hs(x) for x in t]
r360 = []
for name, fn in (('compute_merkle_root([A, B, C])', lambda: hs.compute_merkle_root(to_hs([A, B, C]))), ('compute_control_block(0, [A, B, C])', lambda: hs.compute_control_block(0, to_hs([A, B, C])))):
    try: fn(); r360.append('returns'); P('%-74s returns' % name)
    except ValueError as e: r360.append('ValueError'); P('%-74s ValueError: %s' % (name, e))
P('-- the node test framework (bitcoin-dev d8b78453, test/functional/test_framework)')
sys.path.insert(0, nodetf)
from test_framework.p2mr import p2mr_construct
info3 = p2mr_construct([('a', A[1], 0xc2), ('b', B[1], 0xc2), ('c', C[1], 0xc2)])
info2 = p2mr_construct([('a', A[1], 0xc2), ('b', B[1], 0xc2)])
P('p2mr_construct on a list of 3 leaves: %d leaves in the result, root differs from that of the first two: %s (it splits a longer list in halves)'
  % (len(info3.leaves), info3.merkle_root != info2.merkle_root))
ok = (len(silent) == 4 and silent[0].endswith('on a list of 3') and same341 and r360 == ['ValueError', 'ValueError'] and len(info3.leaves) == 3)
P('sites that return a result for a wrong argument: %d: %s' % (len(silent), '; '.join(silent)))
P('RESULT: argument_cases_tried=%d raised=%d returned=%d (a branch longer than two, as a list and as a dict, leaves elements out; the index -1 and the index True return a correct witness of a real leaf) '
  'bip341_text_same_behaviour=%s bip360_reference_refuses=%s node_framework_keeps_all_leaves=%s -> as_described=%s'
  % (cases[0], len(raised), len(silent), same341, r360 == ['ValueError', 'ValueError'], len(info3.leaves) == 3, 'yes' if ok else 'NO'))
sys.exit(0 if ok else 1)
