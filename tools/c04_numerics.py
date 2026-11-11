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
  psfgrid    G-PSF sulla griglia delle FWHM 2…16 px e tre profili: prima (fondo fisso, prefisso) e dopo
             (offset di fondo per stella, cella del fondo scalata con lo stampo, bound sistematico) (C-04 §4.5, §6.7)
  fpref      fattore del fondo stimato sul riferimento dei falsi positivi (C-04 §9.3)
  quad       errore della quadratura di Gauss-Legendre sul pixel (C-04 §6.3)
  compact    soglia R_c della regola dei compatti per FWHM minime tipiche (C-04 §6.2)
  score      intervallo binomiale esatto della mediana e algoritmo del prodotto (C-04 §6.8)
  memory     tabella di ADR-06, «Estensione M3.e», con i due piani del fondo CFA (C-04 §8)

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


def vcheck(value, lit, anchor):
    """Il letterale `lit` compare in una riga del contratto che contiene `anchor` e vale `value` entro mezza unità."""
    rows = [ln for ln in contract_lines() if anchor in ln and lit in ln]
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
    z_v = bisect_increasing(phi_cdf, 1.0 - 1e-3 / 16.0, 0.0, 4.0, 80)
    print(f"z_V = {z_v:.4f}")
    vcheck(z_v, "3.8361", "z_V = Φ⁻¹")
    vcheck(math.log(2.0 / 1e-6), "14.508657738524219", "ln(2/α_G)")
    vcheck(2.0 * math.log(8000.0), "17.9744", "χ²_V = 2·ln(1/α_V)")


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


DB_M2 = None
N_PSF_MIN = 5


def sec_psfbkg():
    """Condizione di M1 (L4): stella gaussiana circolare, FWHM 3 px, un solo parametro di larghezza, fondo fisso."""
    db_m1 = bisect_increasing(phi_cdf, 1.0 / (2.0 * 0.95), 0.0, 2.0, 80)
    g = bias_ratios(gauss_model, [0.13, -0.21, 1000.0, 3.0], 7)
    print(f"FWHM 3 px, stampo 15: |bias|/σ_CR per Δb = σ: larghezza {g[3]:.3f}, flusso {g[2]:.3f}")
    vcheck(g[3], "4,63", "Fatto (V, `psfbkg`)")
    vcheck(g[2], "6,55", "Fatto (V, `psfbkg`)")
    vcheck(float(math.floor((0.5 / (g[3] * db_m1)) ** 2)), "2", "solo fino a")


# --- G-PSF sulla griglia delle FWHM: prima (fondo fisso, prefisso) e dopo (offset per stella, cella scalata) ------
GL4 = None
GRID_FWHM = (1, 2, 3, 4, 5, 8, 12, 16, 31)
KAPPA_MAX = 1.3
PROFILES = (("g", 0.0, "`P-GAUSS`"), ("m", 0.4, "`P-MOFFAT`, β = 2,5"), ("m", 1.0 / 4.765, "`P-MOFFAT`, β = 4,765"))


def profile_density(fam, gamma):
    def dens(x, y, a, b, c2):
        q = a * x * x + 2.0 * b * x * y + c2 * y * y
        d = a * c2 - b * b
        if fam == "g":
            return math.sqrt(d) / (2.0 * math.pi) * math.exp(-q / 2.0)
        return (1.0 - gamma) * math.sqrt(d) / math.pi * math.exp(-math.log1p(gamma * q) / gamma)
    return dens


def pix4(dens, ix, iy, x0, y0, a, b, c2, rule=None):
    t = 0.0
    for xn, wx in (rule or GL4):
        for yn, wy in (rule or GL4):
            t += wx * wy * dens(ix + 0.5 * xn - x0, iy + 0.5 * yn - y0, a, b, c2)
    return 0.25 * t


