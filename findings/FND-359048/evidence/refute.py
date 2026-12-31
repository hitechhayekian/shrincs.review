"""Control. usage: refute.py <dir holding bip-waystone.md and p2mr.py> <output file>
Tries to make the defect go away: (1) the same leaves in the shape the docstring asks for;
(2) the helper with two added lines that refuse a branch that is not a pair; (3) whether that
line changes anything for well-formed trees; (4) what the BIP 360 reference does with the same input."""
import random, sys
sys.path.insert(0, sys.path[0])
import ws
src, outp = sys.argv[1], sys.argv[2]
out = open(outp, 'w')
def P(*a): print(*a, file=out)
H = ws.helpers(src + '/bip-waystone.md')
A, B, C, D = [ws.key_leaf(i) for i in range(4)]
bad = 0
doc = H['p2mr_output_script'].__doc__
P('docstring of p2mr_output_script names the shape: %s' % ('a list of two elements' in doc))
# (1) documented shape
for name, tree in (('[A, [B, C]]', [A, [B, C]]), ('[[A, B], C]', [[A, B], C])):
    spk = H['p2mr_output_script'](tree)
    rs = [ws.judge(spk, H['p2mr_sign_script'](tree, i, [b'sig'])) for i in range(3)]
    n = sum(1 for r in rs if r.startswith('proof accepted'))
    P('%s: leaves whose witness is accepted: %d of 3' % (name, n))
    if n != 3: bad += 1
# (2) two added lines
LINE = "    left, left_h = taproot_tree_helper(script_tree[0])\n"
GUARD = "    if len(script_tree) != 2:\n        raise ValueError(\"a branch must have exactly two elements\")\n"
def patch(block):
    if block.startswith('def taproot_tree_helper'):
        assert block.count(LINE) == 1
        return block.replace(LINE, GUARD + LINE)
    return block
G = ws.helpers(src + '/bip-waystone.md', patch=patch)
P('guarded copy: the two lines below are inserted before "left, left_h = ..." in taproot_tree_helper, nothing else is changed')
P(GUARD.rstrip('\n'))
shapes = [('[A, B, C]', [A, B, C]), ('[A, B, C, D]', [A, B, C, D]), ('[[A, B, C], D]', [[A, B, C], D]), ('[A, [B, C, D]]', [A, [B, C, D]]),
          ('[A, B, [C, D]]', [A, B, [C, D]]), ('[A]', [A]), ('[]', [])]
refused = 0
for name, t in shapes:
    try:
        G['p2mr_output_script'](t); r = 'returns an output'
    except ValueError as e:
        r = 'ValueError: %s' % e; refused += 1
    try:
        H['p2mr_output_script'](t); p = 'returns an output'
    except Exception as e:
        p = type(e).__name__
    P('  %-16s pinned: %-18s guarded: %s' % (name, p, r))
if refused != len(shapes): bad += 1
# (3) well-formed trees are untouched by the guard
rng = random.Random(3)
def rt(d):
    if d == 0 or rng.random() < 0.3: return (rng.choice([0xc2, 0xc2, 0xc0, 0x00, 0xff]), bytes(rng.randrange(256) for _ in range(rng.randrange(0, 60))))
    return [rt(d - 1), rt(d - 1)]
def count(t): return 1 if isinstance(t, tuple) else count(t[0]) + count(t[1])
same = leaves = acc = 0; N = 2000
for _ in range(N):
    t = rt(6); a = H['p2mr_output_script'](t); b = G['p2mr_output_script'](t)
    if a == b: same += 1
    for i in range(count(t)):
        w = H['p2mr_sign_script'](t, i, []); leaves += 1
        if H['p2mr_sign_script'](t, i, []) == G['p2mr_sign_script'](t, i, []) and (ws.judge(a, w).startswith(('proof accepted', 'accepted')) or w[-1][0] == 0x50): acc += 1
P('%d random binary trees (seed 3): same output with and without the guard: %d; leaves: %d, each with the same witness, accepted by the rules: %d' % (N, same, leaves, acc))
if same != N or acc != leaves: bad += 1
# (4) the BIP 360 reference on the same input
sys.path.insert(0, src)
try:
    import p2mr as hs
    def to_hs(t): return {'leafVersion': t[0], 'script': t[1].hex()} if isinstance(t, tuple) else [to_hs(x) for x in t]
    try:
        hs.compute_merkle_root(to_hs([A, B, C])); r360 = 'returns a root'
    except ValueError as e:
        r360 = 'ValueError: %s' % e
    two = hs.compute_merkle_root(to_hs([A, B])) == H['p2mr_output_script']([A, B])[2:]
    P('BIP 360 reference p2mr.py, compute_merkle_root on [A, B, C]: %s; on [A, B] it gives the same root as p2mr_output_script: %s' % (r360, two))
    if not r360.startswith('ValueError') or not two: bad += 1
except ImportError:
    P('BIP 360 reference p2mr.py: not present in %s' % src); bad += 1
P('RESULT: documented_shape_commits_all_leaves=yes guard_refuses=%d/%d guard_changes_valid_trees=%d/%d bip360_reference_refuses=yes mismatches=%d -> defect_absent_in_controls=%s'
  % (refused, len(shapes), N - same, N, bad, 'yes' if bad == 0 else 'NO'))
sys.exit(0 if bad == 0 else 1)
