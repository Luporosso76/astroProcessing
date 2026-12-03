"""Conti di C-06 (resampling): tabella di Lanczos-3, bound di discretizzazione e di arrotondamento, controllati nel loro posto.

Uso: python3 -S tools/c06_conti.py                      controlla ogni numero scritto nel contratto e stampa i conti
     python3 -S tools/c06_conti.py --print              stampa i conti senza confronto
     python3 -S tools/c06_conti.py --write-table PATH   scrive la tabella di Lanczos-3 (binary64 little-endian) in PATH
Uscita 0 se ogni valore del contratto coincide con il calcolato nella cella o nella riga che lo dichiara; altrimenti la
diagnosi su stderr e uscita non nulla.

Tabella (C-06 §8.3): Lanczos-3 normalizzato a somma 1, fasi f = m/N con N = 2^14, pesi in virgola fissa a 52 bit
frazionari calcolati in aritmetica decimale a 60 cifre dalla forma chiusa in seno e coseno di f·pi/3 (il fattore comune
sin(pi f) si semplifica nella normalizzazione); un arrotondamento ambiguo ferma lo script.

Bound di discretizzazione (C-06 §6.3): eps_K(beta) = sup su |nu| <= beta e su ogni fase della risposta |H_K(nu, f) - 1|,
calcolato su una griglia (nu, f) con il resto dell'interpolazione bilineare (h^2/8 per la derivata seconda) e un margine
di 1E-11 per la valutazione in binary64; per la tabella la fase è finita (righe) e la quantizzazione si maggiora con
pi·beta·W1/N. Ogni valore si arrotonda per eccesso alla terza cifra significativa: il valore scritto non è mai minore
del bound.
"""

import hashlib
import math
import os
import struct
import sys
from decimal import Decimal, getcontext
from fractions import Fraction

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C06 = "docs/contracts/C-06-resampling.md"

U = 2.0**-53            # unità di arrotondamento binary64
N_PH = 2**14            # fasi della tabella di Lanczos-3
SCALE = 2**52           # virgola fissa dei pesi della tabella
T_TAB = 1048576         # tetto di ADR-06 per le tabelle dei kernel (byte)
L_MAX = 16              # |L_ij| massimo della parte lineare
T_MAX = 2**20           # |t_j| massimo della traslazione
DET_MIN = 2.0**-8       # |det L| minimo
Q_R = 1024              # soglia di fl(||L||_F^2) / fl(|det L|)
AXIS_MAX = 65536        # max_axis_length (fits.hpp:34): coordinate pixel < 2^16
DELTA_W = 2.0**-20      # margine della finestra d'ingresso
SIGMA_FLUX = 8.0        # sigma della gaussiana di FLUX-01 e SB-01 (pixel d'ingresso)
BANDS = [Fraction(1, 64), Fraction(1, 32), Fraction(1, 16), Fraction(1, 8), Fraction(3, 16), Fraction(1, 4),
         Fraction(5, 16), Fraction(3, 8), Fraction(7, 16), Fraction(1, 2)]
H2 = 1.0 / 2048         # passo di nu e di f per i kernel polinomiali
H_TAB = 1.0 / 1024      # passo di nu per le righe della tabella
MARGIN = 1e-11          # margine della valutazione in binary64
KERNELS = ["nearest", "bilinear", "bicubic", "lanczos3"]
TAPS = {"nearest": 1, "bilinear": 4, "bicubic": 16, "lanczos3": 36}
OFFSETS = {"nearest": (0, 1), "bilinear": (0, 1), "bicubic": (-1, 2), "lanczos3": (-2, 3)}


def gamma(n):
    return n * U / (1 - n * U)


def up3(x):
    """Arrotonda per eccesso alla terza cifra significativa, formato 1,23E-04."""
    if not x > 0 or not math.isfinite(x):
        sys.exit(f"c06_conti: valore non positivo o non finito: {x}")
    e = math.floor(math.log10(x))
    m = x / 10.0**e
    if m >= 10.0:
        m, e = m / 10.0, e + 1
    q = math.ceil(m * 100.0 - 1e-9) / 100.0
    if q < m:
        q += 0.01
    if q >= 10.0:
        q, e = q / 10.0, e + 1
    return f"{q:.2f}E{e:+03d}".replace(".", ",")


# --------------------------------------------------------------------------- tabella di Lanczos-3

