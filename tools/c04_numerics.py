#!/usr/bin/env python3 -S
"""Verifiche numeriche del contratto C-04 (docs/contracts/C-04-stelle.md).

Ogni sezione ricalcola i numeri che il contratto marca «(V)» e li confronta col letterale scritto nella riga che li
dichiara (`vcheck`: tolleranza mezza unità dell'ultima cifra scritta); un controllo che non torna termina con uscita 1
e la diagnosi. Solo libreria standard, aritmetica float a 64 bit dove il contratto non
chiede altro, aritmetica intera per le tabelle di memoria.

Sezioni:
  costanti   q = Φ⁻¹(3/4), 1/(4qφ(q)), √(π/2), Δb(ε) della mediana (C-04 §6.2, §6.5)
  phi        serie di Taylor di erf usata dal prodotto contro math.erf (C-04 §6.1)
  noise      soglie e potenza di G-NOISE-L sulla configurazione di riferimento (C-04 §6.5)
  clamped    bias di σ̂_MAD con piano observed_clamped in funzione di t = 1/σ_e (C-04 §6.5)
  psfbkg     condizione di M1: bias/σ_CR della PSF a fondo fisso per unità di Δb (C-04 §4.5, L4)
  fpref      fattore del fondo stimato sul riferimento dei falsi positivi (C-04 §9.3)
  quad       errore della quadratura di Gauss-Legendre sul pixel (C-04 §6.3)
  compact    soglia R_c della regola dei compatti per FWHM minime tipiche (C-04 §6.2)
  score      intervallo binomiale esatto della mediana e algoritmo del prodotto (C-04 §6.8)
  memory     tabella di ADR-06, «Estensione M3.e», con i due piani del fondo CFA e i termini di G-PSF (C-04 §8)

Le verifiche di G-PSF (C-04 §4.5, §6.7, §9.3) stanno in tools/c04_psf.py.

Uso: python3 -S tools/c04_numerics.py [sezione ...]   (senza argomenti: tutte)
"""
import math
import os
import re
import sys

FAILS = []
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACT = os.path.join(ROOT, "docs", "contracts", "C-04-stelle.md")
_TEXT = None
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
U = 2.0 ** -53


def check(cond, msg):
    if not cond:
        FAILS.append(msg)


def contract_lines():
    global _TEXT
    if _TEXT is None:
        with open(CONTRACT, encoding="utf-8") as f:
            _TEXT = f.read().splitlines()
    return _TEXT


def parse_literal(lit):
    """Valore e tolleranza (mezza unità dell'ultima cifra) di un letterale del contratto: 0,9640, 6,4·10⁻¹⁷, −0,49%."""
    t = lit.replace("−", "-").replace(" ", "").replace("\u202f", "")
    scale = 1.0
    if t.endswith("%"):
        t = t[:-1]
        scale = 0.01
    if "·10" in t:
        mant, exp = t.split("·10")
        scale *= 10.0 ** int(exp.translate(SUP))
        t = mant
    t = t.replace(",", ".")
    decimals = len(t.split(".")[1]) if "." in t else 0
    return float(t) * scale, 0.5 * 10.0 ** (-decimals) * scale


def segments(anchor):
    """Tratti del contratto legati all'àncora: in ogni riga che la contiene, il testo dall'àncora al «Fatto»
    successivo (o alla fine della riga). Un letterale conta solo dentro questi tratti."""
    out = []
    for ln in contract_lines():
        start = ln.find(anchor)
        while start >= 0:
            rest = ln[start + len(anchor):]
            cut = rest.find("Fatto")
            out.append(rest if cut < 0 else rest[:cut])
            start = ln.find(anchor, start + 1)
    return out


def vcheck(value, lit, anchor):
    """Il letterale `lit` compare nel tratto che segue `anchor` (fino al «Fatto» successivo) e vale `value` entro mezza
    unità."""
    rows = [seg for seg in segments(anchor) if lit in seg]
    if not rows:
        FAILS.append(f"letterale {lit!r} non trovato in una riga con {anchor!r}")
        return
    want, tol = parse_literal(lit)
    if abs(value - want) > tol * (1.0 + 1e-12):
        FAILS.append(f"{anchor}: calcolato {value!r}, scritto {lit} (tolleranza {tol:g})")


# --- Φ del prodotto: serie di Taylor di erf, solo + − × ÷ ------------------------------------------------------
TWO_OVER_SQRT_PI = 1.1283791670955126
INV_SQRT2 = 0.7071067811865476
PHI_ARG_MAX = 4.0


def erf_series(z):
    term = z
    total = z
    n = 0
    while True:
        n += 1
        term = -term * z * z / n
        add = term / (2 * n + 1)
        total += add
        if abs(term) <= 2.0 ** -60:
            return TWO_OVER_SQRT_PI * total