def psf_case(fam, gamma, fwhm, cell, e_node, pos, n_node):
    """Una stella circolare al centro `pos`, rumore di fondo unitario, stampo di G-PSF 2⌈3·FWHM⌉ + 1. Restituisce:
    g_fix (bias/σ di forma per Δb di M2 con fondo fisso), κ (rapporto delle σ di forma con offset libero),
    r1 (σ_sys/σ_stat di forma con offset libero, mappa di cella `cell` e spostamento di H-SRC ≤ e_node su ogni nodo),
    rm (σ_map/σ_stat: deviazione della parte statistica dei nodi, varianza (π/2)/n_node, propagata)."""
    dens = profile_density(fam, gamma)
    if fam == "g":
        lam = 8.0 * math.log(2.0) / fwhm ** 2
        kf = 2.0 * math.sqrt(2.0 * math.log(2.0))
    else:
        lam = 4.0 * (2.0 ** gamma - 1.0) / (gamma * fwhm ** 2)
        kf = 2.0 * math.sqrt((2.0 ** gamma - 1.0) / gamma)
    half = math.ceil(3.0 * fwhm)
    rule = GL4 if fwhm <= 5 else [(0.0, 2.0)]
    cx, cy = round(pos[0]), round(pos[1])
    pts = [(cx + i, cy + j) for j in range(-half, half + 1) for i in range(-half, half + 1)]
    th = [pos[0], pos[1], 1000.0, 0.0, lam, 0.0, lam]
    hs = [1e-5, 1e-5, 1e-3, 1e-5, lam * 1e-5, lam * 1e-5, lam * 1e-5]

    def model(t, p):
        return t[3] + t[2] * pix4(dens, p[0], p[1], t[0], t[1], t[4], t[5], t[6], rule)

    jac = []
    for p in pts:
        row = []
        for i in range(7):
            tp = th[:]
            tm = th[:]
            tp[i] += hs[i]
            tm[i] -= hs[i]
            row.append((model(tp, p) - model(tm, p)) / (2.0 * hs[i]))
        jac.append(row)

    def shape_q(a, b, c2):
        d = a * c2 - b * b
        return [kf * d ** -0.25, (c2 - a) / (a + c2), -2.0 * b / (a + c2)]

    base = shape_q(lam, 0.0, lam)
    gq = []
    for k in range(3):
        row = []
        for i in range(3):
            v = [lam, 0.0, lam]
            v[i] += lam * 1e-6
            row.append((shape_q(*v)[k] - base[k]) / (lam * 1e-6))
        gq.append(row)

    def analyse(idx):
        jr = [[r[i] for i in idx] for r in jac]
        n = len(idx)
        cov = inverse([[sum(r[a] * r[b] for r in jr) for b in range(n)] for a in range(n)])
        sh = [idx.index(4), idx.index(5), idx.index(6)]

        def qvar(k):
            return sum(gq[k][a] * gq[k][b] * cov[sh[a]][sh[b]] for a in range(3) for b in range(3))

        def qbias(vec):
            jt = [sum(jr[q][a] * vec[q] for q in range(len(pts))) for a in range(n)]
            bv = [sum(cov[a][b] * jt[b] for b in range(n)) for a in range(n)]
            return [sum(gq[k][a] * bv[sh[a]] for a in range(3)) for k in range(3)]
        return qvar, qbias

    qv_fix, qb_fix = analyse([0, 1, 2, 4, 5, 6])
    bc = qb_fix([DB_M2] * len(pts))
    g_fix = max(abs(bc[k]) / math.sqrt(qv_fix(k)) for k in range(3))
    qv, qb = analyse([0, 1, 2, 3, 4, 5, 6])
    kappa = max(math.sqrt(qv(k) / qv_fix(k)) for k in range(3))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pos_q = [0.0, 0.0, 0.0]
    neg_q = [0.0, 0.0, 0.0]
    var_map = [0.0, 0.0, 0.0]
    for jx in range(math.floor(min(xs) / cell) - 1, math.floor(max(xs) / cell) + 2):
        for jy in range(math.floor(min(ys) / cell) - 1, math.floor(max(ys) / cell) + 2):
            vec = [max(0.0, 1.0 - abs(p[0] - jx * cell) / cell) * max(0.0, 1.0 - abs(p[1] - jy * cell) / cell) for p in pts]
            if max(vec) == 0.0:
                continue
            bq = qb(vec)
            for k in range(3):
                if bq[k] > 0.0:
                    pos_q[k] += bq[k] * e_node
                else:
                    neg_q[k] -= bq[k] * e_node
                var_map[k] += bq[k] ** 2 * (math.pi / 2.0) / n_node
    sys_q = [max(pos_q[k], neg_q[k]) for k in range(3)]   # spostamento di H-SRC in [0, E_j] su ogni nodo
    r1 = max(sys_q[k] / math.sqrt(qv(k)) for k in range(3))
    rm = max(math.sqrt(var_map[k] / qv(k)) for k in range(3))
    return g_fix, kappa, r1, rm


