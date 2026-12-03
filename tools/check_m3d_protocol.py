"""Conti e controlli del protocollo preregistrato di M3.d (docs/evidence/M3d-protocollo.md).

Uso: python3 -S tools/check_m3d_protocol.py            controlli, numeri del protocollo, impronte degli elenchi
     python3 -S tools/check_m3d_protocol.py --elenco   in più gli elenchi canonici dei parametri (§3.7 del protocollo)

Genera con std::mt19937_64 (riscritto qui, verificato col valore prescritto dallo standard) i parametri delle
fixture di sviluppo e del gate, verifica i vincoli di C-03 §9.1 e del protocollo, la disgiunzione dei due insiemi,
l'esattezza in f64 della somma del kernel sulle fixture delle metriche, e calcola in aritmetica razionale i bound
della verità della scena. Non calcola alcuna risposta dei candidati sulle scene: nessuna misura.
Uscita 0 se ogni controllo passa; altrimenti sys.exit con la diagnosi.
"""

import glob
import hashlib
import os
import re
import sys
from fractions import Fraction as F

import check_demosaic_weights as W

MASK64 = (1 << 64) - 1
M = 9  # margine dei pixel interni (protocollo §2.1)
KR = {"bl": 8, "zp": 4, "gr": 2, "st": 4}
INTERIOR = {"bl": 128, "zp": 192, "gr": 64, "st": 64}
SEEDS = {
    "sviluppo": {"bl": 202611114011, "zp": 202611114012, "gr": 202611114013, "st": 202611114014},
    "gate": {"bl": 202611114073, "zp": 202611114058, "gr": 202611114086, "st": 202611114029},
    "tempo": {"bl": 202611114091, "zp": 202611114092, "gr": 202611114093, "st": 202611114094},
}
# Classe dei parametri reali (parità, protocollo §3.8) e insieme che fissa kappa, griglie e obliquo.
CLASS = {"sviluppo": 0, "gate": 1, "tempo": 0}
STRUCT = {"sviluppo": "sviluppo", "gate": "gate", "tempo": "sviluppo"}
OTHER_SEEDS = {"ker": 202611114041, "msk": 202611114042, "e2e": 202611114043}
PATTERN_NAMES = ("RGGB", "BGGR", "GRBG", "GBRG")
BL_J = 6
BL_NMAX = 63          # frequenze n/256 con |n| <= 63: dentro |f| < 1/4 (H-BL di R e B, quindi anche di G)
BL_MU = (1600, 2400)
BL_AMAX = 66
ZP_M = {"sviluppo": (46, 48, 50), "gate": (47, 49, 51)}  # kappa = m / 8192
ZP_T = 8              # p0 = centro dell'interno + t/2, t in [-8, 8]
GR_W = 64
GR_GRID = {
    "sviluppo": {"axis": tuple(range(1, 32, 2)), "diag": tuple(range(1, 23, 2))},
    "gate": {"axis": tuple(n for n in range(2, 32, 2) if n != 16), "diag": tuple(n for n in range(2, 23, 2) if n != 16)},
}
ST_OBLIQUE = {"sviluppo": (2, 1), "gate": (3, 1)}  # normale (a, b) del gradino obliquo
ST_A = (1536, 2048)
ST_D = (256, 1024)
ST_T = 2
X_LO, X_HI = 2 ** 9, 2 ** 12  # intervallo dei campioni della CFA delle fixture delle metriche (protocollo §5.1)


def fail(msg):
    sys.exit("CONTROLLO FALLITO: " + msg)


class MT64:
    """std::mt19937_64 ([rand.predef]): parametri e inizializzazione da seed fissati dallo standard C++."""

    def __init__(self, seed):
        self.mt = [0] * 312
        self.mt[0] = seed & MASK64
        for i in range(1, 312):
            prev = self.mt[i - 1]
            self.mt[i] = (6364136223846793005 * (prev ^ (prev >> 62)) + i) & MASK64
        self.idx = 312

    def _twist(self):
        mt = self.mt
        for i in range(312):
            x = (mt[i] & 0xFFFFFFFF80000000) | (mt[(i + 1) % 312] & 0x7FFFFFFF)
            xa = x >> 1
            if x & 1:
                xa ^= 0xB5026F5AA96619E9
            mt[i] = mt[(i + 156) % 312] ^ xa
        self.idx = 0

    def next(self):
        if self.idx >= 312:
            self._twist()
        x = self.mt[self.idx]
        self.idx += 1
        x ^= (x >> 29) & 0x5555555555555555
        x ^= (x << 17) & 0x71D67FFFEDA60000
        x ^= (x << 37) & 0xFFF7EEE000000000
        x ^= x >> 43
        return x & MASK64

    def draw(self, lo, hi):
        """Intero uniforme in [lo, hi]: rifiuto delle parole w < 2^64 mod n, poi lo + w mod n."""
        n = hi - lo + 1
        t = (1 << 64) % n
        while True:
            w = self.next()
            if w >= t:
                return lo + w % n


