#!/bin/sh
# Builds the driver against the pinned node's consensus library and runs it, then compares
# the bytes it found invalid with the list of bip-waystone.md line 264 (listed.txt, written
# by claims.py from the pinned text). Writes /work/repro/leafver.out.
set -u
cd /work/repro/leafver
clang++ -std=c++20 -O2 -I/work/pin/src -I/build/c/src firstbyte.cpp /build/c/lib/libbitcoin_consensus.a \
  /build/c/lib/libbitcoin_crypto.a /build/c/src/secp256k1/lib/libsecp256k1.a -o /build/firstbyte > build.log 2>&1
echo "COMPILE_EXIT=$?" >> build.log
timeout -k 10 3000 /build/firstbyte > firstbyte.raw 2> firstbyte.err
echo "RUN_EXIT=$?" >> firstbyte.raw
python3 - <<'PY'
import re
raw = open('/work/repro/leafver/firstbyte.raw').read()
listed = set(int(x, 16) for x in open('/work/repro/leafver/listed.txt').read().split())
inv = set(int(x, 16) for x in re.search(r'INVALID_FIRST_BYTES: (.*)', raw).group(1).split())
valid = set(range(256)) - inv
out = open('/work/repro/leafver.out', 'w')
def P(*a): print(*a, file=out)
P(raw.strip())
P()
P('listed at line 264: %d values; found invalid as the first byte of a P2WSH script: %d values' % (len(listed), len(inv)))
a = sorted(listed & valid); b = sorted(inv - listed)
P('listed but a valid first byte (a script starting with it was spent): %d %s' % (len(a), ' '.join('0x%02x' % x for x in a)))
P('invalid as a first byte but not listed: %d %s' % (len(b), ' '.join('0x%02x' % x for x in b)))
runok = 'RUN_EXIT=0' in raw
P('RESULT: listed=%d invalid_found=%d listed_but_valid=%d invalid_not_listed=%d (%s) run_exit_0=%s'
  % (len(listed), len(inv), len(a), len(b), ' '.join('0x%02x' % x for x in b), runok))
PY