def fmt(x, nd):
    return f"{x:.{nd}f}".replace(".", ",")


def sec_psfgrid():
    global GL4, DB_M2
    GL4 = gl_nodes(4)
    DB_M2 = bisect_increasing(phi_cdf, 1.0 / (2.0 * 0.99), 0.0, 2.0, 80)
    worst_all = 0.0
    for fam, gamma, label in PROFILES:
        nstar, kap, sysr, mapr = [], [], [], []
        for fwhm in GRID_FWHM:
            side = 2 * math.ceil(3.0 * fwhm) + 1
            g_fix = None
            worst_k = worst_r = worst_m = 0.0
            for c0 in (32, 64):
                cp = max(c0, 2 * side)
                for pos in ((19.3, 25.7), (0.5 * cp + 0.3, 0.5 * cp - 0.2), (0.4, 0.3)):
                    g, k, r1, rm = psf_case(fam, gamma, fwhm, cp, DB_M2, pos, cp * cp)
                    g_fix = g if g_fix is None else max(g_fix, g)
                    worst_k = max(worst_k, k)
                    worst_r = max(worst_r, r1)
                    worst_m = max(worst_m, rm)
            worst_all = max(worst_all, worst_r)
            nstar.append(str(math.floor((0.5 / g_fix) ** 2)))
            kap.append(fmt(worst_k, 2))
            sysr.append(fmt(10.0 * worst_r, 2))
            mapr.append(fmt(worst_m, 3))
            print(f"{label} FWHM {fwhm}, stampo {side}: κ = {worst_k:.3f}, σ_sys/σ_stat (1 stella) = {worst_r:.4f}, "
                  f"σ_map/σ_stat = {worst_m:.4f}")
            check(worst_k <= KAPPA_MAX, f"{label} FWHM {fwhm}: κ = {worst_k} oltre {KAPPA_MAX}")
        for name, cells in (("prima: stelle utilizzabili `N*`", nstar), ("dopo: costo `κ` sulla σ di forma", kap),
                            ("dopo: `σ_sys/σ_stat` con 100 stelle", sysr), ("dopo: `σ_map/σ_stat` per stella", mapr)):
            row = f"| {label} | {name} | " + " | ".join(cells) + " |"
            print(row)
            check(row in contract_lines(), f"riga della tabella di §4.5 assente o diversa: {row}")
    print(f"massimo di σ_sys/σ_stat per una stella sulla griglia: {worst_all:.4f}")
    vcheck(worst_all, "0,10", "con una stella `σ_sys ≤")
    vcheck(KAPPA_MAX, "1,3", "`κ ≤")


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
        vcheck(rc_of(fwhm), lit, "Rigetto dei compatti")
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
    cells_d = ceil_div(w_d, c) * ceil_div(h_d, c)
    msk = 4 * ceil_div(ceil_div(s_d, 8), 3) + 256 * cells_d
    out = n_c * 2048 + (1 << 20) + msk
    shared = p_bytes + r_in + a_d + cand + res + bkg + g_n + kt + out + big_m
    m_p = 3 * m - 2
    t_flt = 16 * w
    t_bkg = 16 * max(c, 2 * m_p) ** 2
    t_fit = 8 * m * m * (5 + 2 * 8)
    t_psf = 8 * m_p * m_p * (5 + 2 * 8)
    per_task = max(t_flt, t_bkg, t_fit, t_psf) + (1 << 14)
    if tile_rows is None:
        tile_rows = min(64, max(1, ceil_div(h, 16)))
    t_b = ceil_div(h, tile_rows)
    t_s = max(t_b, ceil_div(w, c) * ceil_div(h, c), n_c)
    return dict(shared=shared, per_task=per_task, s_min=shared + per_task, t_s=t_s, cores=cores)


