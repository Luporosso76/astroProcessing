"""Conti e controlli del protocollo preregistrato di M3.f (docs/evidence/M3f-protocollo.md).

Uso: python3 -S tools/check_m3f_protocol.py            ricalcola ogni numero e lo controlla nella sua cella del protocollo
     python3 -S tools/check_m3f_protocol.py --print    stampa i valori calcolati senza leggere i documenti

Aritmetica: soglie di conteggio, code binomiali a parametro razionale e potenze binomiali in razionali esatti
(fractions); grandezze con exp, log e quantili (code della F e della chi quadro non centrali, limiti di
Clopper-Pearson, quantili) in decimale a PREC cifre, dove ogni operazione è arrotondata correttamente: con al più
10^7 operazioni per grandezza l'errore relativo è sotto 10^-70, e ogni confronto con una soglia esige uno scarto
maggiore di GUARD, altrimenti il controllo fallisce come «non decidibile». Nessun numero dipende da una misura.
Uscita 0 se ogni valore coincide con la cella del protocollo, i seed sono distinti e assenti dagli altri documenti,
e il record docs/evidence/M3f-F1.md riporta lo SHA-256 del protocollo; altrimenti sys.exit con la diagnosi.
"""

import sys

sys.dont_write_bytecode = True

import decimal  # noqa: E402
import hashlib  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402

PREC = 80
GUARD_EXP = -50
GUARD = decimal.Decimal(10) ** GUARD_EXP
CTX = decimal.Context(prec=PREC, rounding=decimal.ROUND_HALF_EVEN, Emin=-999999, Emax=999999)
decimal.setcontext(CTX)  # anche gli operatori aritmetici sui Decimal usano questa precisione
D = CTX.create_decimal

PROTOCOL = "docs/evidence/M3f-protocollo.md"
RECORD = "docs/evidence/M3f-F1.md"

# Bilancio (C-05 §9.3; DI-M3 punti 75, 88).
ALPHA = Fr(1, 1000)
M_FAM = 6
LEVEL = ALPHA / M_FAM                 # alpha/m
LEVEL_HALF = ALPHA / (2 * M_FAM)      # alpha/(2m)
ETA = ALPHA / (2 * M_FAM)
VERSIONS = 2
ETA_V = ETA / VERSIONS
P_FIELDS = 10
LEVEL_FIELD = ETA_V / P_FIELDS        # livello di ogni limite di U_3
R_DEV = 6600
B_MAX = Fr(3, 1000)
BETA = Fr(1, 1000)