def dec_pi():
    getcontext().prec = 70

    def atan_inv(n):
        x = Decimal(1) / n
        x2 = x * x
        s, t, k = Decimal(0), x, 0
        while True:
            term = t / (2 * k + 1)
            if term == 0:
                break
            s += term if k % 2 == 0 else -term
            t *= x2
            k += 1
        return s
    return 16 * atan_inv(5) - 4 * atan_inv(239)


def dec_sincos(a):
    s, c = Decimal(0), Decimal(0)
    t, k = Decimal(1), 0
    while True:
        if t == 0 or abs(t) < Decimal(10) ** -68:
            break
        if k % 2 == 0:
            c += t if (k // 2) % 2 == 0 else -t
        else:
            s += t if (k // 2) % 2 == 0 else -t
        k += 1
        t = t * a / k
    return s, c


def lanczos_row(m, pi, sqrt3):
    if m == 0:
        return [0, 0, SCALE, 0, 0, 0]
    f = Decimal(m) / Decimal(N_PH)
    sa, ca = dec_sincos(f * pi / 3)
    half = Decimal(1) / 2
    sin_k = {-2: -sqrt3 * half, -1: -sqrt3 * half, 0: Decimal(0), 1: sqrt3 * half, 2: sqrt3 * half, 3: Decimal(0)}
    cos_k = {-2: -half, -1: half, 0: Decimal(1), 1: half, 2: -half, 3: Decimal(-1)}
    g = []
    for k in range(-2, 4):
        s = sin_k[k] * ca - cos_k[k] * sa             # sin(k·pi/3 − f·pi/3) = sin(pi (k − f) / 3)
        sign = 1 if (k + 1) % 2 == 0 else -1          # sin(pi (k − f)) = (−1)^(k+1) sin(pi f)
        g.append(sign * s / ((Decimal(k) - f) ** 2))
    tot = sum(g)
    ints = []
    for gk in g:
        x = gk / tot * SCALE
        n = int(x.to_integral_value(rounding="ROUND_FLOOR"))
        frac = x - n
        if abs(frac - half) < Decimal(10) ** -40:
            sys.exit(f"c06_conti: arrotondamento ambiguo nella riga {m} della tabella")
        ints.append(n + 1 if frac > half else n)
    exact = [gk / tot * SCALE for gk in g]
    if 2 * m < N_PH:
        ints[2] = SCALE - (sum(ints) - ints[2])
    elif 2 * m == N_PH:
        d = SCALE - sum(ints)
        if d % 2:
            sys.exit("c06_conti: correzione dispari nella riga N/2")
        ints[2] += d // 2
        ints[3] += d // 2
    else:
        ints[3] = SCALE - (sum(ints) - ints[3])
    dev = max(abs(Decimal(n) - e) for n, e in zip(ints, exact))
    if dev > 3:
        sys.exit(f"c06_conti: la riga {m} dista più di 6·2^-53 dal Lanczos normalizzato")
    return ints


def lanczos_table():
    pi = dec_pi()
    sqrt3 = Decimal(3).sqrt()
    half_rows = [lanczos_row(m, pi, sqrt3) for m in range(N_PH // 2 + 1)]
    rows = list(half_rows)
    for m in range(N_PH // 2 + 1, N_PH):
        rows.append(list(reversed(half_rows[N_PH - m])))
    for m in (N_PH - 1, N_PH - 4093, (3 * N_PH) // 4 + 7):        # la regola diretta dà la riga rovesciata
        if lanczos_row(m, pi, sqrt3) != rows[m]:
            sys.exit(f"c06_conti: la riga {m} non coincide con la riga {N_PH - m} rovesciata")
    for m, r in enumerate(rows):
        if sum(r) != SCALE:
            sys.exit(f"c06_conti: la riga {m} non somma a 1")
    r = rows[N_PH // 2]
    if not (r[0] == r[5] and r[1] == r[4] and r[2] == r[3]):
        sys.exit("c06_conti: la riga N/2 non è simmetrica")
    return rows


def table_bytes(rows):
    out = bytearray()
    for r in rows:
        for n in r:
            out += struct.pack("<d", n / SCALE)
    return bytes(out)


# --------------------------------------------------------------------------- kernel polinomiali

KEYS = {-1: [0.0, -0.5, 1.0, -0.5], 0: [1.0, 0.0, -2.5, 1.5], 1: [0.0, 0.5, 2.0, -1.5], 2: [0.0, 0.0, -0.5, 0.5]}
BILIN = {0: [1.0, -1.0], 1: [0.0, 1.0]}


def peval(c, x):
    v = 0.0
    for a in reversed(c):
        v = v * x + a
    return v


def pder(c):
    return [i * c[i] for i in range(1, len(c))]


def psup(c, a, b):
    """sup di |p| su [a, b], p di grado <= 3: estremi e punti critici, più un margine."""
    pts = [a, b]
    d = pder(c)
    d = d + [0.0] * (3 - len(d)) if len(d) < 3 else d
    A, B, C = d[2], d[1], d[0]
    if abs(A) > 0:
        disc = B * B - 4 * A * C
        if disc >= 0:
            for r in ((-B + math.sqrt(disc)) / (2 * A), (-B - math.sqrt(disc)) / (2 * A)):
                if a < r < b:
                    pts.append(r)
    elif abs(B) > 0:
        r = -C / B
        if a < r < b:
            pts.append(r)
    return max(abs(peval(c, x)) for x in pts) * (1 + 1e-12) + 1e-15


def poly_eps(wts, bands):
    """eps(beta) per un kernel polinomiale simmetrico: f in [0, 1/2], nu in [0, beta]."""
    taps = sorted(wts)
    nf = int(round(0.5 / H2))
    nn = int(round(0.5 / H2))
    best = [0.0] * (nn + 1)
    for i in range(nf + 1):
        f = i * H2
        w = [peval(wts[m], f) for m in taps]
        d = [m - f for m in taps]
        z = [complex(math.cos(2 * math.pi * H2 * dk), math.sin(2 * math.pi * H2 * dk)) for dk in d]
        acc = [1 + 0j for _ in taps]
        for j in range(nn + 1):
            h = 0j
            for k in range(len(taps)):
                h += w[k] * acc[k]
                acc[k] *= z[k]
            v = abs(h - 1)
            if v > best[j]:
                best[j] = v
    sw = {m: psup(wts[m], 0.0, 0.5) for m in taps}
    sd1 = {m: psup(pder(wts[m]) or [0.0], 0.0, 0.5) for m in taps}
    sd2 = {m: psup(pder(pder(wts[m])) or [0.0], 0.0, 0.5) for m in taps}
    bnn = 4 * math.pi**2 * sum(max((m - 0.0) ** 2, (m - 0.5) ** 2) * sw[m] for m in taps)
    out = {}
    run = 0.0
    j = 0
    for beta in bands:
        jb = int(round(float(beta) / H2))
        while j <= jb:
            run = max(run, best[j])
            j += 1
        b = float(beta)
        bff = sum(sd2[m] + 4 * math.pi * b * sd1[m] + 4 * math.pi**2 * b * b * sw[m] for m in taps)
        out[beta] = run + H2 * H2 / 8 * (bnn + bff) + MARGIN
    return out


def poly_w1(wts):
    taps = sorted(wts)
    best = 0.0
    n = 4096
    for i in range(n + 1):
        f = i / n
        best = max(best, sum(abs(peval(wts[m], f)) for m in taps))
    lip = sum(psup(pder(wts[m]), 0.0, 1.0) for m in taps)
    return best + lip / (2 * n) + 1e-12


def table_eps(rows, bands):
    nn = int(round(0.5 / H_TAB))
    best = [0.0] * (nn + 1)
    bnn = 0.0
    w1 = 0.0
    for m in range(N_PH // 2 + 1):
        f = m / N_PH
        w = [n / SCALE for n in rows[m]]
        d = [k - f for k in range(-2, 4)]
        w1 = max(w1, sum(abs(x) for x in w))
        bnn = max(bnn, sum(dk * dk * abs(x) for dk, x in zip(d, w)))
        z = [complex(math.cos(2 * math.pi * H_TAB * dk), math.sin(2 * math.pi * H_TAB * dk)) for dk in d]
        a0, a1, a2, a3, a4, a5 = (1 + 0j,) * 6
        z0, z1, z2, z3, z4, z5 = z
        w0_, w1_, w2_, w3_, w4_, w5_ = w
        for j in range(nn + 1):
            v = abs(w0_ * a0 + w1_ * a1 + w2_ * a2 + w3_ * a3 + w4_ * a4 + w5_ * a5 - 1)
            if v > best[j]:
                best[j] = v
            a0 *= z0
            a1 *= z1
            a2 *= z2
            a3 *= z3
            a4 *= z4
            a5 *= z5
    w1 = max(w1, max(sum(abs(n) for n in r) / SCALE for r in rows))
    bnn *= 4 * math.pi**2
    out = {}
    run, j = 0.0, 0
    for beta in bands:
        jb = int(round(float(beta) / H_TAB))
        while j <= jb:
            run = max(run, best[j])
            j += 1
        out[beta] = run + H_TAB * H_TAB / 8 * bnn + math.pi * float(beta) * w1 / N_PH + MARGIN
    return out, w1


def table_ringing(rows):
    over, under = 0, 0
    for r in rows:
        for start in range(6):
            s = sum(r[start:])
            over = max(over, s - SCALE)
            under = min(under, s)
    return Fraction(over, SCALE), Fraction(under, SCALE)


def keys_ringing_and_moments():
    """Fatti esatti di Keys: sovraelongazione 2/27 a f = 1/3, sottoelongazione −2/27 a f = 2/3; momenti 1 e 2 nulli."""
    k = {m: [Fraction(c).limit_denominator(4) for c in KEYS[m]] for m in KEYS}

    def ev(c, x):
        v = Fraction(0)
        for a in reversed(c):
            v = v * x + a
        return v
    for i in range(1, 64):
        f = Fraction(i, 64)
        w = {m: ev(k[m], f) for m in k}
        if sum(w.values()) != 1:
            sys.exit("c06_conti: Keys non somma a 1")
        for j in (1, 2):
            if sum(w[m] * (m - f) ** j for m in w) != 0:
                sys.exit(f"c06_conti: momento {j} di Keys non nullo")
        if sum(w[m] * (m - f) ** 3 for m in w) == 0 and i not in (32,):
            sys.exit("c06_conti: momento 3 di Keys nullo fuori da f = 1/2")
    over = ev([-c for c in k[-1]], Fraction(1, 3))
    under = ev(k[2], Fraction(2, 3))
    return over, under


# --------------------------------------------------------------------------- errori di arrotondamento

def keys_weight_errors():
    """Errore assoluto di ogni peso di Keys con l'ordine di Horner normativo (C-06 §8.2), in unità di u.

    Bound del primo ordine: per ogni operazione arrotondata, u per il modulo del suo risultato esatto, propagato dai
    prodotti successivi per f <= 1; i moduli si maggiorano con il sup su [0, 1].
    """
    sup = lambda c: psup(c, 0.0, 1.0)
    e = {}
    # w_-1: t2 = -0.5 f + 1; t3 = t2 f; t4 = t3 - 0.5; t5 = t4 f
    e[-1] = sup([1.0, -0.5]) + sup([0.0, 1.0, -0.5]) + sup([-0.5, 1.0, -0.5]) + sup([0.0, -0.5, 1.0, -0.5])
    # w_0: t1 = 1.5 f; t2 = t1 - 2.5; t3 = t2 f; t4 = t3 f; t5 = t4 + 1
    e[0] = sup([0.0, 1.5]) + sup([-2.5, 1.5]) + sup([0.0, -2.5, 1.5]) + sup([0.0, 0.0, -2.5, 1.5]) + sup([1.0, 0.0, -2.5, 1.5])
    # w_1: t1 = -1.5 f; t2 = t1 + 2; t3 = t2 f; t4 = t3 + 0.5; t5 = t4 f
    e[1] = sup([0.0, -1.5]) + sup([2.0, -1.5]) + sup([0.0, 2.0, -1.5]) + sup([0.5, 2.0, -1.5]) + sup([0.0, 0.5, 2.0, -1.5])
    # w_2: t1 = 0.5 f (esatto); t2 = t1 - 0.5; t3 = t2 f; t4 = t3 f
    e[2] = sup([-0.5, 0.5]) + sup([0.0, -0.5, 0.5]) + sup([0.0, 0.0, -0.5, 0.5])
    return sum(e.values())


def e_terms(kernel, w1, se):
    """Termini per unità di X (max |x| dei tap): eta = sum |r^ - r| (prodotti separabili), wt = bound di sum |r^|."""
    eta = 2 * w1 * se + se * se + U * (w1 + se) ** 2
    wt = (w1 + se) ** 2 * (1 + U)
    return eta, wt


def e_bound(kernel, w1, se, mode, policy, q=None, J=1.0, tau=None):
    n = TAPS[kernel]
    eta, wt = e_terms(kernel, w1, se)
    eps_j = 0.0
    if mode == "flux":
        eps_j = gamma(2) * q / 2 + U
    if policy == "renorm_pos":
        rel = gamma(n + 6)
        val = J * (rel + gamma(n) * (1 + rel)) * (1 + U + eps_j) + J * (U + eps_j)
    elif policy == "renorm_signed":
        ds = eta + gamma(n) * wt
        dr = (eta + w1 * w1 * ds / tau) / tau + U * w1 * w1 / tau
        val = J * (dr + (U + eps_j) * wt / tau + gamma(n) * (wt / tau + dr) * (1 + U + eps_j))
    else:
        val = J * (eta + (U + eps_j) * wt + gamma(n) * wt * (1 + U + eps_j))
    return val * (1 + 2.0**-20)


# --------------------------------------------------------------------------- coverage

def n_req(L):
    wx = abs(L[0][0]) + abs(L[0][1])
    wy = abs(L[1][0]) + abs(L[1][1])
    return (math.floor(wx) + 3) * (math.floor(wy) + 3)


def cov_bound(L):
    hw = max(abs(L[0][0]) + abs(L[0][1]), abs(L[1][0]) + abs(L[1][1])) / 2
    c1 = math.hypot(L[0][0], L[1][0])
    c2 = math.hypot(L[0][1], L[1][1])
    P = 2 * (c1 + c2)
    D = c1 + c2
    rho = 2 * hw + 1
    ev = math.sqrt(2) * U * (4 * hw + 2)
    A = abs(L[0][0] * L[1][1] - L[0][1] * L[1][0])
    nc = n_req(L)
    delta = (1 + 2.0**-20) * (math.sqrt(2) * P * ev + nc * (4 * (gamma(5) * D + U * rho) * D + 2 * (gamma(2) + gamma(7)))
                              + gamma(nc) * A)
    if not delta < A / 2:
        sys.exit("c06_conti: il bound della coverage non è piccolo rispetto all'area")
    return 2 * delta / (A - delta) + U, nc


# --------------------------------------------------------------------------- flusso e brillanza

def flux_ratio(eps2d, w1, sigma, s):
    """Tolleranza del picco divisa per il valore del picco (gaussiana isotropa, J = s·R)."""
    ra = math.pi * sigma * math.sqrt(2)
    tot, prev = 0.0, 0.0
    for beta in BANDS:
        M = math.erf(ra * float(beta)) ** 2
        tot += eps2d[beta] * (M - prev)
        prev = M
    tot += (1 + w1 * w1) * (1 - prev)
    model = abs(1 - s * s) / (12 * sigma * sigma)
    return tot + model


ERF_X = Fraction(13, 2)  # estremo del dominio della conferma di erf con la serie di Taylor (C-06 §6.3)


def n_erf():
    """Termini minimi della serie di Taylor di erf a |x| = 6,5 con il primo termine omesso <= 2^-66 (2/sqrt(pi) in [1,12837; 1,12838])."""
    def term(n, c):
        return c * ERF_X ** (2 * n + 1) / (math.factorial(n) * (2 * n + 1))
    hi, lo = Fraction(112838, 100000), Fraction(112837, 100000)
    n = math.floor(ERF_X ** 2) + 1
    while term(n, hi) > Fraction(1, 2**66):
        n += 1
    if not term(n - 1, lo) > Fraction(1, 2**66) and n - 1 > ERF_X ** 2:
        sys.exit("c06_conti: N_erf non minimo")
    return n


def model():
    rows = lanczos_table()
    tb = table_bytes(rows)
    sha = hashlib.sha256(tb).hexdigest()
    eps = {}
    eps["nearest"] = {b: 2 * math.sin(math.pi * float(b) / 2) * (1 + 1e-12) + 1e-15 for b in BANDS}
    eps["bilinear"] = poly_eps(BILIN, BANDS)
    eps["bicubic"] = poly_eps(KEYS, BANDS)
    eps["lanczos3"], w1_tab = table_eps(rows, BANDS)
    w1 = {"nearest": 1.0, "bilinear": 1.0, "bicubic": poly_w1(KEYS), "lanczos3": w1_tab}
    se = {"nearest": 0.0, "bilinear": U, "bicubic": keys_weight_errors() * U, "lanczos3": 0.0}
    eps2d = {k: {b: 2 * eps[k][b] + eps[k][b] ** 2 for b in BANDS} for k in KERNELS}
    t_over, t_under = table_ringing(rows)
    k_over, k_under = keys_ringing_and_moments()
    ebound = {}
    for k in KERNELS:
        signed = k in ("bicubic", "lanczos3")
        ebound[k] = (e_bound(k, w1[k], se[k], "sb", "none"),
                     e_bound(k, w1[k], se[k], "flux", "none", q=Q_R, J=1.0),
                     e_bound(k, w1[k], se[k], "sb", "renorm_signed" if signed else "renorm_pos", tau=0.5))
    classes = {
        "C-ID": [[1.0, 0.0], [0.0, 1.0]],
        "C-ROT": [[0.8, -0.6], [0.6, 0.8]],
        "C-S54": [[1.25, 0.0], [0.0, 1.25]],
        "C-S34": [[0.75, 0.0], [0.0, 0.75]],
        "C-AFF": [[1.0, 0.25], [-0.125, 0.75]],
        "C-BIG": [[16.0, 0.0], [0.0, 16.0]],
        "C-SMALL": [[0.0625, 0.0], [0.0, 0.0625]],
    }
    cov = {c: cov_bound(L) for c, L in classes.items()}
    e_pos = gamma(3) * (2 * L_MAX * AXIS_MAX + T_MAX)
    e_g = U * (2 * L_MAX * AXIS_MAX + T_MAX + L_MAX + 1)
    ev_max = math.sqrt(2) * U * (4 * L_MAX + 2)
    eval_err = (1024 * (math.sqrt(5) + 2) + 6 + 2 * math.pi * 1.5 * 2) * U * w1["lanczos3"]
    flux = {}
    for k in KERNELS:
        for s in (0.5, 2.0):
            flux[(k, s)] = flux_ratio(eps2d[k], w1[k], SIGMA_FLUX, s)
    q = N_PH // 4
    mu1 = sum(Fraction(n, SCALE) * (k - Fraction(1, 4)) for n, k in zip(rows[q], range(-2, 4)))
    mu1s = f"{float(mu1):.4f}".replace(".", ",").replace("-", "−")
    return {"mu1": mu1s, "rows": rows, "bytes": tb, "sha": sha, "eps": eps, "eps2d": eps2d, "w1": w1, "se": se,
            "t_over": t_over, "t_under": t_under, "k_over": k_over, "k_under": k_under, "ebound": ebound,
            "cov": cov, "e_pos": e_pos, "e_g": e_g, "ev_max": ev_max, "eval_err": eval_err, "n_erf": n_erf(),
            "flux": flux}


# --------------------------------------------------------------------------- confronto col documento

def bstr(b):
    return f"{b.numerator}/{b.denominator}"


S22 = "### 2.2 Trasformazione e direzione"
S3 = "## 3. Ipotesi e limiti"
S62 = "### 6.2 Errore di arrotondamento (classe E)"
S63 = "### 6.3 Errore di discretizzazione (classe D)"
S72 = "### 7.2 Coverage (G5; L4)"
S82 = "### 8.2 Bicubica di Keys"
S83 = "### 8.3 Tabella di Lanczos-3"


def expected(m):
    """Mappa: chiave della riga (prima cella) -> (sezione, celle attese nell'ordine delle colonne)."""
    exp = {}
    for b in BANDS:
        exp[f"β = {bstr(b)}"] = (S63, [up3(m["eps"][k][b]) for k in KERNELS])
    exp["W1"] = (S62, [up3(m["w1"][k]) for k in KERNELS])
    exp["Σe/u"] = (S62, ["0", "1", up3(m["se"]["bicubic"] / U), "0"])
    for k in KERNELS:
        exp[f"E-{k}"] = (S62, [up3(v / U) for v in m["ebound"][k]])
    for c, (b, nc) in m["cov"].items():
        exp[c] = (S72, [str(nc), up3(b)])
    for k in KERNELS:
        exp[f"F-{k}"] = (S63, [up3(m["flux"][(k, 0.5)]), up3(m["flux"][(k, 2.0)])])
    exp["N_ph"] = (S83, [f"{N_PH}"])
    exp["L_max"] = (S22, [f"{L_MAX}"])
    exp["t_max"] = (S22, ["2^20 pixel"])
    exp["det_min"] = (S22, ["2^-8"])
    exp["q_R"] = (S22, [f"{Q_R}"])
    exp["δ_w"] = (S22, ["2^-20 pixel"])
    return exp


def section(text, title):
    """Testo dal titolo `title` al titolo successivo di livello pari o superiore; errore se manca o è doppio."""
    lines = text.splitlines()
    idx = [i for i, ln in enumerate(lines) if ln == title]
    if len(idx) != 1:
        sys.exit(f"c06_conti: sezione «{title}» presente {len(idx)} volte invece di 1")
    level = len(title) - len(title.lstrip("#"))
    end = len(lines)
    for j in range(idx[0] + 1, len(lines)):
        ln = lines[j]
        k = len(ln) - len(ln.lstrip("#"))
        if 0 < k <= level and ln[k:k + 1] == " ":
            end = j
            break
    return "\n".join(lines[idx[0] + 1:end])


def row_cells(text, key):
    found = []
    pre = f"| {key} | "
    for ln in text.splitlines():
        if ln.startswith(pre) and ln.endswith(" |"):
            found.append([c.strip() for c in ln[len(pre):-2].split(" | ")])
    return found


def underflow_errors():
    """Numeri del sottoflusso di §3: pesi della bicubica con fase minuscola, w_2 = fl(fl(fl(fl(0.5f) − 0.5)·f)·f)."""
    errs = []
    nmin = 2.0**-1022

    def w2(f):
        return ((0.5 * f - 0.5) * f) * f
    if not abs(w2(2.0**-510)) >= nmin:
        errs.append("w_2 a f = 2^-510 non è normale (§3)")
    if not 0 < abs(w2(2.0**-511)) < nmin:
        errs.append("w_2 a f = 2^-511 non è subnormale (§3)")
    if not abs(w2(2.0**-254) * w2(2.0**-254)) >= nmin:
        errs.append("w_2² a f = 2^-254 non è normale (§3)")
    if not 0 < abs(w2(2.0**-256) * w2(2.0**-256)) < nmin:
        errs.append("w_2² a f = 2^-256 non è subnormale (§3)")
    f = 1e-80
    v = w2(f)
    if not (abs(v) >= nmin and abs(v / -5e-161 - 1) < 1e-9):
        errs.append("w_2 a f = 10^-80 non vale circa −5·10^-161 e normale (§3)")
    r2 = v * v
    if not (0 < r2 < nmin and abs(r2 / 2.5e-321 - 1) < 1e-2):
        errs.append("r² a f = 10^-80 non vale circa 2,5·10^-321 e subnormale (§3)")
    return errs


def check_all(m):
    errors = []
    try:
        with open(os.path.join(ROOT, C06), encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"c06_conti: impossibile leggere {C06}: {exc}")
    for key, (sec, want) in expected(m).items():
        found = row_cells(section(text, sec), key)
        if len(found) != 1:
            errors.append(f"{C06}: riga «{key}» presente {len(found)} volte invece di 1 in «{sec}»")
            continue
        got = found[0][:len(want)]
        if got != want:
            errors.append(f"{C06}: riga «{key}»: {got} invece di {want}")
    k_under = str(m["k_under"]).replace("-", "−")
    needles = [
        (S83, f"SHA-256 della tabella: `{m['sha']}`"),
        (S83, f"{len(m['bytes'])} byte"),
        (S82, f"sovraelongazione massima `{m['k_over']}`"),
        (S82, f"sottoelongazione massima `{k_under}`"),
        (S83, f"sovraelongazione massima della tabella {up3(float(m['t_over']))}"),
        (S83, f"sottoelongazione massima della tabella −{up3(float(-m['t_under']))}"),
        (S22, f"e_pos ≤ {up3(m['e_pos'])} pixel"),
        (S22, f"e_g ≤ {up3(m['e_g'])} pixel"),
        (S3, f"riga `f = 1/4`, `{m['mu1']}`"),
        (S63, f"errore di valutazione ≤ {up3(m['eval_err'])} con il `W1` di Lanczos-3"),
        (S63, f"N_erf = {m['n_erf']} termini"),
    ]
    for sec, nd in needles:
        c = section(text, sec).count(nd)
        if c != 1:
            errors.append(f"{C06}: «{nd}» compare {c} volte invece di 1 in «{sec}»")
    for (k, s), r in m["flux"].items():
        if not abs(s * s - 1) * (1 - r) > 2 * r:
            errors.append(f"la scena di FLUX-01 e SB-01 non discrimina il fattore |det J| per {k}, s = {s}")
    if len(m["bytes"]) > T_TAB:
        errors.append("la tabella di Lanczos supera T_tab")
    mu_c, e_pos, e_g = DELTA_W / 2, m["e_pos"], m["e_g"]
    if not DELTA_W >= 2 * e_pos + mu_c + 4 * e_g + U * (L_MAX + 1):
        errors.append("δ_w non copre la condizione della finestra di §7.5")
    if not mu_c >= 2 * e_g + m["ev_max"]:
        errors.append("μ_c = δ_w/2 non copre 2·e_g + e_v (§7.2, passo 2)")
    if not 2 * mu_c + 4 * e_g + 2 * U * L_MAX + U < 1:
        errors.append("il margine delle celle non sta nella cella in più di n_req (§7.2)")
    if not 2 * e_pos + 2 * DELTA_W + 4 * e_g < 1:
        errors.append("il «+2» di h_w non copre i margini della finestra (§7.5)")
    if L_MAX * 2**16 > 2**20:
        errors.append("J_ab = ⌈|M_ab|·2^16⌉ supera 2^20 (§7.5)")
    for mv in (math.nextafter(float(L_MAX), 0.0), float(L_MAX), 0.8, 0.6, 1.0 / 3.0, 2.0**-30, math.pi):
        if abs(mv) > L_MAX:
            continue
        pr = mv * 2.0**16
        ex = Fraction(mv) * 2**16
        if Fraction(pr) != ex:
            errors.append(f"il prodotto |M_ab|·2^16 non è esatto per M_ab = {mv!r} (§7.5)")
        if math.ceil(ex) > 2**20:
            errors.append(f"J_ab = ⌈|M_ab|·2^16⌉ supera 2^20 per M_ab = {mv!r} (§7.5)")
    if not m["eval_err"] < MARGIN / 10:
        errors.append("l'errore di valutazione in binary64 non sta sotto un decimo del margine (§6.3)")
    errors.extend(underflow_errors())
    getcontext().prec = 70
    c2pi = 2 / dec_pi().sqrt()
    if not (Decimal(112837) / 100000 <= c2pi <= Decimal(112838) / 100000):
        errors.append("2/√π fuori dall'intervallo usato per contare i termini di erf (§6.3)")
    if not Fraction(1, 10**24) < Fraction(1, 2**70):
        errors.append("l'ampiezza relativa 10^-24 di 2/√π non sta sotto 2^-70 (§6.3)")
    if not Fraction(1, 2**66) + Fraction(1, 2**70) < Fraction(1, 2**65):
        errors.append("resto di erf più errore di 2/√π non sta sotto mezzo ulp di long double (§6.3)")
    if not math.exp(-float(ERF_X) ** 2) / (float(ERF_X) * math.sqrt(math.pi)) < 2.0**-64:
        errors.append("erfc(6,5) non sta sotto 2^-64 (§6.3)")
    peak = 1 / (2 * math.pi * SIGMA_FLUX ** 2)
    tol_min = min(m["flux"].items(), key=lambda kv: kv[1])
    if tol_min[0] != ("bicubic", 0.5) or not 8 * 2.0**-40 * 1e5 <= tol_min[1] * peak:
        errors.append("la precisione di erf richiesta non sta cinque ordini sotto la tolleranza di picco della bicubica, s = 1/2 (§6.3)")
    if n_req([[1.0, 0.0], [0.0, 1.0]]) != 16:
        errors.append("n_req dell'identità diverso da 16 (ADR-06, caso base n_f = 16)")
    return errors


def report(m):
    yield f"tabella di Lanczos-3: {N_PH} righe, {len(m['bytes'])} byte, SHA-256 {m['sha']}"
    yield "eps_K(beta) per asse: " + "; ".join(
        f"{bstr(b)}: " + ", ".join(up3(m['eps'][k][b]) for k in KERNELS) for b in BANDS)
    yield "W1: " + ", ".join(f"{k} {up3(m['w1'][k])}" for k in KERNELS)
    yield f"Keys: sovraelongazione {m['k_over']}, sottoelongazione {m['k_under']}; tabella: {float(m['t_over']):.6g}, {float(m['t_under']):.6g}"
    yield "E/u (sb, flux q=1024, renorm): " + "; ".join(
        f"{k}: " + ", ".join(up3(v / U) for v in m['ebound'][k]) for k in KERNELS)
    yield "coverage: " + "; ".join(f"{c}: n_c {nc}, {up3(b)}" for c, (b, nc) in m["cov"].items())
    yield f"e_pos {up3(m['e_pos'])}, e_g {up3(m['e_g'])}, errore di valutazione {up3(m['eval_err'])}, N_erf {m['n_erf']}"
    yield "flux r: " + "; ".join(f"{k} {s}: {up3(r)}" for (k, s), r in m["flux"].items())


def main(argv):
    if "--write-table" in argv:
        i = argv.index("--write-table")
        if i + 1 >= len(argv):
            sys.exit("c06_conti: --write-table richiede un percorso")
        rows = lanczos_table()
        try:
            with open(argv[i + 1], "wb") as f:
                f.write(table_bytes(rows))
        except OSError as exc:
            sys.exit(f"c06_conti: scrittura della tabella fallita: {exc}")
        return
    m = model()
    for line in report(m):
        print(line)
    if "--print" in argv:
        return
    errors = check_all(m)
    if errors:
        sys.exit("c06_conti:\n" + "\n".join(errors))
    print("c06_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"c06_conti: errore inatteso: {type(e).__name__}: {e}")
