"""Reproduction. usage: lead.py <dir holding bip-waystone.md> <output file>
p2mr_output_script is given a branch that is a list of three elements."""
import itertools, sys, warnings
sys.path.insert(0, sys.path[0])
import ws
src, outp = sys.argv[1], sys.argv[2]
H = ws.helpers(src + '/bip-waystone.md')
out_script, sign, helper = H['p2mr_output_script'], H['p2mr_sign_script'], H['taproot_tree_helper']
out = open(outp, 'w')
def P(*a): print(*a, file=out)
A, B, C, D = [ws.key_leaf(i) for i in range(4)]
P('source:', src + '/bip-waystone.md')
P('leaves A, B, C, D: (0xc2, <0x01 || key> OP_CHECKSIG) with four different keys')
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    o3 = out_script([A, B, C])
n_warn = len(caught)
o2 = out_script([A, B])
P('p2mr_output_script([A, B, C]) =', o3.hex())
P('p2mr_output_script([A, B])    =', o2.hex())
same = o3 == o2
P('the two are equal: %s; exceptions raised: 0; warnings: %d' % (same, n_warn))
nested = [out_script([A, [B, C]]), out_script([[A, B], C])]
P('the two binary trees over A, B, C give other outputs: %s' % (o3 not in nested and nested[0] != nested[1]))
info, root = helper([A, B, C])
P('leaves the helper lists for [A, B, C]: %d (A: %s, B: %s, C: %s)' % (len(info), any(l == A for l, _ in info), any(l == B for l, _ in info), any(l == C for l, _ in info)))
# spending
res = []
for i, name in ((0, 'A'), (1, 'B')):
    r = ws.judge(o3, sign([A, B, C], i, [b'sig']))
    res.append(r); P('p2mr_sign_script([A, B, C], %d, ...) -> witness for %s: %s' % (i, name, r))
try:
    sign([A, B, C], 2, [b'sig']); third = 'returned a witness'
except IndexError as e:
    third = 'IndexError: %s' % e
P('p2mr_sign_script([A, B, C], 2, ...) -> %s' % third)
# can any control block of up to two levels made of the hashes in play put C under this output?
hs = [ws.leaf_hash(x) for x in (A, B, C)]
hs += [ws.th(b'TapBranch', min(a, b) + max(a, b)) for a, b in itertools.combinations(hs, 2)]
tried = ok_c = 0
for n in range(0, 3):
    for path in itertools.product(hs, repeat=n):
        tried += 1
        if ws.judge(o3, [b'sig', C[1], bytes([0xc2]) + b''.join(path)]).startswith('proof accepted'): ok_c += 1
P('control blocks for C built from the leaf and branch hashes of A, B, C, 0 to 2 levels: %d tried, %d accepted' % (tried, ok_c))
# longer flat lists and nested positions
flat = 0
for n in range(3, 9):
    leaves = [ws.key_leaf(i) for i in range(n)]
    if out_script(leaves) == out_script(leaves[:2]) and len(helper(leaves)[0]) == 2: flat += 1
P('flat lists of 3, 4, ..., 8 leaves that give the output of their first two leaves alone: %d of 6' % flat)
n1 = out_script([[A, B, C], D]) == out_script([[A, B], D])
n2 = out_script([A, [B, C, D]]) == out_script([A, [B, C]])
n3 = out_script([A, B, [C, D]]) == out_script([A, B])
P('one level down, [[A, B, C], D] equals [[A, B], D]: %s; [A, [B, C, D]] equals [A, [B, C]]: %s; a third element that is a subtree, [A, B, [C, D]] equals [A, B]: %s' % (n1, n2, n3))
w_n = sign([[A, B, C], D], 2, [b'sig'])
shift = w_n[-2] == D[1] and ws.judge(out_script([[A, B, C], D]), w_n).startswith('proof accepted')
P('in the nested shape no error comes: p2mr_sign_script([[A, B, C], D], 2, ...) returns a witness for D, the third leaf listed: %s' % shift)
holds = shift and same and len(info) == 2 and res == ['proof accepted, script would run'] * 2 and third.startswith('IndexError') and ok_c == 0 and flat == 6 and n1 and n2 and n3
P('RESULT: third_element_left_out=%s errors_raised=0 warnings=%d leaves_listed=%d spend_A_B=%d/2 spend_C=%s flat_lists=%d/6 nested=%d/3 nested_index_shifts=%s -> defect_reproduced=%s'
  % (same, n_warn, len(info), sum(1 for r in res if r.startswith('proof accepted')), 'IndexError' if third.startswith('IndexError') else 'witness', flat, n1 + n2 + n3, shift, 'yes' if holds else 'NO'))
sys.exit(0 if holds else 1)