def phi_cdf(x):
    if not (-PHI_ARG_MAX <= x <= PHI_ARG_MAX):
        raise ValueError(f"argomento di Φ fuori da [-4, 4]: {x}")
    return 0.5 + 0.5 * erf_series(x * INV_SQRT2)


def phi_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def bisect_increasing(f, target, lo, hi, iters=64):
    """Più piccolo x in [lo, hi] con f(x) >= target (estremo superiore della forcella)."""
    if f(hi) < target:
        return None
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if f(mid) >= target:
            hi = mid
        else:
            lo = mid
    return hi


def bisect_largest_below(f, target, lo, hi, iters=64):
    """Più grande x in [lo, hi] con f(x) <= target, f crescente (estremo inferiore della forcella)."""
    if f(lo) > target:
        return None
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if f(mid) <= target:
            lo = mid
        else:
            hi = mid
    return lo


# --- costanti ---------------------------------------------------------------------------------------------------
Q = None
PHI1 = None


def sec_costanti():
    global Q, PHI1
    q = bisect_increasing(phi_cdf, 0.75, 0.0, 2.0, 80)
    Q = q
    PHI1 = phi_pdf(1.0)
    infl = 1.0 / (4.0 * q * phi_pdf(q))
    print(f"q = Φ⁻¹(3/4) = {q:.16f}; 1/(4 q φ(q)) = {infl:.6f}; √(π/2) = {math.sqrt(math.pi / 2):.6f}; φ(1) = {PHI1:.17f}")
    check(abs(q - 0.6744897501960817) < 1e-15, "q diverso da 0.6744897501960817")
    vcheck(infl, "1,1664", "funzione d'influenza")
    vcheck(math.sqrt(math.pi / 2), "1,2533", "al primo ordine")
    vcheck(PHI1, "0.24197072451914337", "φ(1) =")
    for eps, lit, anchor in ((0.01, "0,01266", "Spostamento atteso"), (0.05, "0,06601", "Con M1")):
        db = bisect_increasing(phi_cdf, 1.0 / (2.0 * (1.0 - eps)), 0.0, 2.0, 80)
        print(f"Δb/σ della mediana con ε = {eps}: {db:.6f}")
        vcheck(db, lit, anchor)
    vcheck(math.log(2.0 / 1e-6), "14.508657738524219", "ln(2/α_G)")


def sec_phi():
    worst = 0.0
    worst_bound = 0.0
    x = -PHI_ARG_MAX
    while x <= PHI_ARG_MAX + 1e-12:
        ref = 0.5 * math.erfc(-x * INV_SQRT2)
        worst = max(worst, abs(phi_cdf(x) - ref))
        z = abs(x) * INV_SQRT2
        term = z
        absum = z
        n = 0
        while True:
            n += 1
            term = term * z * z / n
            absum += term / (2 * n + 1)
            if term <= 2.0 ** -60:
                break
        k = 4 * n + 6
        gamma = k * U / (1.0 - k * U)
        bound = ((1.0 / math.sqrt(math.pi)) * (2.0 ** -60 + gamma * absum) + 2.0 * U
                 + U * (0.5 + 2.0 * abs(x) * phi_pdf(x)))
        worst_bound = max(worst_bound, bound)
        check(abs(phi_cdf(x) - ref) <= bound + 2.0 * U, f"Φ_serie fuori dal bound in x = {x}")
        x += 1.0 / 512.0
    print(f"max |Φ_serie − Φ_libm| = {worst:.3e}; massimo del bound analitico B(x) su [-4, 4] = {worst_bound:.2e}")
    vcheck(worst_bound, "7,2·10⁻¹²", "max_x B(x)")


# --- G-NOISE-L ----------------------------------------------------------------------------------------------------
ALPHA_G = 1e-6
EPS_U_MAX = 0.01
M_OC = 0.005
L_G = math.log(2.0 / ALPHA_G)              # ogni coda α_G/2
INFL = 1.1664
SAFETY = 4.0
N_NOISE_MIN = 80000
DELTA_G = 0.25


def p_band(s, c, scale=1.0):
    """P(|Z − c| ≤ s) con Z ~ N(0, scale²)."""
    return phi_cdf((s + c) / scale) - phi_cdf((c - s) / scale)