def adr06_has(row):
    with open(os.path.join(ROOT, "docs", "contracts", "ADR-06-budget-scheduler.md"), encoding="utf-8") as f:
        return row in f.read()


def grp(v):
    t = str(v)
    out = ""
    while len(t) > 3:
        out = " " + t[-3:] + out
        t = t[:-3]
    return t + out


def sec_memory():
    p = 3 * 2880 + 4000320 + 2001600 + 4000320 + 10 ** 6 * (4 + 2 + 4)
    check(p == 20010880, f"P diverso da ADR-06: {p}")
    mono = plan(1000, 1000, 0, 10000, 15, 64, 4, 4096, p)
    cfa = plan(1000, 1000, 1, 10000, 15, 64, 4, 4096, p)
    c16 = plan(1000, 1000, 0, 10000, 15, 16, 4, 4096, p)
    c16m3 = plan(1000, 1000, 0, 10000, 3, 16, 4, 4096, p)
    big = 209715200
    for name, pl in (("mono", mono), ("CFA", cfa), ("c = 16", c16), ("c = 16, m = 3", c16m3)):
        print(f"{name}: shared_s = {pl['shared']}, per_task_s = {pl['per_task']}, S_min = {pl['s_min']}")
    for value, lit in ((mono["s_min"], grp(mono["s_min"])), (cfa["s_min"], grp(cfa["s_min"]))):
        rows = [ln for ln in contract_lines() if "Fatto (V, `memory`)" in ln and lit in ln]
        check(bool(rows), f"S_min {value} non scritto come {lit} nella riga (V, memory) di C-04")
    expect = [
        f"| ea | {grp(mono['s_min'])} | — | `whole`, workers 1, `peak` {grp(mono['s_min'])}, sotto working set: sì |",
        f"| ef | {grp(cfa['s_min'])} | CFA | `whole`, workers 1, `peak` {grp(cfa['s_min'])} |",
    ]
    for name, pl, label in (("ec", mono, "—"), ("eh", c16, "`c` = 16"), ("ei", c16m3, "`c` = 16, `m` = 3")):
        workers = min(4, pl["t_s"], (big - pl["shared"]) // pl["per_task"])
        peak = pl["shared"] + workers * pl["per_task"]
        print(f"{name}: workers {workers}, peak {peak}")
        check(adr06_has(f"`peak` = `working_set` = {grp(peak)}") if name == "ec" else adr06_has(f"`peak` {grp(peak)} |"),
              f"caso {name} di ADR-06 diverso: peak {grp(peak)}")
    for row in expect:
        check(adr06_has(row), f"riga di ADR-06 assente o diversa: {row}")
    check(adr06_has(f"| ed | {grp(mono['shared'] + 2 * mono['per_task'])} |"), "caso ed di ADR-06 diverso")


SECTIONS = dict(costanti=sec_costanti, phi=sec_phi, noise=sec_noise, clamped=sec_clamped, psfbkg=sec_psfbkg, psfgrid=sec_psfgrid,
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