# Ricetta di riferimento R-REF (C-05 §9.2) e parametri dei campi fissati qui.
SCALE_MIN, SCALE_MAX, ANISO_MAX = Fr(9, 10), Fr(11, 10), Fr(1, 100)     # R-REF
SCALE_FIX = (Fr(95, 100), Fr(105, 100))
ANISO_FIX = (Fr(1, 200), Fr(1, 150))
T_MAX = 64
SIGMA_FIX = (Fr(1, 20), Fr(1, 4))
AXIS_RATIO = 2
SXY_MIN_EXP = -20                     # |Sigma_xy| >= 2^-20 px^2
SREF_EXP = -100                       # Sigma_ref = 2^-100 I px^2 nel riferimento esatto
B_L = 8                               # tetto di ||L||_F per l'identità in f64 di Sigma_eff
WIDTH = 1024
N_LIST = 40
T_CONS = Fr(11, 2)
S2_MAX = 4
SQRT_S2_T = 11                        # sqrt(s2_max) * t
ALPHA_AD = Fr(1, 1000)
ALPHA_SEL = Fr(1, 100)
ALPHA_SEL_MOD = Fr(1, 10)             # campo C9 (variazione dichiarata)
K_STARS = 30
N_TRUE = 24                           # corrispondenze vere fra le K selezionate di ogni campo S
N_WRONG = K_STARS * K_STARS - N_TRUE  # accoppiamenti errati nella somma di E2
RHO = Fr(3, 4)
F_S = Fr(1, 2)
K_A = -((-RHO * K_STARS).numerator // (RHO * K_STARS).denominator)   # ceil(rho * min(K_a, K_b))
S_A = int(F_S / 2 * K_A)                                             # floor(f_s/2 * k_A)
D_SEP = 40                            # separazione minima degli accoppiamenti errati (Mahalanobis, metrica nominale)
LAMBDA_G = 4                          # tetto di lambda_max(G) nella metrica nominale
MU_D = Fr(11, 2)                      # tetto dello scarto sistematico per stella nel campo distorto (C10)
PI_U = Fr(1, 10**6)                   # tetto di pi_u per campo, metà per ciascun modello più piccolo
PI_S = Fr(1, 10**6)
PI0 = Fr(1, 20)
GAMMA_REC = Fr(2, 3)                  # alternativa di REC-01: C pubblicata ridotta di questo fattore
BETA_D = Fr(1, 10)
PI_A_HYP = 2 * (Fr(1, 10**6) + Fr(1, 10**4) / Fr(1, 2) + Fr(1, 1000))   # 2(beta_R + eps_t/delta + eps_h)
U_A_MAX = Fr(3, 1000)
P_AMB = 4
LEVEL_AMB = ETA_V / (2 * P_AMB)       # metà di eta_v ai limiti di U_A
EPS_T = Fr(1, 10**4)
EPS_H = Fr(1, 1000)
R_EPSH = 20000
L_EPSH = 4
LEVEL_EPSH = ETA_V / (2 * L_EPSH)     # l'altra metà ai limiti di eps_h
PI_F = Fr(1, 1000)
M_P = Fr(1, 4)
GAMMA_P = 1 / (1 + 2 * M_P) ** 2      # alternativa dei test P: il prodotto pubblica GAMMA_P * C
LEVEL_P = ALPHA                       # m' = 1 per ciascun test P
Q_P = Fr(1, 20)                       # F^-1(0,95) dei test P (C-05 §9.3)
R_DISC = 413                          # raggio del disco delle posizioni del riferimento (px)
TRIES_MAX = 10000                     # tentativi massimi per design
T_DEV_HOURS = 100                     # tetto della stima delle ore di CPU dello sviluppo di una versione
T_GATE_HOURS = 24                     # tetto della stima delle ore di CPU del run del gate
MT_DEFAULT_SEED = 5489                # seme del costruttore di default di std::mt19937_64 ([rand.predef])
MT_INDEX = 10000

N_REC = 1000
N_MOD = 700                           # per ciascuno dei due conteggi di MOD-01
N_AMB = 1500
N_FALSE = 8000
N_TRI = 6000
N_RECP = 650
N_IMG = 900
N_INL = 200

# Tabella dei campi (§4.1): campo -> celle dalla seconda colonna in poi.
_C_TESTS = "REC-01 (S, P), TRI-02, INL-01"
_A_TESTS = "AMB-01 (S), TRI-02, `ε_h`"
FIELDS = {
    "C1": ("D1", "1", "`[translation]`", "traslazione", "`direct`", "uniforme", _C_TESTS),
    "C2": ("D1", "`s2_max`", "`[translation]`", "traslazione", "`direct`", "uniforme", _C_TESTS),
    "C3": ("D2", "1", "`[translation, similarity]`", "similitudine", "`mirrored`", "uniforme", _C_TESTS),
    "C4": ("D2", "`s2_max`", "`[translation, similarity]`", "similitudine", "`mirrored`", "uniforme", _C_TESTS),
    "C5": ("D3", "1", "completa", "affine", "`direct`", "raggruppata", _C_TESTS),
    "C6": ("D3", "`s2_max`", "completa", "affine", "`direct`", "raggruppata", _C_TESTS),
    "C7": ("D4", "1", "completa", "affine", "`mirrored`", "affollata", _C_TESTS),
    "C8": ("D4", "`s2_max`", "completa", "affine", "`mirrored`", "affollata", _C_TESTS),
    "C9": ("D5", "`s2_max`", "completa", "similitudine", "`direct`", "uniforme", "MOD-01 (realizzazioni corrette)"),
    "C10": ("D6", "1", "completa", "affine con distorsione radiale", "`direct`", "due anelli",
            "MOD-01 (realizzazioni distorte)"),
    "A1": ("Q1", "1", "completa", "due ipotesi vere", "`direct`", "quasi simmetrica centrale", _A_TESTS),
    "A2": ("Q1", "`s2_max`", "completa", "due ipotesi vere", "`direct`", "quasi simmetrica centrale", _A_TESTS),
    "A3": ("Q2", "1", "completa", "due ipotesi vere", "`direct`", "quasi reticolo", _A_TESTS),
    "A4": ("Q2", "`s2_max`", "completa", "due ipotesi vere", "`direct`", "quasi reticolo", _A_TESTS),
}

# Tabella N: prove -> (campi, numero, campo o variante della prova k).
_MOD8 = "`C_{(k mod 8) + 1}`"
ASSIGN = {
    "REC-01": ("C1-C8", N_REC, _MOD8),
    "REC-01 (P)": ("C1-C8", N_RECP, _MOD8),
    "MOD-01 (C9)": ("C9", N_MOD, "C9"),
    "MOD-01 (C10)": ("C10", N_MOD, "C10"),
    "AMB-01 (S)": ("A1-A4", N_AMB, "`A_{(k mod 4) + 1}`"),
    "FALSE-01": ("non correlati", N_FALSE, "`κ²` = 1 per `k` pari, `κ² = s2_max` per `k` dispari"),
    "TRI-02": ("C1-C8, A1-A4", N_TRI, "campo di indice `k mod 12` nell'ordine C1…C8, A1…A4; nei campi A ipotesi H1 "
               "per `⌊k/12⌋` pari e H2 per `⌊k/12⌋` dispari"),
    "IMG-01": ("immagini di F2b", N_IMG, "dalle immagini di F2b"),
    "INL-01": ("C1-C8", N_INL, f"{_MOD8}, realizzazioni accettate"),
    "`ε_h`": ("A1-A4", (R_EPSH, " per campo"), "ipotesi H1 per `k` pari e H2 per `k` dispari"),
}

SEED_DIRS = ("docs", "tests", "tools", "plans", "src")
SEED_EXT = (".md", ".py", ".hpp", ".cpp", ".h", ".tsv", ".sh", ".txt")
PROSE_DOC = PROTOCOL

# Identificatori con cifre che non sono numeri del protocollo (sezioni, ID, nomi di flussi e di file).
IDENT = (
    r"`[^`\n]*\.(?:md|py|tsv)`",
    r"\[rand\.[a-z.]+\]",
    r"§[a-z]?\.?[0-9]+(?:\.[0-9]+)*",
    r"\bT-M3-ADR09-01\b",
    r"\bT-M3F-[A-Z]+-[0-9]{2}\b",
    r"\b[A-Z][A-Z]+(?:-[A-Z]+)*-[0-9]{2}(?:-(?:P-)?(?:gate|tempo|B))?\b",
    r"\bC-[0-9]{2}\b",
    r"\bDI-M3\b",
    r"\bM3(?:\.[a-z])?(?![\w])",
    r"\b[A-Z][0-9]+[a-z]?(?![0-9])",
    r"\bmt19937_64\b",
    r"\bSHA-256\b",
    r"\bSplitMix64\b",
    r"\bf64\b",
    r"\b2026111170xx\b",
    r"\bpunt[oi] [0-9]+(?: \(?[a-h](?:…[a-h])?\)?)?(?:, [0-9]+(?: \([a-h]\))?)*",
    r"\b109 [a-h]\b",
    r"\bU_3\b",
    r"\bs2_max\b",
    r"\bfas[ei] [12]\b",
    r"(?m)^[12]\. ",
    r"w\u2081\u2080\u2080\u2080\u2080",
    r"(?<![0-9\u2070-\u2079\u2080-\u2089])[\u00b2]|\u207b\u00b9",
    r"[\u03ba\u03c3\u03c0dvuw]\u2080|[\u03ba\u03c3\u03c0dvuw][\u2081\u2082]|\u2016\u2082",
)

SEEDS = {
    "D1": 202611117001, "D2": 202611117002, "D3": 202611117003, "D4": 202611117004,
    "D5": 202611117005, "D6": 202611117006, "Q1": 202611117007, "Q2": 202611117008,
}
for _i in range(10):
    SEEDS[f"C{_i + 1}-sviluppo"] = 202611117011 + _i
    SEEDS[f"C{_i + 1}-gate"] = 202611117021 + _i
    SEEDS[f"C{_i + 1}-tempo"] = 202611117031 + _i
for _i in range(4):
    SEEDS[f"A{_i + 1}-sviluppo"] = 202611117041 + _i
    SEEDS[f"A{_i + 1}-gate"] = 202611117045 + _i
    SEEDS[f"A{_i + 1}-tempo"] = 202611117049 + _i
    SEEDS[f"A{_i + 1}-eps_h"] = 202611117053 + _i
SEEDS.update({
    "TRI-02-gate": 202611117057, "FALSE-01-gate": 202611117058, "FALSE-01-tempo": 202611117059,
    "INL-01": 202611117060, "REC-01-P-gate": 202611117061, "REC-01-P-tempo": 202611117062,
    "IMG-01-gate": 202611117063, "syn_warp-test": 202611117064, "TRI-01": 202611117065,
    "CYC-01": 202611117066, "FIT-01": 202611117067, "SEL-01": 202611117068, "AMB-01-B": 202611117069,
    "DET-01": 202611117070, "FBK-01": 202611117071, "TRI-02-tempo": 202611117072,
})


def fail(msg):
    sys.exit("check_m3f_protocol: CONTROLLO FALLITO: " + msg)


def mt19937_64(seed, count):
    """count-esimo valore di std::mt19937_64 col seme dato (algoritmo e inizializzazione di [rand.eng.mers])."""
    n, m, mask = 312, 156, (1 << 64) - 1
    lower = (1 << 31) - 1
    upper = mask ^ lower
    mt = [seed & mask]
    for i in range(1, n):
        mt.append((6364136223846793005 * (mt[-1] ^ (mt[-1] >> 62)) + i) & mask)
    idx = n
    y = None
    for _ in range(count):
        if idx >= n:
            for i in range(n):
                x = (mt[i] & upper) | (mt[(i + 1) % n] & lower)
                xa = x >> 1
                if x & 1:
                    xa ^= 0xB5026F5AA96619E9
                mt[i] = mt[(i + m) % n] ^ xa
            idx = 0
        y = mt[idx]
        idx += 1
        y ^= (y >> 29) & 0x5555555555555555
        y ^= (y << 17) & 0x71D67FFFEDA60000
        y ^= (y << 37) & 0xFFF7EEE000000000
        y ^= y >> 43
        y &= mask
    return y


# ---------------------------------------------------------------- razionali esatti: code binomiali


def lower_cdf(n, p, x):
    """P(Bin(n, p) <= x) in razionali (p razionale)."""
    if x < 0:
        return Fr(0)
    q = 1 - p
    t = q**n
    s = t
    for k in range(1, min(x, n) + 1):
        t = t * Fr(n - k + 1, k) * p / q
        s += t
    return s


def crit_upper(n, p, level):
    """Il più piccolo c con P(Bin(n, p) >= c) <= level, e la coda P(Bin >= c)."""
    q = 1 - p
    t = q**n
    cdf = Fr(0)
    k = 0
    while k <= n:
        cdf += t
        if 1 - cdf <= level:
            return k + 1, 1 - cdf
        t = t * Fr(n - k, k + 1) * p / q
        k += 1
    fail("crit_upper senza soglia")


def crit_lower(n, p, level):
    """Il più grande s con P(Bin(n, p) <= s) <= level (-1 se nessuno)."""
    q = 1 - p
    s = -1
    acc = Fr(0)
    t = q**n
    for k in range(n + 1):
        acc += t
        if acc > level:
            return s
        s = k
        t = t * Fr(n - k, k + 1) * p / q
    return s


# ---------------------------------------------------------------- decimale ad alta precisione


def dexp(x):
    return CTX.exp(D(x))


def dfr(fr):
    return CTX.divide(D(fr.numerator), D(fr.denominator))


def decide(value, threshold, name):
    """value <= threshold con scarto oltre GUARD; altrimenti non decidibile."""
    gap = D(threshold) - D(value)
    if abs(gap) <= GUARD:
        fail(f"{name}: confronto non decidibile (scarto {gap})")
    return gap > 0


def binom_cdf_dec(n, p, x):
    p = D(p)
    q = 1 - p
    t = CTX.power(q, n)
    s = t
    for k in range(1, x + 1):
        t = t * (n - k + 1) / k * p / q
        s += t
    return s


def cp_upper(n, x, level):
    """Limite superiore di Clopper-Pearson di livello 1 - level con x eventi su n prove (bisezione decimale)."""
    lo, hi = D(0), D(1)
    lev = dfr(level)
    for _ in range(260):
        mid = (lo + hi) / 2
        if binom_cdf_dec(n, mid, x) <= lev:
            hi = mid
        else:
            lo = mid
    return hi


def ftail(d1, d2, f):
    """P(F(d1, d2) > f), d1 e d2 pari: somma binomiale chiusa (C-05 §6.5)."""
    a, b = d1 // 2, d2 // 2
    f = D(f)
    x = d1 * f / (d2 + d1 * f)
    n = a + b - 1
    return sum((math.comb(n, j) * CTX.power(x, j) * CTX.power(1 - x, n - j) for j in range(a)), D(0))


def fquant(d1, d2, tail):
    lo, hi = D(0), D(10000)
    tail = dfr(tail)
    for _ in range(300):
        mid = (lo + hi) / 2
        if ftail(d1, d2, mid) > tail:
            lo = mid
        else:
            hi = mid
    return hi


def poisson_weights(mu, eps=D(10) ** -70):
    """Pesi di Poisson(mu) fino a massa residua < eps (somma dei pesi tenuti restituita a parte)."""
    mu = D(mu)
    w = dexp(-mu)
    out = [w]
    tot = w
    j = 0
    while 1 - tot > eps or j < mu:
        j += 1
        w = w * mu / j
        out.append(w)
        tot += w
        if j > 100000:
            fail("poisson_weights: troppi termini")
    return out, 1 - tot


def ncf_cdf(d1, d2, lam, f):
    """Maggiorante di P(F'(d1, d2, lam) <= f): misura di Poisson dei beta incompleti più la massa troncata."""
    a, b = d1 // 2, d2 // 2
    f = D(f)
    x = d1 * f / (d2 + d1 * f)
    weights, rest = poisson_weights(D(lam) / 2)
    s = D(0)
    for j, w in enumerate(weights):
        aa = a + j
        n = aa + b - 1
        inc = sum((math.comb(n, k) * CTX.power(x, k) * CTX.power(1 - x, n - k) for k in range(aa, n + 1)), D(0))
        s += w * inc
    return s + rest


def chi2_tail(nu, xv):
    """P(chi2_nu > x), nu pari."""
    h = D(xv) / 2
    t = dexp(-h)
    s = t
    for k in range(1, nu // 2):
        t = t * h / k
        s += t
    return s


def chi2_quant(nu, tail):
    lo, hi = D(0), D(10000)
    tail = dfr(tail)
    for _ in range(300):
        mid = (lo + hi) / 2
        if chi2_tail(nu, mid) > tail:
            lo = mid
        else:
            hi = mid
    return hi


def ncchi2_cdf(nu, lam, xv):
    """Maggiorante di P(chi'2(nu, lam) <= x), nu pari."""
    weights, rest = poisson_weights(D(lam) / 2)
    h = D(xv) / 2
    # cum[m] = P(Poisson(h) <= m - 1) = P(chi2_{2m} > x)
    pw = dexp(-h)
    cum = [D(0)]
    acc = D(0)
    k = 0
    need = nu // 2 + len(weights) + 1
    while len(cum) <= need:
        acc += pw
        cum.append(acc)
        k += 1
        pw = pw * h / k
    s = D(0)
    for j, w in enumerate(weights):
        m = nu // 2 + j
        s += w * (1 - cum[m])
    return s + rest


# ---------------------------------------------------------------- formati dei testi


SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, digits=3, up=False):
    """Notazione dei testi: 5,78·10⁻⁵. up=True arrotonda la mantissa per eccesso (limiti superiori)."""
    x = dfr(x) if isinstance(x, Fr) else D(x)
    if x == 0:
        return "0"
    exp = x.adjusted()
    mant = CTX.divide(x, D(10) ** exp)
    q = D(10) ** -(digits - 1)
    mant = mant.quantize(q, rounding=decimal.ROUND_CEILING if up else decimal.ROUND_HALF_EVEN)
    if mant >= 10:
        mant = (mant / 10).quantize(q, rounding=decimal.ROUND_CEILING)
        exp += 1
    return f"{mant:.{digits - 1}f}".replace(".", ",") + "·10" + str(exp).translate(SUP)


def frac(x):
    return f"{x.numerator}/{x.denominator}"


def grp(v):
    return f"{v:,}".replace(",", " ") if v >= 10000 else str(v)


def dec(x, digits):
    return f"{D(x).quantize(D(10) ** -digits, rounding=decimal.ROUND_HALF_EVEN):.{digits}f}".replace(".", ",")


# ---------------------------------------------------------------- conti


def x_max(n, level, budget):
    """Massimo numero di eventi con limite di Clopper-Pearson <= budget, e i limiti per x = 0..x_max+1."""
    lims = []
    x = 0
    while True:
        u = cp_upper(n, x, level)
        lims.append(u)
        if not decide(u, dfr(budget), f"CP n={n} x={x}"):
            return x - 1, lims
        x += 1


def lam_min(d1, nu, alpha_sel, target, step):
    """Il più piccolo multiplo di step con maggiorante di P(F' <= f_crit) <= target; ritorna anche i due valori."""
    f = fquant(d1, nu, alpha_sel)
    lam = step
    prev = None
    while True:
        v = ncf_cdf(d1, nu, lam, f)
        if decide(v, dfr(target), f"lambda_u d1={d1} nu={nu} lam={lam}"):
            return lam, v, prev, f
        prev = v
        lam += step


def compute():
    v = {}
    t2 = T_CONS * T_CONS
    v["E1"] = N_TRUE * dexp(-dfr(t2) / 2)
    v["E2_1"] = N_WRONG * dexp(-D((D_SEP - SQRT_S2_T) ** 2) / (2 * 1 * LAMBDA_G))
    v["E2_4"] = N_WRONG * dexp(-D((D_SEP - SQRT_S2_T) ** 2) / (2 * S2_MAX * LAMBDA_G))
    v["E1_D"] = N_TRUE * dexp(-dfr((SQRT_S2_T - MU_D) ** 2) / 2)
    v["b_an"] = max(v["E1"] + v["E2_4"], v["E1_D"] + v["E2_1"])
    v["u3_budget"] = dfr(B_MAX) - v["b_an"]
    v["u3_xmax"], v["u3_lims"] = x_max(R_DEV, LEVEL_FIELD, B_MAX - Fr(v["b_an"]).limit_denominator(10**30) - Fr(1, 10**30))
    v["ua_xmax"], v["ua_lims"] = x_max(R_DEV, LEVEL_AMB, U_A_MAX)
    v["eh_xmax"], v["eh_lims"] = x_max(R_EPSH, LEVEL_EPSH, EPS_H)
    # REC-01
    pi_r = PI0 + PI_U + ALPHA_AD + PI_S + B_MAX
    v["pi_R"] = pi_r
    v["c_R"], v["tail_R"] = crit_upper(N_REC, pi_r, LEVEL_HALF)
    pis = {}
    for p in (2, 4, 6):
        nu = 2 * N_TRUE - p
        q = fquant(p, nu, PI0)
        pis[p] = (nu, q, ftail(p, nu, dfr(GAMMA_REC) * q))
    v["rec_alt"] = pis
    pi1 = min(x[2] for x in pis.values())
    pi1_lo = Fr(int(pi1 * 10**4), 10**4)
    v["pi1_R"] = pi1_lo
    v["miss_R"] = lower_cdf(N_REC, pi1_lo, v["c_R"] - 1)
    # pi_u: noncentralità minime (target metà di PI_U per ciascun modello più piccolo)
    lam = {}
    for key, (d1, nu, a_sel) in {"aff-sim": (2, 42, ALPHA_SEL), "aff-tra": (4, 42, ALPHA_SEL),
                                 "sim-tra": (2, 44, ALPHA_SEL), "sim-tra-C9": (2, 44, ALPHA_SEL_MOD)}.items():
        lam[key] = lam_min(d1, nu, a_sel, PI_U / 2, 2)
    v["lam_u"] = lam
    # pi_s: y minimo per chi2_2 e chi2_4
    ys = {}
    for dof in (2, 4):
        y = 1
        while True:
            h = D(y) / 2
            tail = dexp(-h) * (1 if dof == 2 else 1 + h)
            if decide(tail, dfr(PI_S), f"pi_s dof={dof} y={y}"):
                break
            y += 1
        ys[dof] = (y, tail)
    v["y_s"] = ys
    # distorsione (C10, kappa^2 = 1)
    nu_c = 2 * N_TRUE - 6
    q_ad = chi2_quant(nu_c, ALPHA_AD)
    v["q_ad"] = q_ad
    lam_d = 250
    prev = None
    while True:
        b = ncchi2_cdf(nu_c, lam_d, S2_MAX * q_ad)
        if decide(b, dfr(BETA_D), f"beta_D lam={lam_d}"):
            break
        prev = b
        lam_d += 1
    v["lam_D"], v["beta_D_val"], v["beta_D_prev"] = lam_d, b, prev
    v["mu_rms"] = CTX.sqrt(D(lam_d) / N_TRUE)
    # MOD-01, due conteggi a alpha/(4m)
    lev_mod = ALPHA / (4 * M_FAM)
    pi9 = ALPHA_SEL_MOD + PI_U + ALPHA_AD + PI_S + B_MAX
    pi10 = BETA_D + B_MAX
    v["pi_9"], v["pi_10"] = pi9, pi10
    v["c_9"], v["tail_9"] = crit_upper(N_MOD, pi9, lev_mod)
    v["c_10"], v["tail_10"] = crit_upper(N_MOD, pi10, lev_mod)
    v["miss_9"] = lower_cdf(N_MOD, 2 * ALPHA_SEL_MOD, v["c_9"] - 1)
    v["miss_10"] = lower_cdf(N_MOD, 2 * BETA_D, v["c_10"] - 1)
    # AMB-01 (S)
    pi_a = PI_A_HYP + U_A_MAX
    v["pi_A"] = pi_a
    v["c_A"], v["tail_A"] = crit_upper(N_AMB, pi_a, LEVEL_HALF)
    v["miss_A"] = lower_cdf(N_AMB, 5 * pi_a, v["c_A"] - 1)
    # FALSE-01
    v["c_F"], v["tail_F"] = crit_upper(N_FALSE, PI_F, LEVEL)
    v["miss_F"] = lower_cdf(N_FALSE, 5 * PI_F, v["c_F"] - 1)
    # TRI-02
    v["c_Ta"], v["tail_Ta"] = crit_upper(N_TRI, EPS_T, LEVEL)
    v["miss_Ta"] = lower_cdf(N_TRI, 30 * EPS_T, v["c_Ta"] - 1)
    v["c_Tb"], v["tail_Tb"] = crit_upper(N_TRI, EPS_H, LEVEL)
    v["miss_Tb"] = lower_cdf(N_TRI, 6 * EPS_H, v["c_Tb"] - 1)
    # test P: REC-01 variante a due liste (campi C1..C8) e IMG-01
    r = (1 + M_P) ** 2
    gp = GAMMA_P
    rp = {}
    for p in (2, 4, 6):
        nu = 2 * N_TRUE - p
        q = fquant(p, nu, Q_P)
        rp[p] = (nu, 1 - ftail(p, nu, dfr(r) * q), 1 - ftail(p, nu, dfr(r * gp) * q))
    v["recp"] = rp
    v["s_P"] = crit_lower(N_RECP, 1 - Q_P, LEVEL_P)
    palt = max(x[2] for x in rp.values())
    palt_hi = Fr(int(palt * 10**4) + 1, 10**4)
    v["palt_P"] = palt_hi
    v["miss_P"] = 1 - lower_cdf(N_RECP, palt_hi, v["s_P"])
    worst, arg = D(0), None
    for p in (2, 4, 6):
        for nu in range(2 * 8 - p, 2 * K_STARS - p + 1, 2):
            q = fquant(p, nu, Q_P)
            pa = 1 - ftail(p, nu, dfr(r * gp) * q)
            if pa > worst:
                worst, arg = pa, (p, nu)
    v["img_worst"] = (worst, arg)
    pimg_hi = Fr(int(worst * 10**4) + 1, 10**4)
    v["palt_I"] = pimg_hi
    v["s_I"] = crit_lower(N_IMG, 1 - Q_P, LEVEL_P)
    v["miss_I"] = 1 - lower_cdf(N_IMG, pimg_hi, v["s_I"])
    # Valore prescritto di std::mt19937_64 e raggio del disco delle posizioni del riferimento (V10 per costruzione).
    v["mt"] = mt19937_64(MT_DEFAULT_SEED, MT_INDEX)
    v["r_disc_max"] = disc_radius_max()
    return v


def disc_slack(r):
    """(W - 1)/2 - D sigma_max - (sigma_1 max * r + delta_max): >= 0 se ogni immagine del disco di raggio r cade nel frame
    col margine di V10, per ogni trasformazione degli intervalli della tabella FIX."""
    sigma1_max = SCALE_FIX[1] * (1 + ANISO_FIX[1])
    return Fr(WIDTH - 1, 2) - D_SEP * SIGMA_FIX[1] - (sigma1_max * r + T_MAX)


def disc_radius_max():
    r = 0
    while disc_slack(r + 1) >= 0:
        r += 1
    return r


def self_checks(v):
    errors = []
    if v["u3_xmax"] < 0 or v["ua_xmax"] < 0 or v["eh_xmax"] < 0:
        errors.append("un bilancio non ammette nemmeno zero eventi")
    for name in ("miss_R", "miss_9", "miss_10", "miss_A", "miss_F", "miss_Ta", "miss_Tb", "miss_P", "miss_I"):
        if v[name] > BETA:
            errors.append(f"{name} = {float(v[name])} oltre beta")
    for name, c, tail, n, p, lev in (("REC", v["c_R"], v["tail_R"], N_REC, v["pi_R"], LEVEL_HALF),
                                     ("AMB", v["c_A"], v["tail_A"], N_AMB, v["pi_A"], LEVEL_HALF)):
        if tail > lev or 1 - lower_cdf(n, p, c - 2) <= lev:
            errors.append(f"{name}: soglia non minima o coda oltre il livello")
    if v["lam_D"] > N_TRUE * MU_D * MU_D:
        errors.append("lambda_D incompatibile col tetto dello scarto per stella")
    if not 0 < B_MAX - Fr(v["b_an"]).limit_denominator(10**30) < B_MAX:
        errors.append("termini analitici fuori bilancio")
    if PI_A_HYP != Fr(2402, 10**6):
        errors.append("2(beta_R + eps_t/delta + eps_h) diverso da C-05")
    if LEVEL_FIELD != Fr(1, 240000):
        errors.append("livello per campo diverso da eta/(2P) di DI-M3 punto 88")
    if SQRT_S2_T * SQRT_S2_T != S2_MAX * T_CONS * T_CONS:
        errors.append("sqrt(s2_max) t diverso da R-REF")
    if not (SCALE_MIN < SCALE_FIX[0] < 1 < SCALE_FIX[1] < SCALE_MAX):
        errors.append("intervallo di scala dei campi non strettamente interno a R-REF")
    if not (0 < ANISO_FIX[0] < ANISO_FIX[1] < ANISO_MAX):
        errors.append("anisotropia dei campi non strettamente interna a (0, anisotropy_max)")
    # Identità in f64: 2^SREF * B_L^2 sotto mezzo ulp della più piccola voce di Sigma_frame (diagonale >= sigma_min^2).
    s2min = SIGMA_FIX[0] ** 2
    e = 0
    while Fr(2) ** (e + 1) <= s2min:
        e += 1
    while Fr(2) ** e > s2min:
        e -= 1
    half_ulp_diag = Fr(2) ** (e - 53)
    half_ulp_xy = Fr(2) ** (SXY_MIN_EXP - 53)
    if not Fr(2) ** SREF_EXP * B_L * B_L < min(half_ulp_diag, half_ulp_xy):
        errors.append("Sigma_ref del riferimento esatto non sparisce nell'arrotondamento di Sigma_eff")
    # Bilancio per versione: U_3 spende eta_v; U_A ed eps_h insieme spendono eta_v; V versioni spendono eta.
    if P_FIELDS * LEVEL_FIELD != ETA_V or P_AMB * LEVEL_AMB + L_EPSH * LEVEL_EPSH != ETA_V or VERSIONS * ETA_V != ETA:
        errors.append("contabilità delle confidenze delle misure di sviluppo diversa da eta")
    if v["r_disc_max"] != R_DISC:
        errors.append(f"raggio del disco: il più grande intero con V10 per costruzione è {v['r_disc_max']}, non {R_DISC}")
    # Identità di Sigma_eff per la trasformazione vera: ||L||_F^2 <= 2 sigma_1^2 < B_L^2.
    if not 2 * (SCALE_FIX[1] * (1 + ANISO_FIX[1])) ** 2 < B_L * B_L:
        errors.append("la parte lineare vera può superare B_L")
    if not (0 < GAMMA_P < 1 and 0 < GAMMA_REC < 1):
        errors.append("fattori delle alternative fuori da (0, 1)")
    return errors


# ---------------------------------------------------------------- celle del protocollo


def expected_cells(v):
    """Tabella del protocollo -> {chiave della riga: {indice di colonna: testo atteso}}."""
    lu = v["lam_u"]
    cells = {
        "K": {
            "`α`": {1: "10⁻³"}, "`m`": {1: "6"}, "`α/m`": {1: frac(LEVEL)}, "`α/(2m)`": {1: frac(LEVEL_HALF)},
            "`η`": {1: frac(ETA)}, "`V`": {1: str(VERSIONS)}, "`η_v`": {1: frac(ETA_V)}, "`P`": {1: str(P_FIELDS)},
            "`η_v/P`": {1: frac(LEVEL_FIELD)}, "`R`": {1: grp(R_DEV)}, "`b_max`": {1: frac(B_MAX)},
            "`β`": {1: "10⁻³"}, "`P_A`": {1: str(P_AMB)}, "`η_v/(2P_A)`": {1: frac(LEVEL_AMB)},
            "`U_A,max`": {1: frac(U_A_MAX)}, "`R_h`": {1: grp(R_EPSH)}, "`L_h`": {1: str(L_EPSH)},
            "`η_v/(2L_h)`": {1: frac(LEVEL_EPSH)}, "`π₀`": {1: frac(PI0)}, "`m_P`": {1: frac(M_P)},
            "`γ_P`": {1: frac(GAMMA_P)}, "`w₁₀₀₀₀`": {1: str(v["mt"]), 2: f"{MT_INDEX}° valore di `std::mt19937_64` "
                                                                   "costruito di default ([rand.predef])"},
            "`T_svil`": {1: f"{T_DEV_HOURS} ore di CPU"}, "`T_gate`": {1: f"{T_GATE_HOURS} ore di CPU"},
            "`n*`": {1: str(N_TRUE)}, "`N_W`": {1: str(N_WRONG)}, "`D`": {1: str(D_SEP)}, "`Λ`": {1: str(LAMBDA_G)},
            "`μ̄_D`": {1: dec(dfr(MU_D), 1)}, "`π_u,max`": {1: "10⁻⁶"}, "`π_s,max`": {1: "10⁻⁶"},
            "`γ`": {1: frac(GAMMA_REC)}, "`β_D`": {1: frac(BETA_D)}, "`m'`": {1: "1"},
            "`√s2_max·t`": {1: str(SQRT_S2_T)}, "`ν_c`": {1: str(2 * N_TRUE - 6)},
            "`k_A`": {1: str(K_A)}, "`s_A`": {1: str(S_A)},
        },
        "E": {
            "`E1`": {2: sci(v["E1"], 5)}, "`E2(κ²=1)`": {2: sci(v["E2_1"], 2, up=True)},
            "`E2(κ²=4)`": {2: sci(v["E2_4"], 2, up=True)}, "`E1_D`": {2: sci(v["E1_D"], 5)},
            "`b_an`": {2: sci(v["b_an"], 5, up=True)}, "`b_max − b_an`": {2: sci(v["u3_budget"], 5)},
        },
        "CP": {},
        "S": {
            "REC-01": {2: grp(N_REC), 3: frac(v["pi_R"]), 4: frac(LEVEL_HALF), 5: str(v["c_R"]),
                       6: sci(v["tail_R"]), 7: f"`π₁ ≥ {dec(dfr(v['pi1_R']), 4)}`", 8: sci(v["miss_R"], 2, up=True)},
            "MOD-01 (C9)": {2: grp(N_MOD), 3: frac(v["pi_9"]), 4: frac(ALPHA / (4 * M_FAM)), 5: str(v["c_9"]),
                            6: sci(v["tail_9"]), 7: f"`{frac(2 * ALPHA_SEL_MOD)}`", 8: sci(v["miss_9"], 2, up=True)},
            "MOD-01 (C10)": {2: grp(N_MOD), 3: frac(v["pi_10"]), 4: frac(ALPHA / (4 * M_FAM)), 5: str(v["c_10"]),
                             6: sci(v["tail_10"]), 7: f"`{frac(2 * BETA_D)}`", 8: sci(v["miss_10"], 2, up=True)},
            "AMB-01 (S)": {2: grp(N_AMB), 3: frac(v["pi_A"]), 4: frac(LEVEL_HALF), 5: str(v["c_A"]),
                           6: sci(v["tail_A"]), 7: f"`{frac(5 * v['pi_A'])}`", 8: sci(v["miss_A"], 2, up=True)},
            "FALSE-01": {2: grp(N_FALSE), 3: frac(PI_F), 4: frac(LEVEL), 5: str(v["c_F"]), 6: sci(v["tail_F"]),
                         7: f"`{frac(5 * PI_F)}`", 8: sci(v["miss_F"], 2, up=True)},
            "TRI-02 (a)": {2: grp(N_TRI), 3: frac(EPS_T), 4: frac(LEVEL), 5: str(v["c_Ta"]), 6: sci(v["tail_Ta"]),
                           7: f"`{frac(30 * EPS_T)}`", 8: sci(v["miss_Ta"], 2, up=True)},
            "TRI-02 (b)": {2: grp(N_TRI), 3: frac(EPS_H), 4: frac(LEVEL), 5: str(v["c_Tb"]), 6: sci(v["tail_Tb"]),
                           7: f"`{frac(6 * EPS_H)}`", 8: sci(v["miss_Tb"], 2, up=True)},
        },
        "P": {
            "REC-01 (P)": {1: grp(N_RECP), 2: frac(LEVEL_P), 3: str(v["s_P"]), 4: dec(dfr(v["palt_P"]), 4),
                           5: sci(v["miss_P"], 2, up=True)},
            "IMG-01": {1: grp(N_IMG), 2: frac(LEVEL_P), 3: str(v["s_I"]), 4: dec(dfr(v["palt_I"]), 4),
                       5: sci(v["miss_I"], 2, up=True)},
        },
        "L": {
            "sim → aff": {1: "2", 2: "42", 3: frac(ALPHA_SEL), 4: dec(lu["aff-sim"][3], 4), 5: str(lu["aff-sim"][0]),
                          6: sci(lu["aff-sim"][1], 3, up=True), 7: sci(lu["aff-sim"][2], 3)},
            "tra → aff": {1: "4", 2: "42", 3: frac(ALPHA_SEL), 4: dec(lu["aff-tra"][3], 4), 5: str(lu["aff-tra"][0]),
                          6: sci(lu["aff-tra"][1], 3, up=True), 7: sci(lu["aff-tra"][2], 3)},
            "tra → sim": {1: "2", 2: "44", 3: frac(ALPHA_SEL), 4: dec(lu["sim-tra"][3], 4), 5: str(lu["sim-tra"][0]),
                          6: sci(lu["sim-tra"][1], 3, up=True), 7: sci(lu["sim-tra"][2], 3)},
            "tra → sim (C9)": {1: "2", 2: "44", 3: frac(ALPHA_SEL_MOD), 4: dec(lu["sim-tra-C9"][3], 4),
                               5: str(lu["sim-tra-C9"][0]), 6: sci(lu["sim-tra-C9"][1], 3, up=True), 7: sci(lu["sim-tra-C9"][2], 3)},
        },
        "Y": {
            "`χ²₂`": {1: str(v["y_s"][2][0]), 2: sci(v["y_s"][2][1], 3, up=True)},
            "`χ²₄`": {1: str(v["y_s"][4][0]), 2: sci(v["y_s"][4][1], 3, up=True)},
        },
        "DIST": {
            "`q_ν`": {1: dec(v["q_ad"], 4)}, "`λ_D,min`": {1: str(v["lam_D"])},
            "`β_D(λ_D,min)`": {1: sci(v["beta_D_val"], 4, up=True)},
            "`β_D(λ_D,min − 1)`": {1: sci(v["beta_D_prev"], 4)},
            "rms dello scarto": {1: dec(v["mu_rms"], 2)},
        },
        "REC-ALT": {},
        "P-ALT": {},
        "FIX": {
            "scala della similitudine e dell'affine": {1: f"da {dec(dfr(SCALE_FIX[0]), 2)} a {dec(dfr(SCALE_FIX[1]), 2)}"},
            "anisotropia dell'affine `σ₁/σ₂ − 1`": {1: f"da {frac(ANISO_FIX[0])} a {frac(ANISO_FIX[1])}"},
            "rotazione della parte lineare": {1: "`(−π, π]`"},
            "traslazione del centro `δ = T(F c) − c`, per componente": {1: f"da −{T_MAX} a {T_MAX} px"},
            "raggio `r_D` del disco delle posizioni del riferimento attorno a `c`": {1: f"{R_DISC} px"},
            "`σ` dei centroidi (radici degli autovalori di `Σ_nom`)": {1: f"da {frac(SIGMA_FIX[0])} a {frac(SIGMA_FIX[1])} px"},
            "rapporto dei due `σ` di una stella": {1: f"`≤ {AXIS_RATIO}`"},
            "modulo di `Σ_xy` di ogni stella del frame": {1: f"`≥ 2{str(SXY_MIN_EXP).translate(SUP)}` px²"},
            "`Σ_ref` del riferimento esatto": {1: f"`2{str(SREF_EXP).translate(SUP)}·I` px²"},
            "tetto `B_L` di `‖L‖_F` per l'identità di `Σ_eff`": {1: str(B_L)},
            "geometria delle liste": {1: f"{WIDTH} × {WIDTH}"},
            "stelle per lista, selezionate": {1: f"{N_LIST}, {K_STARS}"},
            "tentativi massimi per design": {1: grp(TRIES_MAX)},
        },
        "CAMPI": {k: {i + 1: c for i, c in enumerate(row)} for k, row in FIELDS.items()},
        "N": {},
    }
    for key, (fields, num, rule) in ASSIGN.items():
        num_txt = grp(num[0]) + num[1] if isinstance(num, tuple) else grp(num)
        cells["N"][key] = {1: fields, 2: num_txt, 3: rule}
    for name, lims, xm, n, lev, budget in (("U_3", v["u3_lims"], v["u3_xmax"], R_DEV, LEVEL_FIELD, None),
                                           ("U_A", v["ua_lims"], v["ua_xmax"], R_DEV, LEVEL_AMB, U_A_MAX),
                                           ("ε_h", v["eh_lims"], v["eh_xmax"], R_EPSH, LEVEL_EPSH, EPS_H)):
        row = {1: grp(n), 2: frac(lev), 3: str(xm)}
        for x in range(4):
            row[4 + x] = sci(lims[x], 4, up=True) if x < len(lims) else "—"
        row[8] = sci(lims[xm + 1], 4)
        cells["CP"][f"`{name}`"] = row
    for p, (nu, q, pi1) in v["rec_alt"].items():
        cells["REC-ALT"][str(p)] = {1: str(nu), 2: dec(q, 4), 3: dec(pi1, 4)}
    for p, (nu, pn, pa) in v["recp"].items():
        cells["P-ALT"][str(p)] = {1: str(nu), 2: dec(pn, 4), 3: dec(pa, 4)}
    return cells


def parse_tables(text):
    """Tabelle marcate da una riga `<!-- tabella X -->`: {X: {chiave della prima cella: [celle]}}."""
    tables = {}
    current = None
    for ln in text.splitlines():
        m = re.match(r"^<!-- tabella ([A-Z-]+) -->$", ln.strip())
        if m:
            current = m.group(1)
            if current in tables:
                fail(f"tabella {current} dichiarata due volte")
            tables[current] = {}
            continue
        if current is None:
            continue
        if not ln.startswith("|"):
            if ln.strip() == "" and tables[current]:
                current = None
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if set(cells[0]) <= set("-: "):
            if len(tables[current]) != 1:
                fail(f"tabella {current}: riga di separazione fuori posto")
            tables[current].clear()  # la riga prima della separazione è l'intestazione
            continue
        if cells[0] in tables[current]:
            fail(f"tabella {current}: riga «{cells[0]}» ripetuta")
        tables[current][cells[0]] = cells
    return tables


# Frasi della prosa con cifre, ciascuna cercata solo nella propria sezione di secondo livello («0» = prima di §1) e
# confrontata parola per parola; i numeri del protocollo vi entrano dalle costanti dello script.
_Q95 = dec(dfr(1 - Q_P), 2)
_FP = f"`F_r ≤ (1 + m_P)² F⁻¹_{{p,ν}}({_Q95})`"
_EXP = f"exp(−(D − √s2_max·t)²/(2κ²Λ))"
PROSE = (
    ("0", "Versione 1."),
    ("0", "(uscita 0)"),
    ("0", f"in decimale a {PREC} cifre con confronti che esigono uno scarto oltre 10{str(GUARD_EXP).translate(SUP)}"),
    ("1", f"(`m` = {M_FAM}, C-05 §9.3)"),
    ("1", "`κ² ∈ {1, s2_max}`"),
    ("2", "`(1 + 2m_P)⁻²`"),
    ("2", "`2n* − 6`"),
    ("2", "`⌊(f_s/2)·k_A⌋`"),
    ("3", "`n = hi − lo + 1`, `τ = 2^64 mod n`"),
    ("3", "**Uniforme in (0, 1)**: `u = ((w ≫ 12) + 1/2) · 2⁻⁵²`"),
    ("3", "il numeratore `2(w ≫ 12) + 1` è dispari e sotto `2^53`"),
    ("3", "`v₁ = 2u₁ − 1`, `v₂ = 2u₂ − 1`, `s = v₁² + v₂²`, coppia rifiutata se `s ≥ 1`; altrimenti "
          "`f = sqrt(−2 log(s)/s)`"),
    ("3", "IEEE 754"),
    ("3", "2×2"),
    ("3", "intero a 64 bit"),
    ("3", "`k = 0, 1, …`"),
    ("4", "`κ²` = 1"),
    ("4", "(`(W − 1)/2` per componente in coordinate a base 0"),
    ("4", "`|(T(F x) − c)_i| ≤ σ₁ r_D + δ_max ≤ (W − 1)/2 − D·σ_max` con `σ₁ ≤ s_max(1 + a_max)`"),
    ("4", f"`centroid_cov = 2{str(SREF_EXP).translate(SUP)}·I`"),
    ("4", f"fuori diagonale `≥ 2{str(SXY_MIN_EXP).translate(SUP)}` in modulo"),
    ("4", "`Σ_ref = 0`"),
    ("4", "`‖L‖_F ≤ √2·σ₁`"),
    ("4", "la rotazione di 180°"),
    ("4", "`(1 − ρ)·k(H1)`"),
    ("4", "`κ₁ ≤ κ_max(m, p)/2`"),
    ("4", "`μ_i = ‖Σ_i^{−1/2}(x⁰_i − T̄(x_i))‖ ≤ μ̄_D`"),
    ("5", "n* e^{−t²/2}"),
    ("5", _EXP),
    ("5", "exp(−(D − √s2_max·t)²/(2Λ))"),
    ("5", f"exp(−(D − √s2_max·t)²/({2 * S2_MAX}Λ))"),
    ("5", "`κ²` = 1"),
    ("5", "`κ²χ²₂`"),
    ("5", "exp(−(√s2_max·t − μ̄_D)²/2)"),
    ("5", "`Y = 1`"),
    ("5", "`1 − η_v/P`"),
    ("5", "Limite con 0 eventi | con 1 | con 2 | con 3 |"),
    ("5", "`x_max + 1`"),
    ("5", "`≤ α/(2m) + η = α/m`"),
    ("6", "`ν = 2n* − p`"),
    ("6", "I_r = 1"),
    ("6", "F⁻¹_{p,ν}(1 − π₀)"),
    ("6", "`f_crit = F⁻¹_{d₁,ν}(1 − α_sel)`"),
    ("6", "π_u,max/2"),
    ("6", "`λ_min − 2`"),
    ("6", "((1 + a)σ₂ − σ₁)/(2 + a)"),
    ("6", "`q` = 4 per l'affine e 2 per la similitudine"),
    ("6", _FP),
    ("6", f"`< {_Q95}`"),
    ("6", f"sopra {_Q95} col margine"),
    ("7", "`≤ 2·α/(4m) + η = α/m`"),
    ("7", "`α/(4m)`"),
    ("7", "`α/(2m)`"),
    ("7", "`1 − β`"),
    ("7", "I_r = 1"),
    ("7", "2α_sel"),
    ("7", "`2β_D`"),
    ("7", "`1 − α_ad`"),
    ("7", "`κ²` = 1"),
    ("8", "2(β_R + ε_t/δ + ε_h)"),
    ("8", "`Y = 1`"),
    ("8", "`1 − η_v/(2P_A)`"),
    ("8", "`η_v/2 + η_v/2 = η_v`"),
    ("8", "`η_v/(2P_A)`"),
    ("8", "`η_v/(2L_h)`"),
    ("8", "`≤ α/(2m) + η = α/m`"),
    ("8", "`5π_A,max`"),
    ("10", "`C(k(H), 3)`"),
    ("10", "`Y_a = 1`"),
    ("10", "`Y_b = 1`"),
    ("10", _FP),
    ("10", f"`< {_Q95}`"),
    ("10", "`(1 + 2m_P)²`"),
    ("10", "`p ∈ {2, 4, 6}` e `ν` pari da `2k_min − p` a `2K − p`"),
    ("11", "`d² ≤ (√s2_max·t − m_r)²`"),
    ("11", "`d² ≥ (√s2_max·t + m_r)²`"),
    ("12", "`Y = 1`"),
    ("12", "`1 − η_v/(2L_h)`"),
    ("13", "`P(Bin(N, alternativa) ≤ c − 1)`"),
    ("13", "`pairs_max` = 2^20"),
    ("16", f"`P` = {P_FIELDS}"),
    ("16", "`α/(4m)`"),
    ("16", "`κ²` = 1"),
    ("16", f"`centroid_cov = 2{str(SREF_EXP).translate(SUP)}·I`"),
)


DIGIT = "[0-9\u2070\u00b9\u00b2\u00b3\u2074-\u2079\u2080-\u2089]"


def check_prose(text, cells):
    """Ogni cifra del protocollo fuori dalle celle controllate sta in una frase di PROSE, cercata solo nella propria
    sezione di secondo livello, o in un identificatore di IDENT."""
    errors = []
    checked = {t: {k: set(cols) for k, cols in rows.items()} for t, rows in cells.items()}
    sections = {"0": []}
    sec = "0"
    current, body = None, False
    for ln in text.splitlines():
        h = re.match(r"^## ([0-9]+)\. ", ln)
        if h:
            sec = h.group(1)
            if sec in sections:
                errors.append(f"{PROSE_DOC}: sezione {sec} ripetuta")
            sections[sec] = [ln[h.end():]]
            continue
        out = sections[sec]
        m = re.match(r"^<!-- tabella ([A-Z-]+) -->$", ln.strip())
        if m:
            current, body = m.group(1), False
            continue
        if current is not None and ln.startswith("|"):
            row = [c.strip() for c in ln.strip().strip("|").split("|")]
            if set(row[0]) <= set("-: "):
                body = True
                continue
            if body:
                masked = {0, 1} if current == "SEED" else {0} | checked.get(current, {}).get(row[0], set())
                out.append(" | ".join(c for i, c in enumerate(row) if i not in masked))
                continue
            out.append(ln)
            continue
        if current is not None and body and ln.strip() == "":
            current = None
        out.append(re.sub(r"^#+ +[0-9]+(\.[0-9]+)*\.? *", "", ln) if ln.startswith("#") else ln)
    prose = {s: "\n".join(lines) for s, lines in sections.items()}
    for s, phrase in PROSE:
        if s not in prose:
            errors.append(f"{PROSE_DOC}: manca la sezione {s}")
            continue
        if phrase not in prose[s]:
            errors.append(f"{PROSE_DOC}: §{s}: manca la frase controllata «{phrase}»")
        prose[s] = prose[s].replace(phrase, " ")
    for s, body_text in prose.items():
        for rx in IDENT:
            body_text = re.sub(rx, " ", body_text)
        for ln in body_text.splitlines():
            if re.search(DIGIT, ln):
                spots = [ln[max(0, mm.start() - 25):mm.end() + 25] for mm in re.finditer(DIGIT + "+", ln)]
                errors.append(f"{PROSE_DOC}: §{s}: numero fuori da celle e frasi controllate: " + " … ".join(spots))
    return errors


def check_doc(v, root):
    errors = []
    path = os.path.join(root, PROTOCOL)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    tables = parse_tables(text)
    cells = expected_cells(v)
    errors += check_prose(text, cells)
    for tname, rows in cells.items():
        if tname not in tables:
            errors.append(f"{PROTOCOL}: manca la tabella {tname}")
            continue
        for key, cols in rows.items():
            if key not in tables[tname]:
                errors.append(f"{PROTOCOL}: tabella {tname}, manca la riga «{key}»")
                continue
            got = tables[tname][key]
            for idx, want in cols.items():
                have = got[idx] if idx < len(got) else None
                if have != want:
                    errors.append(f"{PROTOCOL}: tabella {tname}, riga «{key}», colonna {idx}: «{have}» invece di «{want}»")
    # Seed: tabella SEED con nome e valore; tutti distinti, nel blocco 2026111170xx, assenti dagli altri documenti.
    seeds_doc = {k: c[1] for k, c in tables.get("SEED", {}).items()}
    for name, seed in SEEDS.items():
        if seeds_doc.get(name) != str(seed):
            errors.append(f"{PROTOCOL}: seed «{name}» = «{seeds_doc.get(name)}» invece di {seed}")
    if set(seeds_doc) != set(SEEDS):
        errors.append(f"{PROTOCOL}: righe della tabella SEED diverse dall'elenco dello script: "
                      f"{sorted(set(seeds_doc) ^ set(SEEDS))}")
    if len(set(SEEDS.values())) != len(SEEDS):
        errors.append("seed ripetuti")
    if any(not re.fullmatch(r"2026111170\d\d", str(s)) for s in SEEDS.values()):
        errors.append("seed fuori dal blocco 2026111170xx")
    own = {os.path.normpath(os.path.join(root, p)) for p in (PROTOCOL, RECORD, "tools/check_m3f_protocol.py")}
    for base in SEED_DIRS:
        for dirpath, _dirs, files in os.walk(os.path.join(root, base)):
            for fn in files:
                full = os.path.normpath(os.path.join(dirpath, fn))
                if full in own or not fn.endswith(SEED_EXT):
                    continue
                with open(full, encoding="utf-8", errors="replace") as fh:
                    if re.search(r"\b2026111170\d\d\b", fh.read()):
                        errors.append(f"seed del blocco 2026111170xx già presenti in {os.path.relpath(full, root)}")
    # Record: SHA-256 del protocollo.
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    rec = os.path.join(root, RECORD)
    if not os.path.exists(rec):
        errors.append(f"manca {RECORD}")
    else:
        with open(rec, encoding="utf-8") as f:
            rtext = f.read()
        if f"`{digest}`" not in rtext:
            errors.append(f"{RECORD}: non riporta lo SHA-256 del protocollo ({digest})")
    return errors, digest


def report(v):
    out = []
    for k in ("E1", "E2_1", "E2_4", "E1_D", "b_an", "u3_budget"):
        out.append(f"{k} = {sci(v[k], 6)}")
    out.append(f"U_3: x_max = {v['u3_xmax']}, limiti {[sci(u, 4, up=True) for u in v['u3_lims']]}")
    out.append(f"U_A: x_max = {v['ua_xmax']}, limiti {[sci(u, 4, up=True) for u in v['ua_lims']]}")
    out.append(f"eps_h: x_max = {v['eh_xmax']}, limiti {[sci(u, 4, up=True) for u in v['eh_lims']]}")
    out.append(f"REC-01: pi_R = {frac(v['pi_R'])}, c = {v['c_R']}, coda {sci(v['tail_R'])}, pi1 >= {float(v['pi1_R'])}, "
               f"mancata {sci(v['miss_R'], 2, up=True)}; alternative {[(p, x[0], dec(x[1], 4), dec(x[2], 4)) for p, x in v['rec_alt'].items()]}")
    for key, (lam, val, prev, f) in v["lam_u"].items():
        out.append(f"lambda_u {key}: {lam} (P <= {sci(val, 3, up=True)}; f_crit {dec(f, 4)}; a lam-2: {sci(prev, 3) if prev else '-'})")
    out.append(f"y_s: chi2_2 {v['y_s'][2][0]}, chi2_4 {v['y_s'][4][0]}")
    out.append(f"q_nu = {dec(v['q_ad'], 4)}, lambda_D = {v['lam_D']} (beta {sci(v['beta_D_val'], 4)}, prima {sci(v['beta_D_prev'], 4)}), rms {dec(v['mu_rms'], 2)}")
    for k in ("9", "10"):
        out.append(f"MOD C{k}: pi = {frac(v['pi_' + k])}, c = {v['c_' + k]}, coda {sci(v['tail_' + k])}, mancata {sci(v['miss_' + k], 2, up=True)}")
    out.append(f"AMB: pi_A = {frac(v['pi_A'])}, c = {v['c_A']}, coda {sci(v['tail_A'])}, mancata {sci(v['miss_A'], 2, up=True)}")
    out.append(f"FALSE: c = {v['c_F']}, coda {sci(v['tail_F'])}, mancata {sci(v['miss_F'], 2, up=True)}")
    out.append(f"TRI a: c = {v['c_Ta']}, coda {sci(v['tail_Ta'])}, mancata {sci(v['miss_Ta'], 2, up=True)}")
    out.append(f"TRI b: c = {v['c_Tb']}, coda {sci(v['tail_Tb'])}, mancata {sci(v['miss_Tb'], 2, up=True)}")
    out.append(f"REC P: s = {v['s_P']}, palt {float(v['palt_P'])}, mancata {sci(v['miss_P'], 2, up=True)}; "
               f"{[(p, x[0], dec(x[1], 4), dec(x[2], 4)) for p, x in v['recp'].items()]}")
    out.append(f"IMG: s = {v['s_I']}, palt {float(v['palt_I'])} a {v['img_worst'][1]}, mancata {sci(v['miss_I'], 2, up=True)}")
    return out


def main(argv):
    if any(a not in ("--print",) for a in argv[1:]):
        sys.exit("uso: python3 -S tools/check_m3f_protocol.py [--print]")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    v = compute()
    for line in report(v):
        print(line)
    errors = self_checks(v)
    if "--print" in argv:
        if errors:
            sys.exit("check_m3f_protocol:\n" + "\n".join(errors))
        return
    doc_errors, digest = check_doc(v, root)
    errors += doc_errors
    if errors:
        sys.exit("check_m3f_protocol:\n" + "\n".join(errors))
    print(f"SHA-256 di {PROTOCOL}: {digest}")
    print("check_m3f_protocol: tutti i numeri coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except (ArithmeticError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
        sys.exit(f"check_m3f_protocol: errore inatteso: {e!r}")
