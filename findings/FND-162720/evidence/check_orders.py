# Reproduces the checks in finding.md. Python 3, standard library only, no network.
# Usage: python3 -I check_orders.py   (about one minute)
import hashlib, random
from math import isqrt

p = (1 << 521) - 1
M48 = (1 << 48) - 1
CURVE_B = int("0051953eb9618e1c9a1f929a21a0b68540eea2da725b99b315f3b8b489918ef1"
              "09e156193951ec7e937b1652c0bd3bb1bf073573df883d2c34f1ef451fd46b503f00", 16)
CURVE_N = 6864797660130609714981900799081393217269435300143305409394463459185543183397655394245057746333217197532963996371363321113864768612440380340372808892707005449

def blocks(seed, n):                       # POSIX srand48 / drand48, top byte per call
    x, out = ((seed << 16) | 0x330E) & M48, []
    for _ in range(n):
        bb = bytearray(20)
        for j in range(20):
            x = (0x5DEECE66D * x + 0xB) & M48
            bb[j] = x >> 40
        out.append(bytes(bb))
    return out

def b_of(s):                               # X9.62 SHA-1 expansion, principal root of -27/c
    c = int.from_bytes(hashlib.sha1(s).digest(), "big") & ((1 << 40) - 1)
    z = int.from_bytes(s, "big")
    for i in (1, 2, 3):
        c = (c << 160) | int.from_bytes(hashlib.sha1(((z + i) % (1 << 160)).to_bytes(20, "big")).digest(), "big")
    v = (-27 * pow(c % p, p - 2, p)) % p
    r = pow(v, (p + 1) // 4, p)
    return r if r * r % p == v else None

def dbl(P):                                # Jacobian, a = -3; None is infinity
    if P is None or P[1] == 0: return None
    X, Y, Z = P
    d = Z * Z % p; g = Y * Y % p; be = X * g % p; al = 3 * (X - d) * (X + d) % p
    X3 = (al * al - 8 * be) % p
    return (X3, (al * (4 * be - X3) - 8 * g * g) % p, ((Y + Z) ** 2 - g - d) % p)

def add(P, Q):
    if P is None: return Q
    if Q is None: return P
    (X1, Y1, Z1), (X2, Y2, Z2) = P, Q
    z1, z2 = Z1 * Z1 % p, Z2 * Z2 % p
    U1, U2 = X1 * z2 % p, X2 * z1 % p
    S1, S2 = Y1 * Z2 * z2 % p, Y2 * Z1 * z1 % p
    if U1 == U2: return dbl(P) if S1 == S2 else None
    H, R = (U2 - U1) % p, (S2 - S1) % p
    H2 = H * H % p; H3 = H * H2 % p
    X3 = (R * R - H3 - 2 * U1 * H2) % p
    return (X3, (R * (U1 * H2 - X3) - S1 * H3) % p, H * Z1 * Z2 % p)

def mul(k, P):
    R = None
    for bit in bin(k)[2:]:
        R = dbl(R)
        if bit == "1": R = add(R, P)
    return R

def point(b, rng):                         # random point on y^2 = x^3 - 3x + b
    while True:
        x = rng.randrange(p); f = (x ** 3 - 3 * x + b) % p; y = pow(f, (p + 1) // 4, p)
        if y and y * y % p == f: return (x, y, 1)

def kills(N, b, rng, k): return all(mul(N, point(b, rng)) is None for _ in range(k))

def probable_prime(n, rounds=40):
    if n % 2 == 0: return n == 2
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    rng = random.Random(n)
    for _ in range(rounds):
        x = pow(rng.randrange(2, n - 1), d, n)
        if x in (1, n - 1): continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1: break
        else: return False
    return True

HB = 2 * isqrt(p) + 2                      # |N - (p + 1)| <= 2 sqrt(p) for every order
def in_hasse(N): return abs(N - (p + 1)) <= HB

def orders_with_low_digits(low_hex, b, rng, scale=1):
    L, m = int(low_hex, 16), 16 ** len(low_hex)
    lo, hi = p + 1 - HB, p + 1 + HB
    j0, out = (lo // scale - L) // m, []
    for j in range(j0, j0 + (hi - lo) // (scale * m) + 3):
        N = scale * (L + j * m)
        if lo <= N <= hi and kills(N, b, rng, 2): out.append(N)
    return out

rng = random.Random(20261221)
S = blocks(871002724, 1136)
print("S_1135 seed matches:", S[1135].hex() == "d09e8800291cb85396cc6717393284aaa0da64ba",
      "| b_1135 == CURVE_B:", b_of(S[1135]) == CURVE_B,
      "| CURVE_N * P = O:", kills(CURVE_N, CURVE_B, rng, 2),
      "| admissible before S_1135:", sum(b_of(S[k]) is not None for k in range(1135)))

PRINTED = {  # sample orders as printed in the record under check (lines 188-189)
    8: "2000000000000000000000000000000000000000000000000000000000000000000265914154957be7229108bb29e2fca9035fab851af9960b2049ae94c4da6f26fb0",
    14: "1fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff20000000000000000000000000000000000000000000000000000000000000000086fac3bc45efe114997bf51dc718c42e271f517257b842a2a6ad39851b0a48090",
}
for k, s in PRINTED.items():
    b = b_of(S[k]); N0 = int(s, 16)
    print(f"i = {k}: printed {len(s)} hex digits, {N0.bit_length()} bits, inside Hasse interval: {in_hasse(N0)}")
    found = orders_with_low_digits(s[-64:], b, rng)
    for N in found:
        h = format(N, "x")
        print(f"   only in-interval value with the printed last 64 digits that kills random points: {h}")
        print(f"   {len(h)} hex digits; N*P = O for 6 more random points: {kills(N, b, rng, 6)};"
              f" probable prime N, N/2, N/4: {[probable_prime(N // d) for d in (1, 2, 4)]}; 3 | N: {N % 3 == 0}")
        print(f"   printed = true with {'two extra zeros' if k == 8 else 'a 66-digit prefix'}:",
              s == '2' + '00' + h[1:] if k == 8 else s == '1' + 'f' * 65 + h)

low = "4bebb418745bed292ac6f3ca7a621144db5f8c98a50a8a032cb91cb280886cd01"   # record line 75
bm = (-b_of(S[704])) % p
for N in orders_with_low_digits(low, bm, rng, scale=2):
    q = N // 2
    print(f"i = 704, -b: #E = 2*n' with n' = 0x{format(q, 'x')[:6]}...{format(q, 'x')[-12:]}, {q.bit_length()} bits,"
          f" probable prime: {probable_prime(q)}, N*P = O (6 points): {kills(N, bm, rng, 6)}")