def noise_thresholds(n, n_cell_min, n_node_min):
    k = (n + 1) // 2
    h = math.sqrt(L_G / (2.0 * n))
    m_hi = SAFETY * PHI1 * (math.pi / 2.0) * (1.0 / n_cell_min + 2.0 / n_node_min)
    m_lo = SAFETY * 0.5 / n_cell_min
    s_hi = bisect_increasing(lambda s: p_band(s, 0.0), k / n + h + m_hi, 0.0, 3.0)
    s_lo = bisect_largest_below(lambda s: p_band(s, 0.0), k / n - h - m_lo, 0.0, 3.0)
    if s_hi is None or s_lo is None:
        return None
    return dict(n=n, k=k, h=h, m_hi=m_hi, m_lo=m_lo,
                tau_hi_m=(s_hi / Q) * (1.0 + INFL * EPS_U_MAX), tau_lo_m=(s_lo / Q) * (1.0 - M_OC))


def noise_power(th, delta):
    """Probabilità di non rifiutare V_vera = (1 ± δ)V, con la stessa maggiorazione di Hoeffding del criterio."""
    n, k, m_hi = th["n"], th["k"], th["m_hi"]
    up = math.sqrt(1.0 + delta)
    p_hi = p_band(th["tau_hi_m"] * Q / up, 0.0) + m_hi
    miss_hi = math.exp(-2.0 * n * (k / n - p_hi) ** 2) if p_hi < k / n else 1.0
    dn = math.sqrt(1.0 - delta)
    p_lo = p_band(th["tau_lo_m"] * Q / ((1.0 + INFL * EPS_U_MAX) * dn), 0.0) - m_hi
    miss_lo = math.exp(-2.0 * n * (p_lo - k / n) ** 2) if p_lo > k / n else 1.0
    return miss_hi, miss_lo


def sec_noise():
    print(f"α_G = {ALPHA_G}, ε_max = {EPS_U_MAX}, m_oc = {M_OC}, fattore {SAFETY}, δ_G = {DELTA_G}")
    th = noise_thresholds(N_NOISE_MIN, 512, 512)
    mh, ml = noise_power(th, DELTA_G)
    print(f"n = {N_NOISE_MIN}, celle e nodi da 512: τ_lo* = {th['tau_lo_m']:.4f}, τ_hi* = {th['tau_hi_m']:.4f}, "
          f"mancata rilevazione alto {mh:.2e}, basso {ml:.2e}")
    vcheck(th["tau_lo_m"], "0,9640", "Soglie di riferimento")
    vcheck(th["tau_hi_m"], "1,0556", "Soglie di riferimento")
    check(mh <= 1e-3 and ml <= 1e-3, f"potenza di G-NOISE-L insufficiente a n = {N_NOISE_MIN}: {mh}, {ml}")
    vcheck(mh, "4,6·10⁻¹⁷", "**Potenza**")
    vcheck(ml, "6,6·10⁻⁷⁷", "**Potenza**")
    th2 = noise_thresholds(N_NOISE_MIN // 4, 512, 512)
    mh2, ml2 = noise_power(th2, DELTA_G)
    print(f"n = {N_NOISE_MIN // 4}: mancata rilevazione alto {mh2:.2e}, basso {ml2:.2e}")
    vcheck(mh2, "0,20", "**Potenza**")
    th3 = noise_thresholds(10 ** 6, 3906, 3906)
    print(f"n = 10⁶, celle e nodi da 3906: τ_lo* = {th3['tau_lo_m']:.4f}, τ_hi* = {th3['tau_hi_m']:.4f}")
    vcheck(th3["tau_lo_m"], "0,9876", "Soglie di riferimento")
    vcheck(th3["tau_hi_m"], "1,0208", "Soglie di riferimento")


def sec_clamped():
    def h_inv(y, t):
        if y == 0.0:
            return 0.0
        disc = math.sqrt(t * t * y ** 4 + 4.0 * y * y)
        return (t * y * y + disc) / 2.0 if y > 0 else (t * y * y - disc) / 2.0

    worst = {}
    for t in (0.2, 0.4, 0.45):
        f = lambda s: phi_cdf(h_inv(s, t)) - phi_cdf(h_inv(-s, t))
        s = bisect_increasing(f, 0.5, 0.0, 1.5, 80)
        worst[t] = s / Q - 1.0
        print(f"t = {t}: bias relativo di σ̂_MAD = {worst[t]:+.5f}")
    vcheck(worst[0.2], "−0,12%", "`observed_clamped` (H-CLAMP)")
    vcheck(worst[0.4], "−0,49%", "`observed_clamped` (H-CLAMP)")
    vcheck(worst[0.45], "−0,61%", "`observed_clamped` (H-CLAMP)")
    check(abs(worst[0.4]) <= M_OC < abs(worst[0.45]), "m_oc non separa t = 0.4 da t = 0.45")


# --- PSF a fondo fisso: bias per unità di Δb --------------------------------------------------------------------
def pix_gauss(ix, iy, x0, y0, s):
    def axis(i, c):
        a = (i - 0.5 - c) / (s * math.sqrt(2.0))
        b = (i + 0.5 - c) / (s * math.sqrt(2.0))
        return 0.5 * (math.erf(b) - math.erf(a))
    return axis(ix, x0) * axis(iy, y0)


def solve(a, b):
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for j in range(c, n + 1):
                m[r][j] -= f * m[c][j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][j] * x[j] for j in range(r + 1, n))) / m[r][r]
    return x


