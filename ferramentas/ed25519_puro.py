# Ed25519 em Python puro (implementação de referência da RFC 8032, seção 6). Sem dependências.
import hashlib

p = 2**255 - 19
q = 2**252 + 27742317777372353535851937790883648493
d = -121665 * pow(121666, p - 2, p) % p
g_y = 4 * pow(5, p - 2, p) % p

def _inv(x): return pow(x, p - 2, p)
def _sha512(s): return hashlib.sha512(s).digest()
def _add(P, Q):
    A, B = (P[1] - P[0]) * (Q[1] - Q[0]) % p, (P[1] + P[0]) * (Q[1] + Q[0]) % p
    C, D = 2 * P[3] * Q[3] * d % p, 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % p, G * H % p, F * G % p, E * H % p)
def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1: Q = _add(Q, P)
        P = _add(P, P); s >>= 1
    return Q
def _eq(P, Q):
    return (P[0] * Q[2] - Q[0] * P[2]) % p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % p == 0
modp_sqrt_m1 = pow(2, (p - 1) // 4, p)
def _recover_x(y, sign):
    if y >= p: return None
    x2 = (y * y - 1) * _inv(d * y * y + 1)
    if x2 == 0: return None if sign else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0: x = x * modp_sqrt_m1 % p
    if (x * x - x2) % p != 0: return None
    if (x & 1) != sign: x = p - x
    return x
g_x = _recover_x(g_y, 0)
G = (g_x, g_y, 1, g_x * g_y % p)
def _compress(P):
    zinv = _inv(P[2]); x, y = P[0] * zinv % p, P[1] * zinv % p
    return int.to_bytes(y | ((x & 1) << 255), 32, 'little')
def _decompress(s):
    y = int.from_bytes(s, 'little'); sign = y >> 255; y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % p)
def _secret_expand(seed):
    h = _sha512(seed); a = int.from_bytes(h[:32], 'little')
    a &= (1 << 254) - 8; a |= (1 << 254)
    return a, h[32:]

def public_key(seed: bytes) -> bytes:
    a, _ = _secret_expand(seed)
    return _compress(_mul(a, G))

def sign(seed: bytes, msg: bytes) -> bytes:
    a, prefix = _secret_expand(seed)
    A = _compress(_mul(a, G))
    r = int.from_bytes(_sha512(prefix + msg), 'little') % q
    Rs = _compress(_mul(r, G))
    h = int.from_bytes(_sha512(Rs + A + msg), 'little') % q
    s = (r + h * a) % q
    return Rs + int.to_bytes(s, 32, 'little')

def verify(public: bytes, msg: bytes, signature: bytes) -> bool:
    if len(public) != 32 or len(signature) != 64: return False
    A = _decompress(public)
    if not A: return False
    Rs = signature[:32]; R = _decompress(Rs)
    if not R: return False
    s = int.from_bytes(signature[32:], 'little')
    if s >= q: return False
    h = int.from_bytes(_sha512(Rs + public + msg), 'little') % q
    return _eq(_mul(s, G), _add(R, _mul(h, A)))