def check_mt():
    g = MT64(5489)
    v = 0
    for _ in range(10000):
        v = g.next()
    if v != 9981545732273789042:
        fail("mt19937_64: il 10000° valore col seed di default non è quello prescritto dallo standard")


def draw_class(g, lo, hi, par):
    """Intero di [lo, hi] con la parità par: lo' = primo valore della classe, lo' + 2 * draw(0, (hi - lo') // 2)."""
    first = lo + ((par - lo) % 2)
    return first + 2 * g.draw(0, (hi - first) // 2)


def head(g):
    return PATTERN_NAMES[g.draw(0, 3)], g.draw(0, 1), g.draw(0, 1)


def gen_bl(s, g):
    par = CLASS[s] == 1
    cl = CLASS[s]
    out = []
    for k in range(KR["bl"]):
        pat, xo, yo = head(g)
        mu = [draw_class(g, *BL_MU, cl) for _ in range(3)]
        comps, seen = [], set()
        for _ in range(BL_J):
            while True:
                nx, ny = g.draw(-BL_NMAX, BL_NMAX), g.draw(0, BL_NMAX)
                if ny == 0 and nx <= 0:
                    continue
                if ((nx + ny) % 2 == 0) != par:
                    continue
                if (nx, ny) in seen:
                    continue
                break
            seen.add((nx, ny))
            ph = draw_class(g, 0, 255, cl)
            a = [draw_class(g, 0, BL_AMAX, cl) for _ in range(3)]
            comps.append((nx, ny, ph, a))
        out.append({"k": k, "pat": pat, "xo": xo, "yo": yo, "mu": mu, "comps": comps})
    return out


def gen_zp(s, g):
    out = []
    for k in range(KR["zp"]):
        pat, xo, yo = head(g)
        cl = CLASS[s]
        mu, amp = draw_class(g, *BL_MU, cl), draw_class(g, 256, 400, cl)
        m = ZP_M[STRUCT[s]][g.draw(0, 2)]
        tx, ty = draw_class(g, -ZP_T, ZP_T, cl), draw_class(g, -ZP_T, ZP_T, cl)
        out.append({"k": k, "pat": pat, "xo": xo, "yo": yo, "mu": mu, "A": amp, "m": m, "tx": tx, "ty": ty})
    return out


def gen_gr(s, g):
    out = []
    for k in range(KR["gr"]):
        pat, xo, yo = head(g)
        cl = CLASS[s]
        out.append({"k": k, "pat": pat, "xo": xo, "yo": yo, "mu": draw_class(g, *BL_MU, cl),
                    "A": draw_class(g, 256, 400, cl), "ph": draw_class(g, 0, 63, cl)})
    return out


def signed(g, cl):
    mag = draw_class(g, *ST_D, cl)
    return -mag if g.draw(0, 1) else mag


def gen_st(s, g):
    out = []
    for k in range(KR["st"]):
        pat, xo, yo = head(g)
        cl = CLASS[s]
        a = draw_class(g, *ST_A, cl)
        d = signed(g, cl)
        c1a = [draw_class(g, *ST_A, cl) for _ in range(3)]
        c1r, c1b = signed(g, cl), signed(g, cl)
        c2a = [draw_class(g, *ST_A, cl) for _ in range(3)]
        c2g = signed(g, cl)
        ts = [draw_class(g, -ST_T, ST_T, cl) for _ in range(15)]
        steps = [
            ([a, a, a], [d, d, d]),
            (c1a, [c1r, 0, c1b]),
            (c2a, [0, c2g, 0]),
        ]
        out.append({"k": k, "pat": pat, "xo": xo, "yo": yo, "a": a, "d": d, "c1a": c1a, "c1r": c1r, "c1b": c1b,
                    "c2a": c2a, "c2g": c2g, "ts": ts, "steps": steps})
    return out


def listing(s, sub, reals):
    lines = []
    for r in reals:
        base = "%s %s %d %s %d %d" % (s, sub, r["k"], r["pat"], r["xo"], r["yo"])
        if sub == "bl":
            f = [base, "%d %d %d" % tuple(r["mu"])]
            for nx, ny, ph, a in r["comps"]:
                f.append("%d %d %d %d %d %d" % (nx, ny, ph, a[0], a[1], a[2]))
        elif sub == "zp":
            f = [base, "%d %d %d %d %d" % (r["mu"], r["A"], r["m"], r["tx"], r["ty"])]
        elif sub == "gr":
            f = [base, "%d %d %d" % (r["mu"], r["A"], r["ph"])]
        else:
            f = [base, "%d %d" % (r["a"], r["d"]), "%d %d %d %d %d" % (*r["c1a"], r["c1r"], r["c1b"]),
                 "%d %d %d %d" % (*r["c2a"], r["c2g"]), " ".join("%d" % t for t in r["ts"])]
        lines.append(" ".join(f) + "\n")
    return "".join(lines)


def check_bl(s, reals, sum_abs_w):
    par = CLASS[s] == 1
    for r in reals:
        for nx, ny, _, _ in r["comps"]:
            if not (abs(nx) <= BL_NMAX and 0 <= ny <= BL_NMAX and F(BL_NMAX, 256) < F(1, 4)):
                fail("bl: frequenza fuori dalla regione H-BL")
            if ((nx + ny) % 2 == 0) != par or (nx, ny) == (0, 0):
                fail("bl: classe di parità della frequenza")
        for c in range(3):
            amp = sum(comp[3][c] for comp in r["comps"])
            lo, hi = r["mu"][c] - amp, r["mu"][c] + amp
            if not (X_LO + 1 <= lo and hi <= X_HI - 1):
                fail("bl %s k=%d: valori del canale %d fuori da [2^9 + 1, 2^12 - 1]" % (s, r["k"], c))
        amax = max(sum(comp[3][c] for comp in r["comps"]) for c in range(3))
        if not r["mu"][1] > sum_abs_w * (amax + 1):
            fail("bl %s k=%d: mu_G <= (195/64)(A_max + 1)" % (s, r["k"]))


def zp_two_c0():
    """2 c0, con c0 = M + (W - 1)/2 centro dell'interno: u = 2x - 2 c0 - tx, v = 2y - 2 c0 - ty, r^2 = (u^2 + v^2)/4."""
    return 2 * M + INTERIOR["zp"] - 1


def zp_band(m, q):
    """Banda di nu = kappa r per q = u^2 + v^2: nu^2 = m^2 q / (4 * 8192^2). 1..4, 0 oltre 1/2."""
    lhs = m * m * q * 16  # confronto con (j/8)^2: nu^2 >= (j/8)^2  <=>  16 m^2 q >= j^2 8192^2
    for j in range(1, 4):
        if lhs < j * j * 8192 * 8192:
            return j
    if lhs <= 16 * 8192 * 8192:
        return 4
    return 0


def check_zp(s, reals):
    two_c0 = zp_two_c0()
    w = INTERIOR["zp"]
    size = w + 2 * M
    mins = [None] * 4
    for r in reals:
        if r["m"] not in ZP_M[STRUCT[s]]:
            fail("zp: kappa fuori dall'insieme")
        counts = [0] * 4
        margin = 120
        for y in range(-margin, size + margin):
            v = 2 * y - two_c0 - r["ty"]
            for x in range(-margin, size + margin):
                u = 2 * x - two_c0 - r["tx"]
                b = zp_band(r["m"], u * u + v * v)
                if b == 0:
                    continue
                inside = M <= x <= M + w - 1 and M <= y <= M + w - 1
                if not inside:
                    fail("zp %s k=%d: pixel con nu <= 1/2 fuori dal dominio interno (%d, %d)" % (s, r["k"], x, y))
                counts[b - 1] += 1
        for i in range(4):
            if counts[i] == 0:
                fail("zp %s k=%d: banda %d vuota" % (s, r["k"], i + 1))
            mins[i] = counts[i] if mins[i] is None else min(mins[i], counts[i])
        if not (X_LO + 1 <= r["mu"] - r["A"] and r["mu"] + r["A"] <= X_HI - 1):
            fail("zp: valori fuori da [2^9 + 1, 2^12 - 1]")
    return mins


def gr_vectors(s):
    vecs = []
    for theta in (0, 90, 45, 135):
        grid = GR_GRID[STRUCT[s]]["axis" if theta in (0, 90) else "diag"]
        for n in grid:
            k = {0: (n, 0), 90: (0, n), 45: (n, n), 135: (-n, n)}[theta]
            vecs.append((theta, n, k))
    return vecs


def check_gr(s, reals):
    w = GR_W
    half = w // 2
    for theta, n, (kx, ky) in gr_vectors(s):
        if theta in (0, 90):
            if not F(n, w) < F(1, 2):
                fail("gr: f >= 1/2")
        elif not 2 * n * n < w * w // 4 * 1:  # f = n sqrt(2)/64 < 1/2  <=>  2 n^2 < 1024
            fail("gr: f >= 1/2 in diagonale")
        km = (kx % w, ky % w)
        neg = (-kx % w, -ky % w)
        if km == (0, 0) or ((2 * kx) % w, (2 * ky) % w) == (0, 0):
            fail("gr: k nullo o 2k nullo modulo 1")
        for vx, vy in ((half, 0), (0, half), (half, half)):
            rep = ((kx + vx) % w, (ky + vy) % w)
            if rep in (km, neg, (0, 0)):
                fail("gr %s theta=%d n=%d: replica coincidente con +-k o con 0" % (s, theta, n))
    for r in reals:
        if not (X_LO + 1 <= r["mu"] - r["A"] and r["mu"] + r["A"] <= X_HI - 1):
            fail("gr: valori fuori da [2^9 + 1, 2^12 - 1]")
    return len(gr_vectors(s))


def st_edges(s):
    """Normali intere (a, b) e termine noto 2c (intero dispari + 2 t) delle cinque orientazioni: lato b se 2(a x + b y) > 2c."""
    a, b = ST_OBLIQUE[STRUCT[s]]
    mid = M + INTERIOR["st"] // 2 - 1  # 40: il centro dell'interno è (40.5, 40.5)
    return (
        ("0", (1, 0), lambda t: 2 * mid + 1 + 2 * t),
        ("90", (0, 1), lambda t: 2 * mid + 1 + 2 * t),
        ("45", (1, 1), lambda t: 4 * mid + 3 + 2 * t),
        ("135", (-1, 1), lambda t: 1 + 2 * t),
        ("obl", (a, b), lambda t: 2 * (a + b) * mid + 1 + 2 * t),
    )


def check_st(s, reals, sum_abs_w):
    w = INTERIOR["st"]
    lo_i, hi_i = M, M + w - 1
    hmax = F(0)
    for r in reals:
        for si, (lev_a, dlt) in enumerate(r["steps"]):
            levels = []
            for c in range(3):
                levels += [lev_a[c], lev_a[c] + dlt[c]]
            if not all(X_LO <= v < X_HI for v in levels):
                fail("st %s k=%d: livelli fuori da [2^9, 2^12)" % (s, r["k"]))
            if max(abs(x) for x in dlt) == 0:
                fail("st: gradino senza salto")
            if si > 0 and 0 not in dlt:
                fail("st: gradino cromatico senza un canale invariato")
            ell = F(min(levels) + max(levels), 2)
            half = F(max(levels) - min(levels), 2)
            vmax = ell + sum_abs_w * half
            hmax = max(hmax, half_ulp32_bound(vmax))
            for oi, (name, (a, b), c2) in enumerate(st_edges(s)):
                c2v = c2(r["ts"][si * 5 + oi])
                sides = set()
                for y in range(lo_i, hi_i + 1):
                    for x in range(lo_i, hi_i + 1):
                        val = 2 * (a * x + b * y)
                        if val == c2v:
                            fail("st: centro di pixel sul bordo del gradino")
                        sides.add(val > c2v)
                if sides != {True, False}:
                    fail("st: il bordo non attraversa l'interno")
                if name in ("0", "90", "45", "135"):
                    norm2 = a * a + b * b
                    # linee parallele al bordo: a x + b y = L intero, distanza |2L - c2| / (2 sqrt(norm2)) <= M
                    lines = [L for L in range(-300, 300) if (2 * L - c2v) ** 2 <= 4 * M * M * norm2]
                    for L in lines:
                        n = sum(1 for y in range(lo_i, hi_i + 1) for x in range(lo_i, hi_i + 1) if a * x + b * y == L)
                        n -= n % 2
                        if n < 2:
                            fail("st: linea dello zipper con meno di 2 campioni")
    return hmax


def half_ulp32_bound(vmax):
    """Mezzo ulp f32 massimo per |V| <= vmax (V normale f32): 2^(e - 24) con 2^e <= vmax < 2^(e+1)."""
    e = 0
    while F(2) ** (e + 1) <= vmax:
        e += 1
    while F(2) ** e > vmax:
        e -= 1
    return F(2) ** (e - 24)


def gamma(n, u):
    return n * u / (1 - n * u)


def truth_bounds():
    """Bound della verità della scena (protocollo §4): routine trigonometrica in long double, somma, arrotondamento f64."""
    uL, u = F(1, 2 ** 64), F(1, 2 ** 53)
    pi_over_4_hi = F(7854, 10000)
    if not F(785398163397448, 10 ** 15) < pi_over_4_hi:
        fail("maggiorazione di pi/4")
    arg = F(1, 2 ** 62) / 8 + uL * pi_over_4_hi * (1 + uL)
    xmax = pi_over_4_hi + arg
    ymax = xmax * xmax * (1 + uL)
    fact = [1]
    for i in range(1, 26):
        fact.append(fact[-1] * i)
    for i in range(2, 24):
        odd = fact[i]
        while odd % 2 == 0:
            odd //= 2
        if odd >= 2 ** 64:
            fail("%d! non esatto in long double" % i)
    rem_cos = xmax ** 24 / fact[24]
    rem_sin = xmax ** 25 / fact[25]
    sum_cos = sum(ymax ** i / fact[2 * i] for i in range(12))       # sum |c_i| y^i del coseno (i = 0..11)
    sum_sin = sum(ymax ** i / fact[2 * i + 1] for i in range(12))   # del polinomio q(y) del seno, sin x = x q(y)
    dcos = sum(i * ymax ** (i - 1) / fact[2 * i] for i in range(1, 12))
    dsin = sum(i * ymax ** (i - 1) / fact[2 * i + 1] for i in range(1, 12))
    horner = gamma(23, uL)
    err_cos = arg + rem_cos + horner * sum_cos + dcos * uL * ymax
    err_sin = arg + rem_sin + xmax * (horner * sum_sin + dsin * uL * ymax) + gamma(1, uL) * xmax * sum_sin
    beta_trig = max(err_cos, err_sin)
    if not beta_trig <= F(1, 2 ** 58):
        fail("bound della routine trigonometrica oltre 2^-58")
    # verità s = mu + sum_j a_j c_j in long double (J termini), poi un arrotondamento a f64 (valori < 2^12)
    out = {}
    for sub, j, amax in (("bl", BL_J, BL_J * BL_AMAX), ("zp", 1, 400), ("gr", 1, 400)):
        mag = F(BL_MU[1]) + amax
        b = amax * beta_trig + gamma(2 * j, uL) * mag + F(1, 2 ** 42)
        if not b <= F(1, 2 ** 41):
            fail("bound della verità di %s oltre 2^-41" % sub)
        out[sub] = b
    out["st"] = F(0)
    beta_c = beta_trig + F(1, 2 ** 54)
    if not beta_c <= F(1, 2 ** 53):
        fail("bound delle funzioni di base oltre 2^-53")
    return beta_trig, out, beta_c, (rem_cos, rem_sin)


def log2_bound(x):
    if x == 0:
        return "0"
    e = 0
    while F(2) ** e < x:
        e += 1
    while F(2) ** (e - 1) >= x:
        e -= 1
    return "<= 2^%d (%.3e)" % (e, float(x))


def check_disjoint(params):
    def sym(nx, ny):
        out = set()
        for a, b in ((nx, ny), (ny, nx)):
            for sa in (1, -1):
                for sb in (1, -1):
                    out.add((sa * a, sb * b))
        return out
    dev = set()
    for r in params["sviluppo"]["bl"]:
        for nx, ny, _, _ in r["comps"]:
            dev |= sym(nx, ny)
    for r in params["gate"]["bl"]:
        for nx, ny, _, _ in r["comps"]:
            if (nx, ny) in dev:
                fail("bl: frequenza del gate uguale, a meno di simmetrie del quadrato, a una di sviluppo")
    if set(ZP_M["sviluppo"]) & set(ZP_M["gate"]):
        fail("zp: insiemi di kappa non disgiunti")
    for key in ("axis", "diag"):
        if set(GR_GRID["sviluppo"][key]) & set(GR_GRID["gate"][key]):
            fail("gr: griglie non disgiunte")
    a, b = ST_OBLIQUE["sviluppo"]
    c, d = ST_OBLIQUE["gate"]
    if a * d == b * c or a * c == -b * d:
        fail("st: orientazioni oblique uguali o simmetriche")
    if {(a, b), (b, a)} & {(c, d), (d, c)}:
        fail("st: orientazioni oblique trasposte")
    for sub in ("bl", "zp", "gr", "st"):
        vals = {}
        cfg = {}
        for s in ("sviluppo", "gate"):
            vals[s], cfg[s] = {}, set()
            for r in params[s][sub]:
                for name, v in real_values(sub, r):
                    vals[s].setdefault(name, set()).add(v)
                cfg[s] |= set(configs(s, sub, r))
        for name in vals["sviluppo"]:
            if vals["sviluppo"][name] & vals["gate"].get(name, set()):
                fail("%s: il parametro reale %s ha valori comuni a sviluppo e gate" % (sub, name))
        if cfg["sviluppo"] & cfg["gate"]:
            fail("%s: una configurazione d'immagine del gate coincide con una di sviluppo" % sub)
    seeds = [v for s in SEEDS.values() for v in s.values()] + list(OTHER_SEEDS.values())
    if len(set(seeds)) != len(seeds):
        fail("seed ripetuti")
    if any(not 202611114000 <= v <= 202611114099 for v in seeds):
        fail("seed fuori dal blocco di 12 cifre 2026111140xx")
    here = os.path.dirname(os.path.abspath(__file__))
    files = [f for f in glob.glob(os.path.join(here, "..", "docs", "evidence", "*protocollo*.md"))
             if not os.path.basename(f).startswith("M3d-")]
    used = set()
    for f in files:
        with open(f, encoding="utf-8") as fh:
            used |= {int(t) for t in re.findall(r"\b2026\d{6,9}\b", fh.read())}
    if set(seeds) & used:
        fail("seed già scritti in un altro protocollo di docs/evidence")
    return len(files)


def real_values(sub, r):
    """Parametri reali di una realizzazione (protocollo §3.8): (nome, valore)."""
    if sub == "bl":
        out = [("mu", v) for v in r["mu"]]
        for _, _, ph, a in r["comps"]:
            out += [("ph", ph)] + [("a", v) for v in a]
        return out
    if sub == "zp":
        return [("mu", r["mu"]), ("A", r["A"]), ("m", r["m"]), ("t", r["tx"]), ("t", r["ty"])]
    if sub == "gr":
        return [("mu", r["mu"]), ("A", r["A"]), ("ph", r["ph"])]
    out = [("t", t) for t in r["ts"]]
    for lev, dlt in r["steps"]:
        out += [("a", v) for v in lev] + [("|D|", abs(v)) for v in dlt if v != 0]
    return out


def configs(s, sub, r):
    """Configurazioni d'immagine senza l'indice k: tutto ciò che fissa i campioni di un'immagine."""
    h = (r["pat"], r["xo"], r["yo"])
    if sub == "bl":
        return [h + (tuple(r["mu"]), tuple((nx, ny, ph, tuple(a)) for nx, ny, ph, a in r["comps"]))]
    if sub == "zp":
        return [h + (r["mu"], r["A"], r["m"], r["tx"], r["ty"])]
    if sub == "gr":
        return [h + (r["mu"], r["A"], r["ph"], k) for _, _, k in gr_vectors(STRUCT[s])]
    out = []
    for si, (lev, dlt) in enumerate(r["steps"]):
        for oi, (_, normal, _) in enumerate(st_edges(STRUCT[s])):
            out.append(h + (tuple(lev), tuple(dlt), normal, r["ts"][si * 5 + oi]))
    return out


def main():
    show = "--elenco" in sys.argv[1:]
    if [a for a in sys.argv[1:] if a != "--elenco"]:
        sys.exit("uso: python3 -S tools/check_m3d_protocol.py [--elenco]")
    check_mt()
    print("# Protocollo M3.d: conti e controlli")
    print("std::mt19937_64: 10000° valore col seed di default = 9981545732273789042 (standard): ok")
    tables = {
        "K-BIL": W.table_from_definition(W.eff_bilinear),
        "K-FS3": W.table_from_definition(lambda x, y, p, xo, yo, c: W.eff_freqsel(x, y, p, xo, yo, c, W.L3)),
        "K-FS11": W.table_from_definition(lambda x, y, p, xo, yo, c: W.eff_freqsel(x, y, p, xo, yo, c, W.L11)),
    }
    den = max(v.denominator for t in tables.values() for st in t for c in t[st] for v in t[st][c].values())
    sum_abs = {n: max(sum(abs(v) for v in t[st][c].values()) for st in t for c in t[st]) for n, t in tables.items()}
    sw = max(sum_abs.values())
    a_exp = den.bit_length() - 1
    if den != 2 ** a_exp or sw != F(195, 64):
        fail("pesi: denominatore non diadico o somma dei moduli diversa da 195/64")
    bits = 14 + 14 + a_exp  # |a_k| < 2^14, multiplo di 2^-(14 + a)
    if not (sw * X_HI < 2 ** 14 and bits <= 53):
        fail("esattezza f64 della somma del kernel non dimostrata")
    print("pesi: denominatore massimo 2^%d; max sum|w| = %s (K-BIL %s, K-FS3 %s, K-FS11 %s)"
          % (a_exp, sw, sum_abs["K-BIL"], sum_abs["K-FS3"], sum_abs["K-FS11"]))
    print("esattezza (§5.1): x in [2^9, 2^12) multiplo di 2^-14; termini e somme parziali multipli di 2^-%d con modulo"
          " < 2^14: %d bit <= 53: ok" % (14 + a_exp, bits))
    r_max = 6
    # distanza perpendicolare massima di una linea a 45 gradi raggiunta dal supporto: |x + y - c| <= 2 r - 1/2
    if not (F(2 * r_max * 2 - 1, 2) ** 2 / 2 < M * M and r_max < M):
        fail("M = %d non copre le linee dello zipper a 45 gradi o il supporto" % M)
    print("M = %d: supporto di raggio %d dentro l'immagine; linee a 45 gradi raggiunte a distanza <= %s/sqrt(2) < M: ok"
          % (M, r_max, F(4 * r_max - 1, 2)))
    print("bl: (195/64)(A_max + 1) = %.4f < mu_G minimo %d" % (float(sw * (BL_J * BL_AMAX + 1)), BL_MU[0]))
    params, digests = {}, {}
    for s in ("sviluppo", "gate", "tempo"):
        params[s] = {}
        for sub, gen in (("bl", gen_bl), ("zp", gen_zp), ("gr", gen_gr), ("st", gen_st)):
            params[s][sub] = gen(s, MT64(SEEDS[s][sub]))
            text = listing(s, sub, params[s][sub])
            digests[(s, sub)] = hashlib.sha256(text.encode("ascii")).hexdigest()
            if show:
                sys.stdout.write(text)
    hbl = half_ulp32_bound(F(BL_MU[1]) + sw * BL_J * BL_AMAX)
    hzg = half_ulp32_bound(F(BL_MU[1]) + sw * 400)
    hst = F(0)
    zmins = {}
    ngr = {}
    for s in ("sviluppo", "gate", "tempo"):
        check_bl(s, params[s]["bl"], sw)
        zmins[s] = check_zp(s, params[s]["zp"])
        ngr[s] = check_gr(s, params[s]["gr"])
        hst = max(hst, check_st(s, params[s]["st"], sw))
    nfiles = check_disjoint(params)
    print("vincoli di C-03 §9.1 e del protocollo su tutte le realizzazioni di sviluppo, del gate e del tempo: ok")
    print("disgiunzione sviluppo/gate: valori di ogni parametro reale di ogni sotto-fixture, configurazioni d'immagine"
          " di tutte le orientazioni, frequenze di bl a meno delle simmetrie del quadrato, kappa, griglie di gr, obliquo"
          " di st: ok")
    print("seed: distinti, nel blocco 2026111140xx, assenti dai %d protocolli di docs/evidence diversi da M3d: ok" % nfiles)
    for s in ("sviluppo", "gate"):
        per_r = {"bl": (8, 9), "zp": (8, 8), "gr": (4, ngr[s] + 4), "st": (2, 2)}
        n_p = sum(KR[sub] * per_r[sub][0] for sub in KR)
        n_e = sum(KR[sub] * per_r[sub][1] for sub in KR)
        print("confronti %s: P %d, E %d" % (s, n_p, n_e))
    n_max = INTERIOR["bl"] ** 2
    print("arrotondamento delle somme delle metriche: n u <= %.2e per n <= %d" % (float(n_max * F(1, 2 ** 53)), n_max))
    for s in ("sviluppo", "gate"):
        print("zp %s: pixel minimi per banda (1..4) = %s; gr %s: immagini per realizzazione = %d"
              % (s, ", ".join(str(c) for c in zmins[s]), s, ngr[s]))
    print("mezzo ulp f32 massimo delle uscite: bl %s, zp e gr %s, st %s" % (log2_bound(hbl), log2_bound(hzg), log2_bound(hst)))
    beta_trig, beta_s, beta_c, rem = truth_bounds()
    print("routine trigonometrica in long double: errore %s (resto di Taylor cos %.1e, sin %.1e)"
          % (log2_bound(beta_trig), float(rem[0]), float(rem[1])))
    for sub in ("bl", "zp", "gr", "st"):
        print("bound della verità beta_s di %s: %s ADU" % (sub, log2_bound(beta_s[sub])))
    print("bound delle funzioni di base di MTF (f64): %s" % log2_bound(beta_c))
    sg_min = F(BL_MU[0] - BL_J * BL_AMAX)
    sr_max = F(BL_MU[1] + BL_J * BL_AMAX)
    b = beta_s["bl"]
    ratio = b * (1 / sg_min + sr_max / sg_min ** 2) / (1 - b / sg_min)
    ymax = F(BL_MU[1]) + sw * 400
    mtf = 2 * 2 * ymax * beta_c / 256  # 2 sqrt(2) max|Y| beta_c / A con sqrt(2) <= 2, A >= 256
    print("propagazione della verità: E_c, E_tot, E^inf_c %s; E_RG, E_BG %s; MTF %s; O, Z 0"
          % (log2_bound(b), log2_bound(ratio), log2_bound(mtf)))
    lo, hi = W.gibbs_interval()
    scale = 10 ** 15
    thr = F((lo.numerator * scale) // lo.denominator, scale)
    if not thr <= lo or thr != F(89489872236083, 10 ** 15):
        fail("soglia di O diversa da C-03 §9.3")
    print("soglia di O: R_os in [%.15f, %.15f]; valore 0.089489872236083 (C-03 §9.3): ok" % (float(lo), float(hi)))
    print("composizione della catena (§8): max sum|w| = %s per K-FS11, %s per K-FS3, %s per K-BIL"
          % (sum_abs["K-FS11"], sum_abs["K-FS3"], sum_abs["K-BIL"]))
    for s in ("sviluppo", "gate"):
        side = {sub: INTERIOR[sub] + 2 * M for sub in KR}
        imgs = {"bl": 1, "zp": 1, "gr": ngr[s], "st": 15}
        if any(v % 2 for v in side.values()):
            fail("lato dispari: i tipi di sito non si dividono in quarti")
        pixels = sum(KR[sub] * imgs[sub] * side[sub] ** 2 for sub in KR)
        terms = []
        for name, t in tables.items():
            per_quad = sum(len(t[st][c]) for st in W.SITES for c in W.OUT if c != W.SITE_COLOR[st])
            terms.append("%s %.2e" % (name, pixels * F(per_quad, 4)))
        print("costo %s: %d pixel; termini dell'oracle, al più (tutti i pixel): %s" % (s, pixels, ", ".join(terms)))
    print("\nimpronte SHA-256 degli elenchi canonici dei parametri (§3.7):")
    for s in ("sviluppo", "gate", "tempo"):
        for sub in ("bl", "zp", "gr", "st"):
            print("%s %s %s" % (s, sub, digests[(s, sub)]))
    print("ESITO: tutti i controlli superati")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        sys.exit("check_m3d_protocol: errore inatteso: %r" % (e,))