def inverse(a):
    n = len(a)
    cols = [solve(a, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def bias_ratios(model, theta, half):
    """|bias|/σ_CR per Δb = σ (fondo fisso, rumore di fondo unitario) per ogni parametro di una sola stella."""
    pts = [(ix, iy) for iy in range(-half, half + 1) for ix in range(-half, half + 1)]
    h = 1e-5
    npar = len(theta)
    jac = []
    for p in pts:
        row = []
        for i in range(npar):
            tp = theta[:]
            tm = theta[:]
            tp[i] += h
            tm[i] -= h
            row.append((model(tp, p) - model(tm, p)) / (2 * h))
        jac.append(row)
    jtj = [[sum(r[i] * r[j] for r in jac) for j in range(npar)] for i in range(npar)]
    jt1 = [sum(r[i] for r in jac) for i in range(npar)]
    cov = inverse(jtj)
    bias = [sum(cov[i][j] * jt1[j] for j in range(npar)) for i in range(npar)]
    return [abs(bias[i]) / math.sqrt(cov[i][i]) for i in range(npar)]


def moffat_model(beta, nodes):
    def model(th, p):
        x0, y0, flux, fwhm = th
        alpha2 = (fwhm / 2.0) ** 2 / (2.0 ** (1.0 / beta) - 1.0)
        norm = (beta - 1.0) / (math.pi * alpha2)
        f = lambda x, y: norm * (1.0 + ((x - x0) ** 2 + (y - y0) ** 2) / alpha2) ** (-beta)
        return flux * pixel_integral(f, p[0], p[1], nodes, 2)
    return model


def gauss_model(th, p):
    return th[2] * pix_gauss(p[0], p[1], th[0], th[1], th[3] / 2.3548200450309493)




def sec_psfbkg():
    """Condizione di M1 (L4): stella gaussiana circolare, FWHM 3 px, un solo parametro di larghezza, fondo fisso."""
    db_m1 = bisect_increasing(phi_cdf, 1.0 / (2.0 * 0.95), 0.0, 2.0, 80)
    g = bias_ratios(gauss_model, [0.13, -0.21, 1000.0, 3.0], 7)
    print(f"FWHM 3 px, stampo 15: |bias|/σ_CR per Δb = σ: larghezza {g[3]:.3f}, flusso {g[2]:.3f}")
    vcheck(g[3], "4,63", "Fatto (V, `psfbkg`)")
    vcheck(g[2], "6,55", "Fatto (V, `psfbkg`)")
    vcheck(float(math.floor((0.5 / (g[3] * db_m1)) ** 2)), "2", "solo fino a")


# --- quadratura ---------------------------------------------------------------------------------------------------
def gl_nodes(n):
    nodes = []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1.0)
            dx = p1 / dp
            x -= dx
            if abs(dx) < 1e-16:
                break
        nodes.append((x, 2.0 / ((1.0 - x * x) * dp * dp)))
    return nodes


def pixel_integral(f, ix, iy, nodes, sub):
    total = 0.0
    hsub = 1.0 / sub
    for sy in range(sub):
        cy = iy - 0.5 + (sy + 0.5) * hsub
        for sx in range(sub):
            cx = ix - 0.5 + (sx + 0.5) * hsub
            for xn, wx in nodes:
                for yn, wy in nodes:
                    total += wx * wy * f(cx + 0.5 * hsub * xn, cy + 0.5 * hsub * yn)
    return total * 0.25 * hsub * hsub


def sec_quad():
    fwhm = 1.0
    s = fwhm / 2.3548200450309493
    norm_g = 1.0 / (2.0 * math.pi * s * s)
    gauss = lambda x, y: norm_g * math.exp(-(x * x + y * y) / (2.0 * s * s))
    beta = 1.5
    alpha2 = (fwhm / 2.0) ** 2 / (2.0 ** (1.0 / beta) - 1.0)
    norm_m = (beta - 1.0) / (math.pi * alpha2)
    moffat = lambda x, y: norm_m * (1.0 + (x * x + y * y) / alpha2) ** (-beta)
    n8 = gl_nodes(8)
    nref = gl_nodes(10)
    offsets = [(0.0, 0.0), (0.5, 0.5), (0.25, 0.1)]
    results = {}
    for name, f in (("gaussiana", gauss), ("moffat β=1.5", moffat)):
        for sub in (1, 2, 4):
            worst = 0.0
            for ox, oy in offsets:
                g = lambda x, y: f(x - ox, y - oy)
                for iy in range(-2, 3):
                    for ix in range(-2, 3):
                        if name == "gaussiana":
                            ref = pix_gauss(ix, iy, ox, oy, s)
                        else:
                            ref = pixel_integral(g, ix, iy, nref, 16)
                        worst = max(worst, abs(pixel_integral(g, ix, iy, n8, sub) - ref))
            results[(name, sub)] = worst
            print(f"{name}, FWHM {fwhm} px, Gauss-Legendre 8×8 su {sub}×{sub} sottocelle: errore massimo per pixel {worst:.2e} (frazione del flusso)")
    vcheck(results[("gaussiana", 2)], "1,2·10⁻¹⁵", "Fatto (V, `quad`)")
    vcheck(results[("moffat β=1.5", 2)], "9,5·10⁻¹³", "Fatto (V, `quad`)")


def sec_compact():
    def rc_of(fwhm):
        s = fwhm / 2.3548200450309493
        return ((2.0 * phi_cdf(0.5 / s) - 1.0) / (2.0 * phi_cdf(1.5 / s) - 1.0)) ** 2
    for fwhm, lit in ((1.0, "0,5795"), (1.2, "0,4566"), (1.5, "0,3343")):
        print(f"FWHM minima {fwhm} px: R_c = {rc_of(fwhm):.5f}")
        vcheck(rc_of(fwhm), lit, "Fatto: per una stella con rapporto vero")
    check(rc_of(1.2) < 0.5 < rc_of(1.0), "R_c non separa i cosmici di due pixel fra 1.0 e 1.2 px")


GAMMA_LEVEL = 0.3173


def median_interval_exact(n):
    """j esatto in aritmetica intera: 2·Σ_{i<j} C(n, i) ≤ 0,3173·2^n."""
    total = 3173 * (1 << n)
    tail = 0
    coef = 1
    best = None
    for j in range(1, n // 2 + 1):
        tail += coef
        coef = coef * (n - j + 1) // j
        if 20000 * tail <= total:
            best = j
        else:
            break
    return best


def median_interval_product(n):
    m = n // 2
    r = [0.0] * (n + 1)
    r[m] = 1.0
    for i in range(m, 0, -1):
        r[i - 1] = r[i] * i / (n - i + 1)
    for i in range(m, n):
        r[i + 1] = r[i] * (n - i) / (i + 1)
    total = 0.0
    for v in r:
        total += v
    kk = 3 * n + 3
    gam = kk * U / (1.0 - kk * U)
    best = None
    tail = 0.0
    for j in range(1, n // 2 + 1):
        tail += r[j - 1]
        if 2.0 * (tail + n * 2.0 ** -1022) * (1.0 + gam) <= GAMMA_LEVEL * total * (1.0 - gam):
            best = j
        else:
            break
    return best


def sec_score():
    for n in (2, 3, 8, 100):
        j = median_interval_exact(n)
        print(f"n = {n}: j = {j}" + ("" if j is None else f", intervallo [X_({j}), X_({n + 1 - j})]"))
    check(median_interval_exact(2) is None and median_interval_exact(3) == 1, "n minimo dell'intervallo diverso da 3")
    vcheck(float(median_interval_exact(8)), "3", "n_s = 8")
    vcheck(float(median_interval_exact(100)), "45", "n_s = 100")
    ns = list(range(3, 1500)) + [2000, 5000, 10000]
    diff = [n for n in ns if median_interval_product(n) != median_interval_exact(n)]
    print(f"algoritmo del prodotto diverso dall'esatto per n in 3…1499, 2000, 5000, 10 000: {len(diff)} casi {diff[:10]}")
    check(not diff, f"l'algoritmo del prodotto non dà lo stesso j dell'esatto per n = {diff[:10]}")


def sec_fpref():
    w1 = [math.comb(8, i) for i in range(9)]
    k = [a * b for a in w1 for b in w1]
    ratio_k = sum(k) / math.sqrt(sum(x * x for x in k))
    out = {}
    for n_node, label in ((3906, "c = 64"), (1024, "c = 32")):
        s = ratio_k * math.sqrt((math.pi / 2.0) / n_node)
        u = 5.0
        f2 = (1.0 + s * s) ** -1.5 * math.exp(u * u * s * s / (2.0 * (1.0 + s * s)))
        out[label] = (s, f2)
        print(f"K-BIN r_k = 4, {label}: σ_δ = {s:.4f}, fattore sul termine d'area di E[χ] a ν = 5: {f2:.3f}")
    vcheck(out["c = 64"][0], "0,102", "fattore del fondo stimato")
    vcheck(out["c = 64"][1], "1,120", "fattore del fondo stimato")
    vcheck(out["c = 32"][1], "1,52", "fattore del fondo stimato")


# --- memoria: ADR-06, «Estensione M3.e» ------------------------------------------------------------------------
def ceil_div(a, b):
    return -(-a // b)


Q_S = 512
PSF_RECORD_KEYS = ("background_adu", "background_sigma_adu", "flux_adu", "flux_sigma_adu", "id", "wing_level_adu",
                   "wing_level_sigma", "x", "y")


def psf_record_max():
    """Byte massimi del record di una stella in `astro.psf.v1` (JSON canonico RFC 8785): graffe, chiavi fra virgolette
    con i due punti, virgole fra i campi e la virgola fra record; 8 numeri f64 nella forma più corta di ECMAScript
    (al più 25 caratteri: in `[10⁻⁶; 10⁻⁵)` la forma è decimale fissa, segno, `0.`, 5 zeri e 17 cifre; la forma
    esponenziale arriva a 24, segno, 17 cifre, punto, `e-308`) e l'identificativo intero (al più 16 cifre, < 2^53)."""
    fixed = 2 + sum(len(k) + 3 for k in PSF_RECORD_KEYS) + (len(PSF_RECORD_KEYS) - 1) + 1
    longest = max(len("-0.0000012345678901234567"), len("-1.2345678901234567e-308"))
    return fixed, fixed + 8 * longest + 16, longest


def plan(w, h, cfa, n_c, m, c, r_k, r_bytes, p_bytes, cores=4, big_m=1048576, tile_rows=None):
    s = w * h
    s_q = ceil_div(w, 2) * ceil_div(h, 2)
    s_d = s_q if cfa else s
    a_d = s_d * (8 + 8 + 4) + 4 * ceil_div(s_d, 2) + 18 * s_q * cfa
    cand = n_c * 64
    res = n_c * 2048
    g_n = 9 * s
    w_d, h_d = (ceil_div(w, 2), ceil_div(h, 2)) if cfa else (w, h)
    bkg = 64 * (ceil_div(w_d, c) * ceil_div(h_d, c) + cfa * ceil_div(ceil_div(w, 2), c) * ceil_div(ceil_div(h, 2), c))
    kt = 16 * (2 * r_k + 1) ** 2
    r_in = 160 * r_bytes
    out = n_c * (2048 + Q_S) + (1 << 20)
    shared = p_bytes + r_in + a_d + cand + res + bkg + g_n + kt + out + big_m
    t_flt = 16 * w
    t_bkg = 16 * c * c
    t_fit = 8 * m * m * (5 + 2 * 8)
    t_psf = 8 * m * m * (9 + 2 * 8)
    per_task = max(t_flt, t_bkg, t_fit, t_psf) + (1 << 14)
    if tile_rows is None:
        tile_rows = min(64, max(1, ceil_div(h, 16)))
    t_b = ceil_div(h, tile_rows)
    t_s = max(t_b, ceil_div(w, c) * ceil_div(h, c), n_c)
    return dict(shared=shared, per_task=per_task, s_min=shared + per_task, t_s=t_s, cores=cores, out=out, s_d=s_d, s_q=s_q,
                a_d=a_d, cand=cand, res=res, g_n=g_n, bkg=bkg, kt=kt, r_in=r_in, t_flt=t_flt, t_bkg=t_bkg, t_fit=t_fit,
                t_psf=t_psf, t_b=t_b, tile_rows=tile_rows, cells=ceil_div(w, c) * ceil_div(h, c), p=p_bytes, big_m=big_m)


def adr06_has(row):
    """Il testo `row` compare nella sezione «Estensione M3.e» di ADR-06 (dal suo titolo al titolo `## ` successivo)."""
    with open(os.path.join(ROOT, "docs", "contracts", "ADR-06-budget-scheduler.md"), encoding="utf-8") as f:
        text = f.read()
    head = "\n## Estensione M3.e"
    start = text.find(head)
    if start < 0:
        FAILS.append("ADR-06: sezione «Estensione M3.e» assente")
        return False
    end = text.find("\n## ", start + len(head))
    return row in text[start:end if end >= 0 else len(text)]


def grp(v):
    t = str(v)
    out = ""
    while len(t) > 3:
        out = " " + t[-3:] + out
        t = t[:-3]
    return t + out


def sec_memory():
    fixed, rec, longest = psf_record_max()
    print(f"record di una stella di astro.psf.v1: {fixed} byte fissi, al più {rec} byte; Q_s = {Q_S}")
    check(fixed == 128, f"byte fissi del record diversi da 128: {fixed}")
    check(rec <= Q_S, f"record di una stella ({rec} byte) oltre Q_s = {Q_S}")
    vcheck(float(rec), "344", "Dimensione: il record di una stella ammessa")
    check(any(f"`Q_s = {Q_S}`" in seg for seg in segments("Dimensione: il record di una stella ammessa")), f"Q_s = {Q_S} non scritto in C-04 §7.1")
    check(adr06_has(f"`Q_s = {Q_S}`"), f"Q_s = {Q_S} non scritto in ADR-06, «Estensione M3.e»")
    check(any(f"di al più {longest} caratteri" in seg for seg in segments("Dimensione: il record di una stella ammessa")),
          f"lunghezza massima di un f64 ({longest}) non scritta in C-04 §7.1")
    check(adr06_has(f"al più {rec} byte: 128 di chiavi e separatori, 8 numeri f64 di al più {longest} caratteri"),
          f"record di {rec} byte e f64 di {longest} caratteri non scritti in ADR-06, «Estensione M3.e»")
    p = 3 * 2880 + 4000320 + 2001600 + 4000320 + 10 ** 6 * (4 + 2 + 4)
    check(p == 20010880, f"P diverso da ADR-06: {p}")
    mono = plan(1000, 1000, 0, 10000, 15, 64, 4, 4096, p)
    cfa = plan(1000, 1000, 1, 10000, 15, 64, 4, 4096, p)
    c16 = plan(1000, 1000, 0, 10000, 15, 16, 4, 4096, p)
    c16m3 = plan(1000, 1000, 0, 10000, 3, 16, 4, 4096, p)
    big = 209715200
    for name, pl in (("mono", mono), ("CFA", cfa), ("c = 16", c16), ("c = 16, m = 3", c16m3)):
        print(f"{name}: OUT = {pl['out']}, shared_s = {pl['shared']}, per_task_s = {pl['per_task']}, S_min = {pl['s_min']}")
    for value, lit in ((mono["s_min"], grp(mono["s_min"])), (cfa["s_min"], grp(cfa["s_min"]))):
        rows = [seg for seg in segments("Fatto (V, `memory`)") if lit in seg]
        check(bool(rows), f"S_min {value} non scritto come {lit} nella riga (V, memory) di C-04")
    two = mono["shared"] + 2 * mono["per_task"]
    w_ec = min(4, mono["t_s"], (big - mono["shared"]) // mono["per_task"])
    expect = [
        f"`OUT` = 10 000·(2048 + 512) + 1 048 576 = {grp(mono['out'])}",
        f"`shared_s` = {grp(mono['shared'])}",
        f"`per_task_s` = 65 536 + 16 384 = {grp(mono['per_task'])}",
        f"`shared_s` = {grp(cfa['shared'])}; `per_task_s` = {grp(cfa['per_task'])}; `S_min` = {grp(cfa['s_min'])}",
        f"`shared_s` = {grp(c16['shared'])}",
        f"| ea | {grp(mono['s_min'])} | — | `whole`, workers 1, `peak` {grp(mono['s_min'])}, sotto working set: sì |",
        f"| eb | {grp(mono['s_min'] - 1)} | — | stop, `minimum_feasible_bytes` {grp(mono['s_min'])} |",
        f"| ec | 209 715 200 | — | workers min(4, 10 000, floor({grp(big - mono['shared'])} / {grp(mono['per_task'])}) = "
        f"{(big - mono['shared']) // mono['per_task']}) = {w_ec}, `peak` = `working_set` = {grp(mono['shared'] + w_ec * mono['per_task'])}, sotto working set: no |",
        f"| ed | {grp(two)} | — | workers min(4, 10 000, floor({grp(two - mono['shared'])} / {grp(mono['per_task'])}) = 2) = 2, `peak` {grp(two)}, sotto working set: sì |",
        f"| ee | {grp(mono['s_min'])} | workers 2 espliciti | stop, `peak` {grp(two)} |",
        f"| ef | {grp(cfa['s_min'])} | CFA | `whole`, workers 1, `peak` {grp(cfa['s_min'])} |",
        f"| eg | {grp(cfa['s_min'] - 1)} | CFA | stop, `minimum_feasible_bytes` {grp(cfa['s_min'])} |",
        f"| eh | 209 715 200 | `c` = 16 | workers 4, `per_task_s` {grp(c16['per_task'])}, `peak` {grp(c16['shared'] + 4 * c16['per_task'])} |",
        f"| ei | 209 715 200 | `c` = 16, `m` = 3 | workers 4, `per_task_s` {grp(c16m3['per_task'])}, `peak` {grp(c16m3['shared'] + 4 * c16m3['per_task'])} |",
        f"| ej | 209 715 200 | `tile_rows` 10 | `T_b` = 100, `T_s` 10 000, workers 4, `peak` {grp(mono['shared'] + 4 * mono['per_task'])} |",
    ]
    def g(v):
        return str(v) if v < 10000 else grp(v)

    mo, cf, c6, c3 = mono, cfa, c16, c16m3
    expect += [
        f"- Mono (`stars_cfa` = 0): `A_d` = 10^6·20 + 4·{g(mo['s_d'] // 2)} = {g(mo['a_d'])}; `CAND` = {g(mo['cand'])}; "
        f"`RES` = 10 000·2048 = {g(mo['res'])}; `G_n` = {g(mo['g_n'])}; `BKG` = 64·16·16 = {g(mo['bkg'])}; `KT` = 16·81 = {g(mo['kt'])}; "
        f"`R_in` = 160·4096 = {g(mo['r_in'])}; `OUT` = 10 000·(2048 + {Q_S}) + 1 048 576 = {g(mo['out'])}; `shared_s` = "
        + " + ".join(g(mo[k]) for k in ('p', 'r_in', 'a_d', 'cand', 'res', 'bkg', 'g_n', 'kt', 'out', 'big_m'))
        + f", cioè `shared_s` = {g(mo['shared'])}; `T_flt` = {g(mo['t_flt'])}, `T_bkg` = 16·64² = {g(mo['t_bkg'])}, "
        f"`T_fit` = 8·225·21 = {g(mo['t_fit'])}, `T_psf` = 8·225·25 = {g(mo['t_psf'])}; `per_task_s` = {g(mo['t_bkg'])} + 16 384 = "
        f"{g(mo['per_task'])}; con `t` = min(64, max(1, ceil(1000/16))) = {mo['tile_rows']}: `T_b` = {mo['t_b']}, celle {mo['cells']}, "
        f"`T_s` = max({mo['t_b']}, {mo['cells']}, 10 000) = {g(mo['t_s'])}; `S_min` = {g(mo['s_min'])}.",
        f"- CFA (`stars_cfa` = 1): `A_d` = {g(cf['s_d'])}·20 + 4·{g(cf['s_d'] // 2)} + 18·{g(cf['s_q'])} = {g(cf['a_d'])}; "
        f"`BKG` = 64·(8·8 + 8·8) = {g(cf['bkg'])}; `shared_s` = {g(cf['shared'])}; `per_task_s` = {g(cf['per_task'])}; `S_min` = {g(cf['s_min'])}",
        f"- `c` = 16: `BKG` = 64·63·63 = {g(c6['bkg'])}, `T_bkg` = 16·16² = {g(c6['t_bkg'])}, `T_psf` domina: "
        f"`per_task_s` = {g(c6['t_psf'])} + 16 384 = {g(c6['per_task'])}; `shared_s` = {g(c6['shared'])} (cella 16: ceil(1000/16) = 63).",
        f"- `c` = 16, `m` = 3: `T_fit` = 8·9·21 = {g(c3['t_fit'])}, `T_psf` = 8·9·25 = {g(c3['t_psf'])}, `T_bkg` = 16·16² = {g(c3['t_bkg'])}, "
        f"`T_flt` domina: `per_task_s` = {g(c3['t_flt'])} + 16 384 = {g(c3['per_task'])}.",
    ]
    check(mo['per_task'] - (1 << 14) == mo['t_bkg'] and c6['per_task'] - (1 << 14) == c6['t_psf'] and c3['per_task'] - (1 << 14) == c3['t_flt'], "termine dominante di per_task_s diverso dal testo")
    for row in expect:
        print(row)
        check(adr06_has(row), f"testo di ADR-06 assente o diverso: {row}")


SECTIONS = dict(costanti=sec_costanti, phi=sec_phi, noise=sec_noise, clamped=sec_clamped, psfbkg=sec_psfbkg,
                fpref=sec_fpref, quad=sec_quad, compact=sec_compact, score=sec_score, memory=sec_memory)


def main(argv):
    names = argv[1:] or list(SECTIONS)
    for name in names:
        if name not in SECTIONS:
            sys.exit(f"c04_numerics: sezione sconosciuta {name!r}; sezioni: {', '.join(SECTIONS)}")
    if "costanti" not in names:
        names = ["costanti"] + names
    for name in names:
        print(f"== {name}")
        SECTIONS[name]()
    if FAILS:
        sys.exit("c04_numerics: controlli falliti:\n" + "\n".join(FAILS))
    print("c04_numerics: tutti i controlli superati")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"c04_numerics: errore inatteso: {e}")
