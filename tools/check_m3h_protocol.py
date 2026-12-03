"""Conti e controlli del protocollo preregistrato di M3.h (docs/evidence/M3h-protocollo.md).

Uso: python3 -S tools/check_m3h_protocol.py            ricalcola ogni numero e lo controlla nel suo posto del protocollo
     python3 -S tools/check_m3h_protocol.py --print    stampa i conti senza confronto

Ricalcola: quantili normali e di χ² (gamma incompleta regolarizzata in dominio logaritmico), regioni binomiali esatte
(p = 1/2 in aritmetica intera; p irrazionale in dominio logaritmico con controllo della distanza dal livello),
mancate rilevazioni, dimensioni K, P, T, varianze V e V_0 di MC-lin in razionali esatti con Δ_max e mancata
discriminazione, parametri delle fixture (picchi, intervalli di binade, SNR, normalizzazioni del test di §8.8), seed e
costo in estrazioni. Esegue tools/m3h_conti.py come processo (numeri di C-07) e ne legge le probabilità di rifiuto.
Controlla che lo SHA-256 del protocollo scritto nel record docs/evidence/M3h-H1.md sia quello del file.
Uscita 0 se ogni valore calcolato coincide con quello scritto nella riga o nella cella che lo dichiara; altrimenti
sys.exit con la diagnosi. Nessuna misura: lo script non chiama il prodotto.
"""

import glob
import hashlib
import math
import os
import re
import subprocess
import sys
from fractions import Fraction as Fr

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROTO = "docs/evidence/M3h-protocollo.md"
RECORD = "docs/evidence/M3h-H1.md"
C06 = ("6747b6a", "docs/contracts/C-06-resampling.md", "6a5e5d19695d3e58f5f6bb3fee6be565c680ad394cfbcecfd45a069f9d0143c9")
ALPHA = Fr(1, 1000)
BETA = Fr(1, 1000)
U53 = Fr(1, 2**53)
ZMAX = Fr(12011, 1000)  # maggiorante di |z| del metodo polare: sqrt(208 ln 2) = 12.0069 < 12.011

# --- parametri dei test (protocollo) -----------------------------------------------------------------------------------
M = {"VAR08": 8, "C0705": 1, "SNR": 10, "SIG": 5, "ART": 6, "BIAS": 8}
K_VAR08 = 4000
VAR = {"B": 512, "Nst": 8192, "L0": 4608, "sL": Fr(1, 2), "sB": Fr(1), "sF": Fr(1, 2), "img": 8, "img5": 16,
       "p0": (Fr(1, 2), Fr(5, 4)), "p1": (Fr(2), Fr(3, 2)), "w": [1, 1, 2, 2, 3, 3, 4, 4], "n3": 3, "shift6": 8,
       "rel_min": Fr(1, 4), "lg_max": -6, "tau_exp": 44, "ops": (6, 7)}
VAR_ROWS = {  # scena: (ricetta, N, pesi, sorgenti con rumore)
    "R1": ("`light.bias` + `flat.none`", 3, "`mean`", "L₀, L₁, L₂ in `p0`; B in `p0`"),
    "R2": ("`light.bias` + `flat.none`", 8, "`weighted_mean`", "L₀…L₇ in `p0`; B in `p0`"),
    "R3": ("`light.bias` + `flat.bias`", 3, "`mean`", "per `p0`, poi `p1`: L₀, L₁, L₂, B, F"),
    "R4": ("`light.bias` + `flat.bias`", 8, "`weighted_mean`", "per `p0`, poi `p1`: L₀…L₇, B, F"),
    "R5": ("`light.bias` + `flat.none`, traslazioni intere", 8, "`mean`", "L₀…L₇ nei pixel `(i, 0)`; B nei pixel `(0…7, 0)`"),
    "R6": ("`light.bias` + `flat.none`, traslazioni subpixel", 8, "`mean`",
           "L₀ in `(0, 0)`; L₁…L₇ in `(0, 0)`, `(1, 0)`; B in `(0, 0)`, `(1, 0)`"),
}
C0705 = {"n": 20, "kappa": 2.5, "K": 25, "P": 4096, "W": 64, "iter": 1, "kept": 2}
SNR = {"K": 2, "P": 4096, "W": 64, "S0": 1000, "mod": 37, "delta": Fr(1, 10)}
SNR_CFG = {  # nome: (metodo, sigma per frame, pesi o None)
    "L1": ("mean", [2, 2], None),
    "L2": ("mean", [1, 1, 2, 2, 4, 4, 8, 8], None),
    "L3": ("weighted_mean", [1, 1, 2, 2, 4, 4, 8, 8], [Fr(1, s * s) for s in (1, 1, 2, 2, 4, 4, 8, 8)]),
    "L4": ("weighted_mean", [1, 1, 2, 2, 4, 4, 8, 8], [8, 7, 6, 5, 4, 3, 2, 1]),
    "L5": ("single", [4], None),
}
SNR_SPREAD_ALT = (Fr(5, 4), Fr(3, 4))
SIG = {"N": 11, "W": 128, "stars": 64, "sigma": 16, "b0": 1280, "F": 5000, "fwhm": 3.0, "r_ap": 5, "K": 500,
       "w": list(range(1, 12)), "kappa": 3, "iter": 3, "kept": 2, "g": 2, "first": 8, "spacing": 16, "grid": 8,
       "delta": Fr(1, 100), "methods": 5, "binade": (1024, 2048)}
ART = {"N": 11, "group_px": 1024, "K": 32, "m_groups": (11, 8, 5), "sigma": 1, "W": 96, "H": 32, "inval_exp": 20,
       "methods": 2}
BIAS_A = {"N": 20, "P": 4096, "K": 8, "W": 64, "kappa": 2.5, "iter": 5, "kept": 2, "g": 2, "sigma_odd": 2, "methods": 4}
BIAS_C = {"P": 10000, "delta": Fr(1, 100)}
W88 = {"N": 8, "W": 256, "grid": 5, "spacing": 40, "first": 48, "F": 20000, "b0": 1000, "rn": 4, "offset": 0,
       "fwhm": [Fr(10, 4), Fr(11, 4), Fr(12, 4), Fr(13, 4), Fr(14, 4), Fr(15, 4), Fr(16, 4), Fr(17, 4)],
       "gain": [Fr(1), Fr(3, 4), Fr(5, 4), Fr(1, 2), Fr(3, 2), Fr(1), Fr(2), Fr(7, 8)],
       "r_ap": 7, "stamp": 15, "k": 4, "delta_alt": Fr(1, 10), "vplus": Fr(11, 10), "sdfac": Fr(6, 5),
       "min_fwhm": Fr(3, 2), "nu": 5, "cell": 64, "b_max": Fr(1, 10), "nmin_noise": 80000, "fmax": 7, "edge": 8,
       "minsep": 10, "kr": 4, "rn_adu": 4, "evals_fit": 20, "nodes": 256, "ns_med": 25, "bitpix": -64, "sat": 65535,
       "mask_dil": 3, "min_valid": 64, "hfd": 6, "max_cand": 1000, "nscore_min": 3, "ns_per_s": (10, 50), "runs": 16}
SEEDS = {
    "T-M3C-VAR-08": ([202611118001 + i for i in range(6)], [202611118051 + i for i in range(6)]),
    "T-M3H-C07-05": ([202611118011], [202611118061]),
    "T-M3H-SNR-01": ([202611118021 + i for i in range(5)], [202611118071 + i for i in range(5)]),
    "T-M3H-SIG-01": ([202611118031], [202611118081]),
    "T-M3H-ART-01": ([202611118032], [202611118082]),
    "T-M3H-BIAS-01": ([202611118041 + i for i in range(6)], [202611118091 + i for i in range(6)]),
}
SEEDS_C = {"SNR-nuvole": 202611118101, "SNR-correlato": 202611118102, "SIG-PSF": 202611118103,
           "C07-05-cosmici": 202611118104, "BIAS-quality_noise": 202611118105, "BIAS-sigma_clip": 202611118106,
           "BIAS-kappa-eteroschedastico": 202611118107, "BIAS-kappa-master-comune": 202611118108,
           "BIAS-kappa-dithering": 202611118109, "BIAS-lambda": 202611118110, "BIAS-efficienza": 202611118111}
SEEDS_EB = {"T-M3H-C07-01": 202611118201, "T-M3H-C07-04": 202611118202, "T-M3H-C07-05": 202611118203,
            "T-M3H-COV-01": 202611118204, "T-M3H-BPM-01": 202611118205, "T-STK-03": 202611118206,
            "T-M3H-WGT-01": 202611118207, "T-M3H-MSR-01": 202611118208, "T-M3H-RPT-01": 202611118209,
            "T-M3H-DET-01": 202611118210}


def fail(msg):
    sys.exit("check_m3h_protocol: CONTROLLO FALLITO: " + msg)


# --- quantili e distribuzioni ------------------------------------------------------------------------------------------

def z_upper(alpha):
    """z con P(Z > z) = alpha, bisezione su erfc (errore sotto 1e-12)."""
    lo, hi = 0.0, 40.0
    a = float(alpha)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(mid / math.sqrt(2)) > a:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _log_p_series(a, x):
    term, s, n = 1.0, 1.0, 0
    while True:
        n += 1
        term *= x / (a + n)
        s += term
        if term < s * 1e-17:
            break
        if n > 10**6:
            fail("serie della gamma incompleta non convergente")
    return a * math.log(x) - x - math.lgamma(a + 1) + math.log(s)


def _log_q_cf(a, x):
    tiny = 1e-300
    b = x + 1 - a
    c, d = 1 / tiny, 1 / b
    h = d
    for i in range(1, 10**6):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            return a * math.log(x) - x - math.lgamma(a) + math.log(h)
    fail("frazione continua della gamma incompleta non convergente")


def chi2_log_cdf(nu, t):
    a, x = nu / 2, t / 2
    if x <= 0:
        return -math.inf
    if x < a + 1:
        return _log_p_series(a, x)
    return math.log1p(-math.exp(_log_q_cf(a, x)))


def chi2_log_sf(nu, t):
    a, x = nu / 2, t / 2
    if x <= 0:
        return 0.0
    if x < a + 1:
        return math.log1p(-math.exp(_log_p_series(a, x)))
    return _log_q_cf(a, x)


def chi2_quantile(nu, p, upper):
    lo, hi = 0.0, nu + 200 * math.sqrt(2 * nu) + 1000
    lp = math.log(float(p))
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        v = chi2_log_sf(nu, mid) if upper else chi2_log_cdf(nu, mid)
        if (v > lp) == upper:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def sign_region(T, m):
    """Regione [a, b] del conteggio dei segni sotto Bin(T, 1/2): code ≤ α/(2m), aritmetica intera esatta."""
    den = int(2 * m / ALPHA)
    tot = 1 << T
    c, acc = 1, 0
    for k in range(T + 1):
        if (acc + c) * den > tot:
            return k, T - k
        acc += c
        c = c * (T - k) // (k + 1)
    fail("regione binomiale non trovata")


def binom_in_exact(T, a, b, pn, pd):
    """P(a ≤ X ≤ b) con X ~ Bin(T, pn/pd), razionale esatto."""
    qn = pd - pn
    term = math.comb(T, a) * pn ** a * qn ** (T - a)
    s = 0
    for k in range(a, b + 1):
        s += term
        term = term * (T - k) * pn // ((k + 1) * qn)
    return Fr(s, pd ** T)


def log_binom_pmf(T, k, p):
    return math.lgamma(T + 1) - math.lgamma(k + 1) - math.lgamma(T - k + 1) + k * math.log(p) + (T - k) * math.log1p(-p)


def binom_region_float(T, p, tail):
    """Regione con code ≤ tail per p irrazionale; restituisce anche la distanza relativa minima dal livello."""
    mu, sd = T * p, math.sqrt(T * p * (1 - p))
    lo, hi = max(0, int(mu - 60 * sd)), min(T, int(mu + 60 * sd))
    pm = [math.exp(log_binom_pmf(T, k, p)) for k in range(lo, hi + 1)]
    acc, a, gap = 0.0, None, math.inf
    for i, x in enumerate(pm):
        if acc + x > tail:
            a = lo + i
            gap = min(gap, (tail - acc) / tail, (acc + x - tail) / tail)
            break
        acc += x
    acc, b = 0.0, None
    for i in range(len(pm) - 1, -1, -1):
        if acc + pm[i] > tail:
            b = lo + i
            gap = min(gap, (tail - acc) / tail, (acc + pm[i] - tail) / tail)
            break
        acc += pm[i]
    if a is None or b is None:
        fail("regione binomiale (p irrazionale) non trovata")
    return a, b, gap


def binom_in_float(T, p, a, b):
    return math.fsum(math.exp(log_binom_pmf(T, k, p)) for k in range(a, b + 1))


# --- conti -------------------------------------------------------------------------------------------------------------

def run_conti():
    try:
        r = subprocess.run([sys.executable, "-S", os.path.join(ROOT, "tools", "m3h_conti.py"), "--print"],
                           capture_output=True, text=True, timeout=600, cwd=ROOT)
    except (OSError, subprocess.SubprocessError) as exc:
        fail(f"tools/m3h_conti.py non eseguibile: {exc}")
    if r.returncode != 0:
        fail(f"tools/m3h_conti.py --print uscito con {r.returncode}: {r.stderr.strip()[:300]}")
    mm = re.search(r"p0\(20,2\.5\)=([0-9.e-]+) p\(2\.25\)=([0-9.e-]+) p\(2\.75\)=([0-9.e-]+) p\(2\.5·√\(19/20\)\)=([0-9.e-]+)",
                   r.stdout)
    if not mm:
        fail("tools/m3h_conti.py --print non riporta le probabilità di rifiuto")
    try:
        r2 = subprocess.run([sys.executable, "-S", os.path.join(ROOT, "tools", "m3h_conti.py")],
                            capture_output=True, text=True, timeout=600, cwd=ROOT)
    except (OSError, subprocess.SubprocessError) as exc:
        fail(f"tools/m3h_conti.py non eseguibile: {exc}")
    if r2.returncode != 0:
        fail(f"tools/m3h_conti.py (controllo di C-07) uscito con {r2.returncode}: {r2.stderr.strip()[:300]}")
    return {"p0": float(mm.group(1)), "lo": float(mm.group(2)), "hi": float(mm.group(3)), "div": float(mm.group(4))}


def phi_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def pbar(dx, dy, fwhm):
    s = float(fwhm) / (2 * math.sqrt(2 * math.log(2)))
    return ((phi_cdf((dx + 0.5) / s) - phi_cdf((dx - 0.5) / s)) * (phi_cdf((dy + 0.5) / s) - phi_cdf((dy - 0.5) / s)))


def disk(r):
    return [(dx, dy) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dx * dx + dy * dy <= r * r]


def var08():
    """Scene R1…R5 di T-M3C-VAR-08: V, V_0 (frame indipendenti o Cauchy–Schwarz), Δ_max, mancata discriminazione."""
    K = K_VAR08
    m = M["VAR08"]
    qlo = chi2_quantile(K - 1, ALPHA / (2 * m), False)
    qhi = chi2_quantile(K - 1, ALPHA / (2 * m), True)
    sL, sB, sF = VAR["sL"], VAR["sB"], VAR["sF"]
    bst0, nst0, l0 = VAR["B"], VAR["Nst"], VAR["L0"]
    out = {}

    def flat_none(name, w):
        W = sum(w)
        a = [Fr(x) / W for x in w]
        s2 = sum(x * x for x in a)
        V = s2 * sL**2 + sB**2
        V0 = s2 * (sL**2 + sB**2)
        dd = sum(x * U53 * (l0 + ZMAX * sL) for x in a) + U53 * (bst0 + ZMAX * sB)
        out[name] = (V, V0, dd, Fr(l0 - bst0), "ind")

    def flat(name, w, rho, Q, nst=nst0, bst=bst0):
        W = sum(w)
        a = [Fr(x) / W for x in w]
        s2 = sum(x * x for x in a)
        V = (s2 * sL**2 + sB**2 * (rho - 1)**2 + sF**2 * rho**2) / Q**2
        V0 = s2 * (sL**2 + sB**2 * (rho - 1)**2 + sF**2 * rho**2) / Q**2
        ust, dst, cst = rho * nst * Q, nst * Q, rho * nst
        A = ZMAX * (sL + sB) / ust
        D = ZMAX * (sF + sB) / dst
        rem = cst * (A * D + (1 + A) * D * D / (1 - D))
        rr = (U53 * (bst + ust + ZMAX * sL) + abs(rho - 1) * U53 * (bst + ZMAX * sB) + rho * U53 * (bst + dst + ZMAX * sF)) / Q
        out[name] = (V, V0, rem + rr, cst, "ind")

    w3, w8 = [1] * VAR["n3"], VAR["w"]
    flat_none("R1", w3)
    flat_none("R2", w8)
    flat("R3 p0", w3, *VAR["p0"])
    flat("R3 p1", w3, *VAR["p1"])
    flat("R4 p0", w8, *VAR["p0"])
    flat("R4 p1", w8, *VAR["p1"])
    a8 = [Fr(1, len(w8))] * len(w8)
    v5 = sum(x * x for x in a8) * (sL**2 + sB**2)
    vcs = (sum(x for x in a8) * 1) ** 2 * (sL**2 + sB**2)
    dd5 = sum(x * U53 * (l0 + ZMAX * sL) for x in a8) + sum(x * U53 * (bst0 + ZMAX * sB) for x in a8)
    out["R5"] = (v5, vcs, dd5, Fr(l0 - bst0), "cs")
    # R6: righe bilineari di C-06 §8.1 con la traslazione (i/8, 0): tap (0, 0) con 1 − i/8 e (1, 0) con i/8.
    d6 = VAR["shift6"]
    r6 = [[1 - Fr(i, d6), Fr(i, d6)] for i in range(len(w8))]
    a6 = [Fr(1, len(w8))] * len(w8)
    sl6 = sum(x * x * sum(r * r for r in row) for x, row in zip(a6, r6))
    col6 = [sum(x * row[t] for x, row in zip(a6, r6)) for t in range(2)]
    v6 = sl6 * sL**2 + sB**2 * sum(c * c for c in col6)
    v06 = sl6 * (sL**2 + sB**2)
    dd6 = sum(x * sum(row) for x, row in zip(a6, r6)) * U53 * (l0 + ZMAX * sL) + sum(abs(c) for c in col6) * U53 * (bst0 + ZMAX * sB)
    out["R6"] = (v6, v06, dd6, Fr(l0 - bst0), "ind")
    draws6 = sum(1 for row in r6 for r in row if r != 0) + len(col6)
    rows = {}
    for name, (V, V0, dd, cst, model) in out.items():
        tau = Fr(1, 2 ** VAR["tau_exp"]) * cst
        dmax = math.sqrt(K / (K - 1)) * float(dd + tau)
        sv0 = math.sqrt(V0)
        tlo = (K - 1) * max(0.0, sv0 * math.sqrt(qlo / (K - 1)) - 2 * dmax) ** 2 / float(V)
        thi = (K - 1) * (sv0 * math.sqrt(qhi / (K - 1)) + 2 * dmax) ** 2 / float(V)
        lm = chi2_log_sf(K - 1, tlo) if V0 > V else chi2_log_cdf(K - 1, thi)
        rel = V0 / V - 1
        if abs(rel) < VAR["rel_min"] or lm / math.log(10) > VAR["lg_max"]:
            fail(f"VAR-08 {name}: potenza non verificata (V_0/V − 1 = {rel}, log10 = {lm / math.log(10):.1f})")
        rows[name] = {"V": V, "V0": V0, "rel": rel, "dmax": dmax / math.sqrt(V), "log10": lm / math.log(10), "model": model}
    n3, n8 = VAR["n3"], len(w8)
    draws = {"R1": n3 + 1, "R2": n8 + 1, "R3": 2 * (n3 + 2), "R4": 2 * (n8 + 2), "R5": 2 * n8, "R6": draws6}
    canc = max(Fr(l0 + bst0, l0 - bst0), *(Fr(2 * bst0 + r * nst0 * q, r * nst0 * q) for r, q in (VAR["p0"], VAR["p1"])))
    return {"qlo": qlo, "qhi": qhi, "rows": rows, "draws": draws, "z": z_upper(ALPHA / (2 * m)), "canc": canc}


def c0705(pr):
    T = C0705["K"] * C0705["P"]
    tail = float(ALPHA / 2)
    a, b, gap = binom_region_float(T, pr["p0"], tail)
    if gap < 1e-6:
        fail("C07-05: le code della regione sono troppo vicine al livello per un calcolo in virgola mobile")
    miss = {k: binom_in_float(T, pr[k], a, b) for k in ("lo", "hi", "div")}
    if max(miss.values()) > float(BETA):
        fail(f"C07-05: potenza non raggiunta con T = {T}: {miss}")
    return {"T": T, "a": a, "b": b, "miss": miss, "gap": gap, "draws": T * C0705["n"]}


def sign_test(T, m):
    a, b = sign_region(T, m)
    miss = max(binom_in_exact(T, a, b, 13, 25), binom_in_exact(T, a, b, 12, 25))
    if miss > BETA:
        fail(f"test del segno con T = {T}, m = {m}: mancata rilevazione {float(miss):.3g} > β")
    return {"T": T, "a": a, "b": b, "miss": float(miss)}


def snr():
    m = M["SNR"]
    z = z_upper(ALPHA / (2 * m))
    kp_min = math.ceil(((z + z_upper(BETA)) / float(SNR["delta"])) ** 2)
    kp = SNR["K"] * SNR["P"]
    smax_scene = SNR["S0"] + SNR["mod"] - 1
    if kp < kp_min:
        fail("SNR-01: K·P sotto il minimo della potenza")
    nu = kp - 1
    qlo = chi2_quantile(nu, ALPHA / (2 * m), False)
    qhi = chi2_quantile(nu, ALPHA / (2 * m), True)
    rows = {}
    for name, (meth, sig, w) in SNR_CFG.items():
        n = len(sig)
        ww = [Fr(1)] * n if w is None else [Fr(x) for x in w]
        W = sum(ww)
        V = sum(x * x * s * s for x, s in zip(ww, sig)) / (W * W)
        smax = max(sig)
        dmax = math.sqrt(kp / (kp - 1)) * float(U53 * (smax_scene + ZMAX * smax) * 2 + Fr(1, 2 ** VAR["tau_exp"]) * smax_scene)
        logs, logs0 = [], []
        for alt in SNR_SPREAD_ALT:
            for dd, dest in ((dmax, logs), (0.0, logs0)):
                lo_b = max(0.0, math.sqrt(float(V) * qlo / nu) - 2 * dd)
                hi_b = math.sqrt(float(V) * qhi / nu) + 2 * dd
                va = float(V * alt)
                lm = chi2_log_cdf(nu, nu * hi_b**2 / va) if alt > 1 else chi2_log_sf(nu, nu * lo_b**2 / va)
                dest.append(lm / math.log(10))
        if [f"{x:.1f}" for x in logs] != [f"{x:.1f}" for x in logs0]:
            fail(f"SNR-01 {name}: con Δ_max le mancate rilevazioni cambiano alla prima cifra decimale")
        if max(logs) > -3:
            fail(f"SNR-01 {name}: potenza della dispersione non raggiunta")
        rows[name] = {"V": V, "log": logs, "draws": kp * n, "dmax": dmax / math.sqrt(float(V))}
    dmax_rel = max(r["dmax"] for r in rows.values())
    return {"z": z, "kp_min": kp_min, "kp": kp, "nu": nu, "qlo": qlo, "qhi": qhi, "rows": rows, "dmax_rel": dmax_rel,
            "smax_scene": smax_scene}


def sig():
    m = M["SIG"]
    z = z_upper(ALPHA / (2 * m))
    zb = z_upper(BETA)
    peak = SIG["F"] * pbar(0, 0, SIG["fwhm"])
    centers = [8 + 16 * i for i in range(8)]
    smax, smin = -1.0, 1e30
    for y in range(SIG["W"]):
        for x in range(SIG["W"]):
            v = SIG["b0"] + sum(SIG["F"] * pbar(x - cx, y - cy, SIG["fwhm"]) for cx in centers for cy in centers
                                if abs(x - cx) <= 8 and abs(y - cy) <= 8)
            smax, smin = max(smax, v), min(smin, v)
    lo_ok = 1024 + float(ZMAX) * SIG["sigma"]
    hi_ok = 2048 - float(ZMAX) * SIG["sigma"]
    if not (smin >= lo_ok and smax <= hi_ok):
        fail("SIG-01: la scena non sta nella binade [1024, 2048) col margine 12.011·σ")
    nA = len(disk(SIG["r_ap"]))
    rows = {}
    for name, w in (("mean", [1] * SIG["N"]), ("weighted_mean", SIG["w"])):
        W = sum(w)
        s2 = Fr(sum(x * x for x in w), W * W)
        VX = nA * SIG["sigma"] ** 2 * s2
        sd = math.sqrt(VX)
        tneed = math.ceil(((z + zb) * sd / (0.01 * SIG["F"])) ** 2)
        rows[name] = {"VX": VX, "sd": sd, "ratio": 0.01 * SIG["F"] / sd, "Tneed": tneed}
    T = SIG["K"] * SIG["stars"]
    st = sign_test(T, m)
    if any(r["Tneed"] > T for r in rows.values()):
        fail("SIG-01: T insufficiente per i test normali")
    return {"z": z, "peak": peak, "smax": smax, "smin": smin, "lo_ok": lo_ok, "hi_ok": hi_ok, "nA": nA, "rows": rows,
            "sign": st, "draws": SIG["K"] * SIG["N"] * SIG["W"] ** 2}


def art():
    m = M["ART"]
    z = z_upper(ALPHA / (2 * m))
    kp_min = math.ceil(((z + z_upper(BETA)) / 0.1) ** 2)
    T = ART["K"] * ART["group_px"]
    if T < kp_min:
        fail("ART-01: K·P sotto il minimo dei test normali")
    st = sign_test(T, m)
    draws = ART["K"] * ART["group_px"] * sum(ART["m_groups"])
    return {"z": z, "kp_min": kp_min, "T": T, "sign": st, "draws": draws}


def bias():
    m = M["BIAS"]
    z = z_upper(ALPHA / (2 * m))
    zb = z_upper(BETA)
    T = BIAS_A["K"] * BIAS_A["P"]
    st = sign_test(T, m)
    kc = math.ceil(((z + zb) / (math.sqrt(BIAS_C["P"]) * float(BIAS_C["delta"]))) ** 2)
    k = W88["k"]
    kw = math.ceil(((z * math.sqrt(float(W88["vplus"])) + zb * float(W88["sdfac"])) / (math.sqrt(k) * float(W88["delta_alt"]))) ** 2)
    # Stima diretta del bias per stella: sd ≈ sqrt(media di V⁺_k / (k·K)) con (P1); soglia b_max e bias rilevato.
    sd_b = math.sqrt(float(W88["vplus"]) / (k * kw))
    b_det = float(W88["b_max"]) + (z + zb) * sd_b
    # Mediana inferiore con N = 20 (C-07 §9.2): P(x_(10) > 0) = P(Bin(20, 1/2) ≤ 9).
    low_med = Fr(1, 2) - Fr(sum(math.comb(20, j) for j in range(10)), 2**20)
    return {"z": z, "sign": st, "Kc": kc, "Kw": kw, "draws_a": T * BIAS_A["N"], "sd_b": sd_b, "b_det": b_det,
            "low_med": float(low_med), "mse": float(W88["delta_alt"] ** 2) * 100}


def w88():
    ap = disk(W88["r_ap"])
    rn2 = W88["rn"] ** 2
    e0 = [(rn2 + Fr(W88["b0"]) / g) * f * f for g, f in zip(W88["gain"], W88["fwhm"])]
    inv = [1 / e for e in e0]
    a0 = [x / sum(inv) for x in inv]
    ve, snr_f, peaks = [], [], []
    for g, f in zip(W88["gain"], W88["fwhm"]):
        frac = sum(pbar(dx, dy, f) for dx, dy in ap)
        v = sum(rn2 + (W88["b0"] + W88["F"] * pbar(dx, dy, f)) / float(g) for dx, dy in ap)
        ve.append(v)
        snr_f.append(W88["F"] * frac / math.sqrt(v))
        peaks.append(W88["F"] * pbar(0, 0, f))
    s = math.sqrt(sum(float(a) ** 2 * v for a, v in zip(a0, ve)))
    half = (W88["stamp"] - 1) // 2
    if W88["r_ap"] > half:
        fail("§8.8: l'apertura non sta nello stampo")
    centers = [W88["first"] + W88["spacing"] * i for i in range(W88["grid"])]
    if centers[-1] + half + 8 >= W88["W"] or centers[0] - half - 8 < 0 or W88["spacing"] <= 2 * half + 1:
        fail("§8.8: stampi fuori dall'immagine o sovrapposti")
    draws = W88["N"] * W88["W"] ** 2
    # Stime della parte non verificata di H-LOC (§9.4 del protocollo).
    n_r = W88["k"] * W88["stamp"] ** 2
    n_cell = W88["cell"] ** 2
    r_k = 4
    c_k = 2 * r_k + 1
    db = math.sqrt(math.pi / 2) * math.sqrt(2 * n_r) / n_cell
    dz = c_k * db
    phi5 = math.exp(-W88["nu"] ** 2 / 2) / math.sqrt(2 * math.pi)
    flips = W88["W"] ** 2 * phi5 * dz
    n_iv = W88["k"] * (W88["stamp"] + 2 * r_k) ** 2
    q5 = 0.5 * math.erfc(W88["nu"] / math.sqrt(2))
    new_iv = n_iv * q5
    rbar = expected_rbar(a0, ve, s)
    return {"rbar": rbar, "hloc_sum": (flips + new_iv) / W88["k"], "draws_cf": W88["N"] * n_r,
            "nA": len(ap), "a0": [float(x) for x in a0], "a0min": float(min(a0)), "a0max": float(max(a0)),
            "ratio": float(max(a0) / min(a0)), "snr": snr_f, "peaks": peaks,
            "snr_min": min(snr_f), "snr_max": max(snr_f), "s": s, "peak_max": max(peaks), "draws": draws,
            "ns": W88["grid"] ** 2, "fmax": half, "n_r": n_r, "db": db, "dz": dz, "flips": flips,
            "flips_rel": flips / W88["k"], "n_iv": n_iv, "new_iv": new_iv, "new_iv_rel": new_iv / W88["k"],
            "zbound": math.sqrt(208 * math.log(2))}


def order_stat_mean(r, n):
    """E[Z_(r:n)] di n normali standard, per integrazione di Simpson su [−9, 9]."""
    c = math.lgamma(n + 1) - math.lgamma(r) - math.lgamma(n - r + 1)
    steps, lo, hi = 3600, -9.0, 9.0
    h = (hi - lo) / steps
    acc = 0.0
    for i in range(steps + 1):
        z = lo + i * h
        cdf = phi_cdf(z)
        if cdf <= 0.0 or cdf >= 1.0:
            continue
        f = z * math.exp(c + (r - 1) * math.log(cdf) + (n - r) * math.log1p(-cdf) - z * z / 2) / math.sqrt(2 * math.pi)
        acc += f * (1 if i in (0, steps) else (4 if i % 2 else 2))
    return acc * h / 3


def solve(a, b):
    """Soluzione di a·x = b con eliminazione di Gauss a pivot parziale (matrici piccole, float)."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda i: abs(m[i][col]))
        if m[piv][col] == 0.0:
            fail("matrice di Fisher singolare")
        m[col], m[piv] = m[piv], m[col]
        for i in range(n):
            if i != col:
                fct = m[i][col] / m[col][col]
                m[i] = [x - fct * y for x, y in zip(m[i], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]


def expected_rbar(a0, ve, s_j):
    """Stima del valore atteso di R̄/k (§9.6): precisione della FWHM dalla matrice di Fisher del profilo gaussiano
    circolare integrato (x₀, y₀, F, b, FWHM liberi) sullo stampo, estremi della mediana delle FWHM ai valori attesi
    delle statistiche d'ordine, estremi della mediana del piano dalla distribuzione della scena fuori da R col rumore."""
    half = (W88["stamp"] - 1) // 2
    rn2 = W88["rn"] ** 2
    ns, k = W88["ns_med"], W88["k"]
    mid = (ns + 1) // 2
    z_lo, z_hi = order_stat_mean(mid - k, ns - k), order_stat_mean(mid, ns - k)
    n_tot = W88["W"] ** 2
    n_out = n_tot - k * W88["stamp"] ** 2
    p_lo, p_hi = (n_tot / 2 + 0.5 - k * W88["stamp"] ** 2) / n_out, (n_tot / 2 + 0.5) / n_out
    win = 10
    e_lo, e_hi = [], []
    for g, f in zip(W88["gain"], W88["fwhm"]):
        g, f = float(g), float(f)
        rows = []
        for dy in range(-half, half + 1):
            for dx in range(-half, half + 1):
                mu = W88["b0"] + W88["F"] * pbar(dx, dy, f)
                h = 1e-5
                jx = W88["F"] * (pbar(dx - h, dy, f) - pbar(dx + h, dy, f)) / (2 * h)
                jy = W88["F"] * (pbar(dx, dy - h, f) - pbar(dx, dy + h, f)) / (2 * h)
                jf = W88["F"] * (pbar(dx, dy, f + h) - pbar(dx, dy, f - h)) / (2 * h)
                rows.append(([jx, jy, pbar(dx, dy, f), 1.0, jf], rn2 + mu / g))
        fis = [[sum(j[a] * j[b] / v for j, v in rows) for b in range(5)] for a in range(5)]
        sd_f = math.sqrt(solve(fis, [0.0, 0.0, 0.0, 0.0, 1.0])[4])
        r_lo, r_hi = f + sd_f * z_lo, f + sd_f * z_hi
        # Scena fuori da R: fondo, 21 stelle con la finestra ±win, ali delle stelle designate fuori dal quadrato.
        comp = []
        n_star_px = 0
        for dy in range(-win, win + 1):
            for dx in range(-win, win + 1):
                sc = W88["b0"] + W88["F"] * pbar(dx, dy, f)
                comp.append((ns - k, sc))
                n_star_px += ns - k
                if max(abs(dx), abs(dy)) > half:
                    comp.append((k, sc))
                    n_star_px += k
        comp.append((n_out - n_star_px, float(W88["b0"])))

        def cdf(x):
            return sum(w * phi_cdf((x - sc) / math.sqrt(rn2 + sc / g)) for w, sc in comp) / n_out

        def quant(p):
            lo, hi = W88["b0"] - 400.0, W88["b0"] + 400.0
            for _ in range(80):
                mid_x = 0.5 * (lo + hi)
                if cdf(mid_x) < p:
                    lo = mid_x
                else:
                    hi = mid_x
            return 0.5 * (lo + hi)

        med_lo, med_hi = rn2 + quant(p_lo) / g, rn2 + quant(p_hi) / g
        e_lo.append(med_lo * r_lo * r_lo)
        e_hi.append(med_hi * r_hi * r_hi)

    def weight(i, e):
        return (1 / e[i]) / sum(1 / x for x in e)

    n = W88["N"]
    tot = 0.0
    for i in range(n):
        lo_i = [e_lo[l] if l == i else e_hi[l] for l in range(n)]
        hi_i = [e_hi[l] if l == i else e_lo[l] for l in range(n)]
        d_i = weight(i, lo_i) - weight(i, hi_i) + 2 * (2 * n + 8) * 2.0**-53
        tot += d_i * math.sqrt(2 * ve[i] / math.pi) / s_j
    return tot


def compute():
    pr = run_conti()
    zs = {m: z_upper(ALPHA / (2 * m)) for m in sorted(set(M.values()))}
    return {"pr": pr, "z": zs, "zb": z_upper(BETA), "var08": var08(), "c0705": c0705(pr), "snr": snr(), "sig": sig(),
            "art": art(), "bias": bias(), "w88": w88()}


def report(c):
    v = c["var08"]
    lines = ["z_(1-α/(2m)): " + ", ".join(f"m={m}: {z:.4f}" for m, z in c["z"].items()) + f"; z_(1-β) = {c['zb']:.4f}"]
    lines.append(f"VAR-08: q_lo = {v['qlo']:.4f}, q_hi = {v['qhi']:.4f}")
    for name, r in v["rows"].items():
        lines.append(f"  {name}: V = {r['V']}, V_0 = {r['V0']}, V_0/V − 1 = {r['rel']}, Δ_max/√V = {r['dmax']:.3g},"
                     f" log10 mancata = {r['log10']:.1f}")
    cc = c["c0705"]
    lines.append(f"C07-05: T = {cc['T']}, [a, b] = [{cc['a']}, {cc['b']}], mancate = "
                 + ", ".join(f"{k}: {x:.3g}" for k, x in cc["miss"].items()) + f", distanza dal livello {cc['gap']:.2g}")
    s = c["snr"]
    lines.append(f"SNR-01: z = {s['z']:.4f}, K·P minimo {s['kp_min']}, K·P = {s['kp']}, ν = {s['nu']},"
                 f" q_lo = {s['qlo']:.4f}, q_hi = {s['qhi']:.4f}")
    for name, r in s["rows"].items():
        lines.append(f"  {name}: V = {r['V']}, log10 mancata (1.25 V, 0.75 V) = {r['log'][0]:.1f}, {r['log'][1]:.1f}")
    g = c["sig"]
    lines.append(f"SIG-01: picco {g['peak']:.3f}, scena in [{g['smin']:.3f}, {g['smax']:.3f}] ⊂ [{g['lo_ok']:.3f},"
                 f" {g['hi_ok']:.3f}], n_A = {g['nA']}, segno {g['sign']}")
    for name, r in g["rows"].items():
        lines.append(f"  {name}: V_X = {r['VX']}, sd = {r['sd']:.3f}, δ/sd = {r['ratio']:.4f}, T minimo {r['Tneed']}")
    a = c["art"]
    lines.append(f"ART-01: z = {a['z']:.4f}, K·P minimo {a['kp_min']}, T = {a['T']}, segno {a['sign']}")
    b = c["bias"]
    lines.append(f"BIAS-01: z = {b['z']:.4f}, segno {b['sign']}, K controllo = {b['Kc']}, K §8.8 = {b['Kw']},"
                 f" sd della stima diretta {b['sd_b']:.4f}, bias rilevato {b['b_det']:.3f}, mediana inferiore {b['low_med']:.4f}")
    w = c["w88"]
    lines.append(f"§8.8: n_A = {w['nA']}, a0 in [{w['a0min']:.4f}, {w['a0max']:.4f}] (rapporto {w['ratio']:.3f}),"
                 f" SNR per frame [{w['snr_min']:.1f}, {w['snr_max']:.1f}], s_j = {w['s']:.2f}, picco max {w['peak_max']:.0f},"
                 f" R̄/k atteso {w['rbar']:.4f} (al più {w['rbar'] * (1 + w['hloc_sum']):.4f} con H-LOC stimata),"
                 f" somma delle stime di H-LOC {w['hloc_sum']:.4g}")
    lines.append(f"SNR-01: max Δ_max/√V = {s['dmax_rel']:.3g}")
    return lines


def main(argv):
    if argv not in ([], ["--print"]):
        sys.exit("uso: python3 -S tools/check_m3h_protocol.py [--print]")
    c = compute()
    for ln in report(c):
        print(ln)
    if argv == ["--print"]:
        return 0
    errors = check_all(c)
    if errors:
        sys.exit("check_m3h_protocol: CONTROLLO FALLITO:\n" + "\n".join("- " + e for e in errors))
    print("check_m3h_protocol: tutti i valori coincidono")
    return 0


# --- controlli del documento --------------------------------------------------------------------------------------------

SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, digits):
    """6.3478e-3 -> «6.3478·10⁻³» con `digits` cifre significative (punto decimale, come i protocolli)."""
    x = float(x)
    e = math.floor(math.log10(abs(x)))
    mant = x / 10 ** e
    if round(mant, digits - 1) >= 10:
        mant /= 10
        e += 1
    return f"{mant:.{digits - 1}f}" + "·10" + str(e).translate(SUP)


def sci_log(lg10, digits):
    """Come sci, partendo dal logaritmo decimale (per probabilità sotto il minimo del double)."""
    e = math.floor(lg10)
    mant = 10 ** (lg10 - e)
    if round(mant, digits - 1) >= 10:
        mant /= 10
        e += 1
    return f"{mant:.{digits - 1}f}" + "·10" + str(e).translate(SUP)


def frac(f):
    f = Fr(f)
    s = str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
    return s.replace("-", "−")


def neg(s):
    return s.replace("-", "−")


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        fail(f"impossibile leggere {rel}: {exc}")


def unique_line(errors, text, prefix):
    hits = [ln for ln in text.splitlines() if ln.startswith(prefix)]
    if len(hits) != 1:
        errors.append(f"la riga che inizia con «{prefix}» compare {len(hits)} volte invece di 1")
        return ""
    return hits[0]


CONSUMED = {}  # riga del protocollo -> sottostringhe controllate (per il censimento)


def need(errors, line, needles, where):
    for nd in needles:
        if nd not in line:
            errors.append(f"{where}: «{nd}» assente")
        else:
            CONSUMED.setdefault(line, []).append(nd)


def rows_once(errors, text, rows, where):
    lines = text.splitlines()
    for r in rows:
        n = lines.count(r)
        if n != 1:
            errors.append(f"{where}: la riga «{r}» compare {n} volte invece di 1")
        else:
            CONSUMED.setdefault(r, []).append(r)


def prefixed(errors, lines, pref, where):
    """La riga che inizia con pref, unica; il prefisso conta come controllato."""
    hit = [x for x in lines if x.startswith(pref)]
    if len(hit) != 1:
        errors.append(f"{where}: riga «{pref}…» assente o ripetuta")
        return ""
    CONSUMED.setdefault(hit[0], []).append(pref)
    return hit[0]


# Riferimenti che contengono cifre ma non sono numeri del protocollo: sezioni, contratti, test, unità, punti, percorsi,
# hash e seed (i seed hanno controlli propri).
REF_PATTERNS = [
    r"§(?:[a-z]\.)?\d+(?:\.\d+)*",
    r"\b(?:[A-Z][A-Za-z0-9]*-)+[A-Za-z0-9]+(?:\.[a-z0-9]+)*\b",
    r"\bM3(?:\.[a-z]+|[a-z]+)?\b",
    r"\b[A-Za-z]+[0-9]+[a-z]*\b",
    r"[\w./-]*\.(?:md|py|hpp|cpp|tsv|json|sh)\b",
    r"`[0-9a-f]{7,64}`",
    r"20261111\d{4}|2026111180xx…2026111186xx|2026111185xx|2026111186xx",
    r"punt[oi] \d+(?: (?:\([a-z]\)|[a-z](?=[,;.)]|$)))?(?:(?:, | e )\d+(?: (?:\([a-z]\)|[a-z](?=[,;.)]|$)))?(?:, \([a-z]\))?)*",
    r"^#+ \d+(?:\.\d+)*\.?",
    r"^\d+\. ",
    r"mt19937_64|binary64",
]
NUM_TOKEN = r"\d+(?:\.\d+)?(?:·10⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?(?:⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?|⁻[⁰¹²³⁴⁵⁶⁷⁸⁹]+"
SMALL = {"0", "1", "2"}


def census(errors, text):
    """Ogni numero di ogni riga è coperto da un controllo o è un riferimento; 0, 1, 2 da soli sono costanti di formula."""
    for no, line in enumerate(text.splitlines(), 1):
        res = line
        for nd in sorted(CONSUMED.get(line, []), key=len, reverse=True):
            res = res.replace(nd, " ")
        for pat in REF_PATTERNS:
            res = re.sub(pat, " ", res)
        left = [t for t in re.findall(NUM_TOKEN, res) if t not in SMALL]
        if left:
            errors.append(f"censimento, riga {no}: numeri non controllati {left[:12]}")


def seed_range(seeds):
    return str(seeds[0]) if len(seeds) == 1 else f"{seeds[0]}…{seeds[-1]}"


def pw2(e):
    return "2" + str(e).translate(SUP)


def p10(e):
    return "10" + str(e).translate(SUP)


def check_prose(errors, text, c):
    """Parametri delle fixture e costanti delle derivazioni scritti in prosa, ciascuno sulla riga che lo dichiara."""
    lines = text.splitlines()
    b, w, s, v, g, a, cc = c["bias"], c["w88"], c["snr"], c["var08"], c["sig"], c["art"], c["c0705"]
    zb = c["zb"]
    zmax = f"{float(ZMAX):.3f}"
    al = f"`α = {p10(-3)}`"
    if ALPHA != Fr(1, 1000) or BETA != Fr(1, 1000):
        errors.append("α o β diversi da 10⁻³")
    e53 = -int(math.log2(U53.denominator))

    def at(prefix, needles, where):
        need(errors, unique_line(errors, text, prefix), needles, where)

    # §1.
    at("**Livello.**", [al], "§1, livello")
    at("Mancata rilevazione dichiarata di ogni test con potenza", [f"`β = {p10(-3)}`"], "§1, β")
    at("**Generatore.**", [f"`U = (w >> {64 + e53})·{pw2(e53)}`", "il 10000° valore", f"multipli di {pw2(e53 + 1)}",
                           f"`s ≥ {pw2(2 * (e53 + 1))}`", f"sqrt({-4 * (e53 + 1)} ln 2)", zmax], "§1, generatore")
    at("**Margini deterministici `τ_k`.**", [f"`u = {pw2(e53)}`", f"`(u + {pw2(-60)})|·|`"], "§1, margini")
    at("**Quantili e regioni.**", [f"≥ {p10(-6)}", f"di più di {p10(-4)}"], "§1, quantili")
    at("**Stop stocastici del percorso.**", [f"`|z| ≤ {zmax}`", f"un light {W88['W']} × {W88['W']} ha al più {W88['W'] ** 2} pixel usati",
                                            f"`N_NOISE_MIN = {W88['nmin_noise']}`", f"meno di {W88['nscore_min']} stelle",
                                            f"sulle {W88['grid'] ** 2} stelle"], "§1, stop")
    if W88["W"] ** 2 >= W88["nmin_noise"]:
        errors.append("§1: G-NOISE-L sarebbe valutabile sul light del test di §8.8")
    at("Seed di T-M3H-BIAS-01, nell'ordine", [f"blocchi di {len(str(SEEDS['T-M3H-BIAS-01'][0][0]))} cifre"], "§2")
    # §3.
    at("**Criteri.** (A), (B), (C) di ADR-17.b", [f"`K = {K_VAR08}`", f"`m = {M['VAR08']}`"], "§3")
    nst, bst, l0 = VAR["Nst"], VAR["B"], VAR["L0"]
    (r0, q0), (r1, q1) = VAR["p0"], VAR["p1"]
    at("Comune: immagini mono f64 in memoria", [
        f"`σ_L = {frac(VAR['sL'])}`", f"`σ_B = {frac(VAR['sB'])}`", f"`σ_F = {frac(VAR['sF'])}`",
        f"`B* = {bst}`, `N* = {nst}` ADU", f"immagini {VAR['img']} × {VAR['img']}", f"`F* = L* = {bst} + {nst}`",
        f"`F* = {bst} + N*·Q*`", f"`L* = {bst} + ρ·N*·Q*`", f"`ρ = {frac(r0)}`, `Q* = {frac(q0)}`", f"`ρ = {frac(r1)}`, `Q* = {frac(q1)}`",
        f"`L* = {l0}` in `p0`, `C* = {l0 - bst}`", f"{VAR['img'] ** 2 - 2} pixel su {VAR['img'] ** 2}",
        f"pesi ({', '.join(str(x) for x in VAR['w'])})", f"light e master {VAR['img5']} × {VAR['img']}",
        f"`i = 0…{len(VAR['w']) - 1}`", f"`(0…{len(VAR['w']) - 1}, 0)`", f"traslato di `(i/{VAR['shift6']}, 0)`, immagini {VAR['img']} × {VAR['img']}",
        f"dei light 1…{len(VAR['w']) - 1}", f"con `L* = {l0}` e `B* = {bst}` in quei pixel", f"la posizione di `p0` è `i/{VAR['shift6']}`",
        f"`f = i/{VAR['shift6']}`, pesi `1 − i/{VAR['shift6']}`", f"e `i/{VAR['shift6']}` su `(1, 0)`"], "§3.1")
    vrow = []
    for sc, (rec, n, wts, src) in VAR_ROWS.items():
        vrow.append(f"| {sc} | {rec} | {n}, {wts} | {src} | {v['draws'][sc]} |")
    rows_once(errors, text, vrow, "§3.1, scene")
    if VAR_ROWS["R1"][1] != VAR["n3"] or VAR_ROWS["R2"][1] != len(VAR["w"]):
        errors.append("§3.1: N delle scene diverso da quello dei conti")
    canc = v["canc"]
    at("**`Δ_max`.**", [zmax, f"`τ_max ≤ {pw2(-VAR['tau_exp'])}·|C*|`", f"`{VAR['ops'][0]}N + {VAR['ops'][1]}` operazioni",
                        f"≤ {float(canc):g})", f"χ²_{K_VAR08 - 1}", f"`t_lo = {K_VAR08 - 1}·max(0, sqrt(V_0 q_lo/{K_VAR08 - 1})",
                        f"`t_hi = {K_VAR08 - 1}·(sqrt(V_0 q_hi/{K_VAR08 - 1})",
                        # Formule con le costanti 0, 1, 2 che il censimento non conta.
                        "`Δ ≤ Δ_max = sqrt(K/(K − 1))·(D_det + τ_max)`", "`sd_K(y) ≤ sqrt(K/(K − 1))·max_k |y_k|`",
                        "− 2Δ_max)²/V`", "+ 2Δ_max)²/V`"], "§3.2")
    at("**Regola di potenza.**", [f"`|V_0/V − 1| ≥ {float(VAR['rel_min']):g}`", f"≤ {p10(VAR['lg_max'])} (tabella)"], "§3.2")
    # §4.
    at("**Grandezza e ipotesi.** Tasso dei rifiuti", [f"`clip_max_iter = {C0705['iter']}`", f"`clip_min_kept = {C0705['kept']}`",
                                                      f"`min_samples_per_pixel = {C0705['n']}`", f"{C0705['W']} × {C0705['W']}"], "§4")
    if C0705["W"] ** 2 != C0705["P"]:
        errors.append("§4: P diverso dall'area dell'immagine")
    # §5.
    at("**Grandezza e ipotesi.** SNR e bias", [f"{SNR['W']} × {SNR['W']}", f"`S(p) = {SNR['S0']} + (p mod {SNR['mod']})`",
                                               f"`p = x + {SNR['W']}y`", f"`K = {SNR['K']}`, `P = {SNR['P']}`"], "§5")
    at("- **bias**:", [f"`δ = {float(SNR['delta']):g}·√V`", f"/{float(SNR['delta']):g})²`"], "§5")
    at("**Dimensioni di SNR-01.**", [f"(2u·({s['smax_scene']} + {zmax}·max σ_i) + {pw2(-VAR['tau_exp'])}·{s['smax_scene']})",
                                     f"scena ≤ {s['smax_scene']} ADU", f"`Δ_max/√V ≤ {sci(s['dmax_rel'], 3)}`"], "§5")
    rows_once(errors, text, [f"| Config. | Metodo | `σ_i` (ADU) | Pesi | `V` (ADU²) | log₁₀ P(mancata), `{float(SNR_SPREAD_ALT[0]):g}·V` |"
                             f" log₁₀ P(mancata), `{float(SNR_SPREAD_ALT[1]):g}·V` | Estrazioni |"], "§5")
    # §6.
    at("**Grandezza e ipotesi.** Perdita di segnale", [
        f"FWHM {SIG['fwhm']:g} px", f"`(8 + 16u, 8 + 16v)`" if (SIG["first"], SIG["spacing"]) == (8, 16) else "centri",
        f"`u, v = 0…{SIG['grid'] - 1}`", f"raggio {SIG['r_ap']} px", f"`sigma_clip` con `κ = {SIG['kappa']}` (`N = {SIG['N']}`",
        f"`clip_max_iter = {SIG['iter']}`, `clip_min_kept = {SIG['kept']}`", f"`winsorized` con `g = {SIG['g']}`",
        f"`min_samples_per_pixel = {SIG['N']}`"], "§6")
    if SIG["grid"] ** 2 != SIG["stars"] or SIG["first"] + SIG["spacing"] * (SIG["grid"] - 1) + SIG["first"] != SIG["W"]:
        errors.append("§6: griglia delle stelle incoerente con l'immagine")
    at("**Forma normale** (`mean`, `weighted_mean`)", [f"`δ = {float(SIG['delta']):g}·F = {float(SIG['delta']) * SIG['F']:g}` ADU",
                                                       f"α/{2 * M['SIG']}"], "§6")
    pa = Fr(13, 25) - Fr(1, 2)
    at("**Forma del segno** (`sigma_clip`, `median`, `winsorized`)", [f"`|P(X > 0) − 1/2| ≥ {float(pa):g}`",
                                                                     f"`[{SIG['binade'][0]} + {zmax}σ, {SIG['binade'][1]} − {zmax}σ]",
                                                                     f"`[{SIG['binade'][0]}, {SIG['binade'][1]})`"], "§6")
    # §7.
    at("**Grandezza e ipotesi.** Bias per gruppo", [f"`N = {ART['N']}` frame da file {ART['W']} × {ART['H']}", f"tre blocchi {ART['H']} × {ART['H']}",
                                                     f"(`m = {ART['m_groups'][0]}`)", f"0, 1, 2 invalidi (`m = {ART['m_groups'][1]}`)",
                                                     f"0…5 invalidi (`m = {ART['m_groups'][2]}`)", f"valore {pw2(ART['inval_exp'])}",
                                                     f"`min_samples_per_pixel = {ART['m_groups'][2]}`"], "§7")
    if ART["W"] != 3 * ART["H"] or ART["H"] ** 2 != ART["group_px"] or ART["m_groups"] != (ART["N"], ART["N"] - 3, ART["N"] - 6):
        errors.append("§7: blocchi o gruppi incoerenti")
    # §8.
    at(f"`m = {M['BIAS']}`: (a) quattro test del segno", [f"`m = {M['BIAS']}`", f"`z_(1−α/{2 * M['BIAS']}) = {b['z']:.4f}`"], "§8")
    at("**(a) Bias dei metodi d'ordine e della rejection.**", [
        f"{BIAS_A['W']} × {BIAS_A['W']}", f"`winsorized` con `g = {BIAS_A['g']}`", f"`κ_low = κ_high = {BIAS_A['kappa']:g}`",
        f"`clip_max_iter = {BIAS_A['iter']}`, `clip_min_kept = {BIAS_A['kept']}`", f"{BIAS_A['sigma_odd']} per `i` dispari",
        f"`min_samples_per_pixel = {BIAS_A['N']}`", f"una mediana inferiore dà circa {b['low_med']:.2f}"], "§8 (a)")
    at("**(c) Controllo con pesi stimati dagli stessi frame**", [f"fuori dai {W88['grid'] ** 2} stampi {W88['stamp']} × {W88['stamp']}",
                                                                 f"z_(1−α/{2 * M['BIAS']})", f"`{float(BIAS_C['delta']):g}·√V`",
                                                                 f"(√P·{float(BIAS_C['delta']):g})"], "§8 (c)")
    rows_once(errors, text, [f"| Test | `m` | `T` | `[a, b]` | Mancata rilevazione (`p = {13 / 25:g}` o `{12 / 25:g}`) |"], "§8.1")
    # §9.
    at("**Fatti** (per `r̃_i`", ["il fatto 2, e da lì il 4 e il 5"], "§9.3")
    at("2. **Intervallo della FWHM.**", [f"`ℓ = min_fwhm_px = {float(W88['min_fwhm']):g}`", f"`u = F_max = {W88['fmax']}`",
                                         "rango `n/2`", "ranghi `(n − 1)/2` e `(n + 1)/2`"], "§9.3")
    if W88["fmax"] != (W88["stamp"] - 1) // 2:
        errors.append("§9.3: F_max diverso da (m − 1)/2")
    at("3. **Intervallo della mediana del piano.**", [zmax, "`4u`"], "§9.3")
    at("4. **Intervallo del peso.**", [f"2(2N + 8)u", "`2N + 8`", "quello del fatto 3 (V3)"], "§9.3")
    at("|Σ_k X_k| ≤ z_(1−α/", [f"z_(1−α/{2 * M['BIAS']})", "+ Σ_k (R'_k + τ_k)"], "§9.3")
    at("Coperti dal maggiorante:", [f"`{W88['fmax']}·√2 < {W88['minsep']} = min_separation_px`"], "§9.4")
    if not W88["fmax"] * math.sqrt(2) < W88["minsep"]:
        errors.append("§9.4: 7·√2 non sta sotto min_separation_px")
    at("- **V1** (E, tolleranza 0)", ["`|a_i − a_i^f| ≤ (2N + 8)u`", "`5u/(1 − 5u)`", "`|a_i − a_i^f| ≤ 10u/(1 − 10u) < (2N + 8)u`"], "§9.4")
    if not 10 < 2 * W88["N"] + 8:
        errors.append("§9.4: 10u non sta sotto (2N + 8)u")
    at("- **V3** (E, tolleranza 0", ["del fatto 3", "Il fatto 3"], "§9.4")
    at("Stime della parte non verificata", [f"`kernel_radius_px = {W88['kr']}`", f"(raggio {W88['kr']})",
                                            f"`{W88['k']}·({W88['stamp']} + 2·{W88['kr']})²`", f"`√ε_Λ = {p10(-6)}`",
                                            f"soglia `ν = {W88['nu']}`", "φ(5)" if W88["nu"] == 5 else "φ", "(1 − Φ(5))" if W88["nu"] == 5 else "Φ",
                                            f"sqrt({(2 * W88['kr'] + 1) ** 2})", f"`δz ≤ {2 * W88['kr'] + 1}·δb/σ", f"cella da {W88['cell'] ** 2}",
                                            f"({w['n_iv']} = "], "§9.4")
    zt = c["z"]
    at("**Tetto e test di H-LOC**", [f"`{p10(-3).replace('10', '3·10', 1)}`", f"(`{sci(w['hloc_sum'], 3)}`)", f"({W88['N']} esecuzioni in più",
                                    "99.9 %", f"`H⁺ = H + {zb:.4f}·ŝ_H`", "del fatto 4", "del fatto 5", "`H⁺ ≤ 3·10⁻³`", "`H⁺ > 3·10⁻³`",
                                    "`ŝ_H² = Σ_k (n_k − H·d_k)²/(K(K − 1)·d̄²)`"], "§9.4")
    if not w["hloc_sum"] <= 3e-3 + 5e-6 or f"{sci(w['hloc_sum'], 3)}" != "3.00·10⁻³":
        errors.append(f"§9.4: la somma delle stime di H-LOC ({w['hloc_sum']:.4g}) non arrotonda al tetto 3·10⁻³")
    at("**Unità del tetto.**", ["`3·10⁻³`"], "§9.4")
    at(f"`N = {W88['N']}` light FITS mono f64", [f"`N = {W88['N']}` light", f"(`BITPIX = −{-W88['bitpix']}`) {W88['W']} × {W88['W']}", f"`read_noise_adu = {W88['rn_adu']}`",
                                                f"`offset_adu = {W88['offset']}`", f"`saturation_adu = {W88['sat']}`", f"`min_samples_per_pixel = {W88['N']}`",
                                                "`exposure_rel_tol = 0`", f"`threshold_sigma = {W88['nu']}`", f"`kernel_radius_px = {W88['kr']}`",
                                                f"`stamp_side_px = {W88['stamp']}`", f"`edge_margin_px = {W88['edge']}`", f"`min_separation_px = {W88['minsep']}`",
                                                f"`bkg_cell_px = {W88['cell']}`", f"`mask_dilation_px = {W88['mask_dil']}`", f"`min_fwhm_px = {float(W88['min_fwhm']):g}`",
                                                f"`min_valid_pixels = {W88['min_valid']}`", f"`hfd_radius_px = {W88['hfd']}`", f"`max_candidates = {W88['max_cand']}`"], "§9.5")
    if W88["rn_adu"] != W88["rn"] or W88["nu"] != 5 or W88["edge"] < W88["fmax"]:
        errors.append("§9.5: ricetta incoerente con i conti")
    at("Scena del frame `i`:", [f"`u, v = 0…{W88['grid'] - 1}`", f"i {w['n_r']} pixel di `R`"], "§9.5")
    at("Normalizzazione (definizione, costante per costruzione)", [f"`e⁰_i = ({W88['rn'] ** 2} + b0/g_i)", f"`v⁰_ij = Σ_{{p∈A_j}} ({W88['rn'] ** 2} + "], "§9.5")
    at("Per la realizzazione `k`: `X_k`", ["dei fatti 2-4"], "§9.6")
    at("**Potenza del criterio.**", [f"`δ_alt = {float(W88['delta_alt']):g}`", f"`{float(W88['vplus']):g}·k`", f"`{float(W88['sdfac']):g}·√k`",
                                     f"z_(1−α/{2 * M['BIAS']})·sqrt({float(W88['vplus']):g})", f"z_(1−β)·{float(W88['sdfac']):g})", f"cioè `K = {b['Kw']}`"], "§9.6")
    at("**Stima diretta del bias**", [f"`ŝ_b ≈ sqrt({float(W88['vplus']):g}/(k·K)) = {b['sd_b']:.4f}`", f"`b_max = {float(W88['b_max']):g}`",
                                      f"`+{b['mse']:g} %`", f"`δ = {float(SNR['delta']):g}·√V`", f"z_(1−α/{2 * M['BIAS']})",
                                      f"·{b['sd_b']:.4f} = {b['b_det']:.3f}`"], "§9.6")
    if W88["b_max"] != W88["delta_alt"] or W88["b_max"] != SNR["delta"]:
        errors.append("§9.6: b_max diverso dalla tolleranza dei test di bias")
    ns, kk = W88["ns_med"], W88["k"]
    at("**Valore atteso del maggiorante**", [f"`R̄/k ≈ {w['rbar']:.4f}`", f"al più `{w['rbar'] * (1 + w['hloc_sum']):.4f}`", f"statistiche d'ordine {(ns + 1) // 2 - kk} e {(ns + 1) // 2} delle {ns - kk} stelle"], "§9.6")
    at("Fase 1: generatore; conteggio delle estrazioni", [f"`{W88['N']}·{W88['W'] ** 2} + {W88['N']}·{w['n_r']}` per realizzazione",
                                                         f"`b0 + {w['peak_max']:.0f} + {zmax}·σ*`", f"(passo {W88['spacing']} > {W88['stamp']})"], "§9.7")
    at("Per realizzazione: `X_k`, `R_k`, `R'_k`", [f"99.9 % `b̂ ± {zt[1]:.4f}·ŝ_b`", "bilaterale al 99.9 %;"], "§9.8")
    at("**Regola per il limite «Bias dei pesi", ["`H⁺ ≤ 3·10⁻³`", f"`|b̂| + {zt[1]:.4f}·ŝ_b ≤ b_max`", "`H⁺ > 3·10⁻³`"], "§9.8")
    at("- Tutte le `n_s` stelle nella statistica", [f"`k = {W88['k']}` tiene `K` sotto 1500"], "§9.9")
    if b["Kw"] >= 1500:
        errors.append("§9.9: K del test di §8.8 non sta sotto 1500")
    # §10, §13.
    at("Nessuna soglia: il record riporta stime", ["99.9 %"], "§10")
    at("`K` è il numero di realizzazioni della pila", [f"({SNR['W']} × {SNR['W']} per SNR-01"], "§10")
    tot_var = K_VAR08 * sum(v["draws"].values())
    runs = 2 * b["Kw"] * W88["N"]
    rows13 = [
        f"| T-M3C-VAR-08 | {tot_var} | {K_VAR08} pile per scena, immagini {VAR['img']} × {VAR['img']} e {VAR['img5']} × {VAR['img']} |",
        f"| T-M3H-C07-05 | {cc['draws']} | {C0705['K']} pile {C0705['W']} × {C0705['W']} da {C0705['n']} frame |",
        f"| T-M3H-SNR-01 | {sum(r['draws'] for r in s['rows'].values())} | {SNR['K'] * len(SNR_CFG)} pile {SNR['W']} × {SNR['W']} |",
        f"| T-M3H-SIG-01 | {g['draws']} | {SIG['K'] * SIG['methods']} pile {SIG['W']} × {SIG['W']} da {SIG['N']} frame |",
        f"| T-M3H-ART-01 | {a['draws']} | {ART['K'] * ART['methods']} pile {ART['W']} × {ART['H']} da {ART['N']} frame |",
        f"| T-M3H-BIAS-01 (a) | {2 * b['draws_a']} | {BIAS_A['K'] * BIAS_A['methods']} pile {BIAS_A['W']} × {BIAS_A['W']} da {BIAS_A['N']} frame |",
        f"| T-M3H-BIAS-01 (b) | {b['Kw'] * (w['draws'] + w['draws_cf'])} | {b['Kw']} pile {W88['W']} × {W88['W']} da {W88['N']} frame, con {runs}"
        f" esecuzioni di `stars.detect` ({runs // 2} sui dati, {runs // 2} sui controfattuali) |",
        f"| T-M3H-BIAS-01 (c), (d) | {3 * b['Kc'] * w['draws']} | {2 * b['Kc']} pile {W88['W']} × {W88['W']} da {W88['N']} frame |",
    ]
    rows_once(errors, text, rows13, "§13")
    per_star = W88["stamp"] ** 2 * W88["nodes"] * W88["evals_fit"]
    per_run = per_star * W88["ns_med"]
    per_real = per_run * W88["runs"]
    tot = per_real * b["Kw"]
    hrs = [tot * x * 1e-9 / 3600 for x in W88["ns_per_s"]]
    if W88["runs"] * b["Kw"] != runs:
        errors.append("§13: esecuzioni di stars.detect incoerenti")
    at("Il tempo non ha soglia", [f"su {W88['stamp'] ** 2} pixel con {W88['nodes']} nodi per pixel", f"con {W88['evals_fit']} valutazioni",
                                  f"sono {per_star} valutazioni per stella, {per_run} per esecuzione ({W88['ns_med']} stelle), {per_real} per"
                                  f" realizzazione ({W88['runs']} esecuzioni) e {tot} per il test", f"da {hrs[0]:.1f} a {hrs[1]:.1f} ore",
                                  f"a {W88['ns_per_s'][0]}-{W88['ns_per_s'][1]} ns per valutazione"], "§13")


def check_all(c):
    errors = []
    text = read(PROTO)
    zb = c["zb"]
    # §1: livello, quantili normali, generatore.
    rows_once(errors, text, [f"| {m} | {sci(ALPHA / (2 * m), 4)} | {z:.4f} |" for m, z in c["z"].items()], "§1, quantili")
    ln = unique_line(errors, text, "**Livello.**")
    need(errors, ln, [f"I test S di questo protocollo sono sei", f"≤ {len(M)}·10⁻³"], "§1, livello")
    if len(M) != 6:
        errors.append("il numero dei test S non è sei")
    ln = unique_line(errors, text, "Mancata rilevazione dichiarata di ogni test con potenza")
    need(errors, ln, [f"`z_(1−β) = {zb:.4f}`"], "§1, β")
    ln = unique_line(errors, text, "**Generatore.**")
    zbnd = c["w88"]["zbound"]
    if not zbnd < float(ZMAX):
        errors.append("il maggiorante di |z| non sta sotto 12.011")
    need(errors, ln, [f"sqrt(208 ln 2) = {zbnd:.4f} < 12.011", "9981545732273789042"], "§1, generatore")
    # §2: riepilogo e seed.
    b = c["bias"]
    dims = {
        "T-M3C-VAR-08": (f"S, MC-lin con potenza", M["VAR08"], f"`K = {K_VAR08}`", " (R1…R6)"),
        "T-M3H-C07-05": ("S, con potenza", M["C0705"], f"`K = {C0705['K']}`, `P = {C0705['P']}`, `T = {c['c0705']['T']}`", ""),
        "T-M3H-SNR-01": ("S, con potenza", M["SNR"], f"`K = {SNR['K']}`, `P = {SNR['P']}`, `K·P = {c['snr']['kp']}`", " (L1…L5)"),
        "T-M3H-SIG-01": ("S, con potenza", M["SIG"], f"`K = {SIG['K']}`, {SIG['stars']} stelle, `T = {c['sig']['sign']['T']}`", ""),
        "T-M3H-ART-01": ("S, con potenza", M["ART"], f"`K = {ART['K']}`, `P = {ART['group_px']}` per gruppo, `T = {c['art']['T']}`", ""),
        "T-M3H-BIAS-01": ("S, con potenza", M["BIAS"],
                          f"(a) `K = {BIAS_A['K']}`, `P = {BIAS_A['P']}`, `T = {b['sign']['T']}`; (b) `K = {b['Kw']}`; "
                          f"(c), (d) `K = {b['Kc']}`, `P = {BIAS_C['P']}`", ""),
    }
    rows = []
    for test, (cls, m, dim, tag) in dims.items():
        g, d = SEEDS[test]
        rows.append(f"| {test} | {cls} | H10 | {m} | {dim} | {seed_range(g)}{tag} | {seed_range(d)} |")
    rows_once(errors, text, rows, "§2, riepilogo")
    allseeds = [s for g, d in SEEDS.values() for s in g + d] + list(SEEDS_C.values()) + list(SEEDS_EB.values())
    if len(set(allseeds)) != len(allseeds):
        errors.append("seed ripetuti fra i test")
    for s in allseeds:
        if not 202611118000 <= s <= 202611118699:
            errors.append(f"seed {s} fuori dai blocchi 2026111180xx…2026111186xx")
    found = set(int(x) for x in re.findall(r"(?<!\d)(20261111(?:8[0-6])\d\d)(?!\d)", text))
    listed = set(allseeds)
    if found - listed:
        errors.append(f"seed scritti nel protocollo ma non nei conti: {sorted(found - listed)[:5]}")
    for f in sorted(glob.glob(os.path.join(ROOT, "docs", "evidence", "*.md"))):
        if os.path.basename(f) in (os.path.basename(PROTO), os.path.basename(RECORD)):
            continue
        other = read(os.path.relpath(f, ROOT))
        clash = [s for s in allseeds if str(s) in other]
        if clash:
            errors.append(f"seed {clash[:3]} presenti anche in {os.path.basename(f)}")
    c_rows = {"SNR-nuvole": ("Nuvole (un frame con livello ridotto del 10 %)", "T-M3H-SNR-01", 2000),
              "SNR-correlato": ("Rumore correlato fra pixel", "T-M3H-SNR-01", 2000),
              "SIG-PSF": ("PSF diverse fra i frame", "T-M3H-SIG-01", SIG["K"]),
              "C07-05-cosmici": ("Rilevazione dei cosmici iniettati", "T-M3H-C07-05", C0705["K"]),
              "BIAS-quality_noise": ("Varianza a pesi `quality_noise` congelati", "T-M3H-BIAS-01", 2000),
              "BIAS-sigma_clip": ("Varianza a insieme `sigma_clip` congelato", "T-M3H-BIAS-01", 2000),
              "BIAS-kappa-eteroschedastico": ("Piano `κ`, frame eteroschedastici", "T-M3H-BIAS-01", 2000),
              "BIAS-kappa-master-comune": ("Piano `κ`, master comune senza registrazione", "T-M3H-BIAS-01", 2000),
              "BIAS-kappa-dithering": ("Piano `κ`, master registrati con dithering", "T-M3H-BIAS-01", 2000),
              "BIAS-lambda": ("Blocco `λ̂_T` di una pila `rgb`", "T-M3H-BIAS-01", 2000),
              "BIAS-efficienza": ("Efficienza dei pesi `quality_noise`", "T-M3H-BIAS-01", 2000)}
    lines = text.splitlines()
    for key, (label, test, kk) in c_rows.items():
        prefixed(errors, lines, f"| {label} | {test} | {SEEDS_C[key]} | {kk} | ", "§10")
    rows_once(errors, text, [f"| {t_} | {s} |" for t_, s in SEEDS_EB.items()], "§11")
    # §3: VAR-08.
    v = c["var08"]
    ln = unique_line(errors, text, "**Quantili di VAR-08.**")
    need(errors, ln, [f"`χ²_{K_VAR08 - 1}` alle code `α/{2 * M['VAR08']}`", f"`q_lo = {v['qlo']:.4f}`", f"`q_hi = {v['qhi']:.4f}`"], "§3")
    names = {"R1": "R1 `p0`", "R2": "R2 `p0`", "R3 p0": "R3 `p0`", "R3 p1": "R3 `p1`", "R4 p0": "R4 `p0`",
             "R4 p1": "R4 `p1`", "R5": "R5 `p0`", "R6": "R6 `p0`"}
    vrows = []
    for key, r in v["rows"].items():
        model = "frame indipendenti" if r["model"] == "ind" else "Cauchy–Schwarz"
        lg = neg(f"{r['log10']:.1f}")
        vrows.append(f"| {names[key]} | {frac(r['V'])} | {frac(r['V0'])} | {frac(r['rel'])} | {model} | {sci(r['dmax'], 3)} | {lg} |")
    rows_once(errors, text, vrows, "§3.2")
    for sc, dr in v["draws"].items():
        pref = f"| {sc} | "
        hit = [x for x in lines if x.startswith(pref) and x.count("|") == 6]
        if len(hit) != 1 or not hit[0].endswith(f" | {dr} |"):
            errors.append(f"§3.1: estrazioni della scena {sc} diverse da {dr}")
    tot_var = K_VAR08 * sum(v["draws"].values())
    sig_r = max(math.sqrt(1.25) / (8192 * q) for q in (1.25, 1.5))
    ln = unique_line(errors, text, "Comune: immagini mono f64 in memoria")
    need(errors, ln, [f"`σ_r = sqrt(Var(Fc))/Fc* ≤ {sci(sig_r, 4)} < 10⁻³`"], "§3.1")
    if sig_r >= 1e-3:
        errors.append("§3.1: σ_r non sta sotto 10⁻³")
    # §4: C07-05.
    cc, pr = c["c0705"], c["pr"]
    ln = unique_line(errors, text, "**Valori.** Da `tools/m3h_conti.py`")
    need(errors, ln, [f"`p_0 = {sci(pr['p0'], 5)}`", f"`p(20, 2.25) = {sci(pr['lo'], 5)}`", f"`p(20, 2.75) = {sci(pr['hi'], 5)}`",
                      f"`p(20, 2.5·√(19/20)) = {sci(pr['div'], 5)}`", f"Con `T = {cc['T']}`: regione `[{cc['a']}, {cc['b']}]`",
                      f"mancata rilevazione `{sci(cc['miss']['lo'], 3)}`, `{sci(cc['miss']['hi'], 3)}` e `{sci(cc['miss']['div'], 3)}`",
                      f"`{sci(cc['gap'], 2)}`"], "§4")
    ln = unique_line(errors, text, "**Grandezza e ipotesi.** Tasso dei rifiuti")
    need(errors, ln, [f"`N = n = {C0705['n']}`", f"(`P = {C0705['P']}`)", f"`K = {C0705['K']}`", "`κ_low = κ_high = 2.5`",
                      "`clip_max_iter = 1`"], "§4")
    if C0705["K"] * C0705["P"] != cc["T"]:
        errors.append("§4: T diverso da K·P")
    # §5: SNR-01.
    s = c["snr"]
    ln = unique_line(errors, text, "**Dimensioni di SNR-01.**")
    need(errors, ln, [f"`m = {M['SNR']}`", f"`K·P` minimo {s['kp_min']}", f"scelto `K·P = {s['kp']}`", f"`ν = {s['nu']}`",
                      f"`q_lo = {s['qlo']:.4f}`", f"`q_hi = {s['qhi']:.4f}`", f"`χ²_{s['nu']}` alle code `α/{2 * M['SNR']}`"], "§5")
    labels = {"L1": "| L1 | `mean` | 2, 2 | uniformi |", "L2": "| L2 | `mean` | 1, 1, 2, 2, 4, 4, 8, 8 | uniformi |",
              "L3": "| L3 | `weighted_mean` | 1, 1, 2, 2, 4, 4, 8, 8 | `1/σ_i²` |",
              "L4": "| L4 | `weighted_mean` | 1, 1, 2, 2, 4, 4, 8, 8 | 8, 7, 6, 5, 4, 3, 2, 1 |", "L5": "| L5 | `single` | 4 | — |"}
    srows = []
    for name, r in s["rows"].items():
        l0, l1 = neg(f"{r['log'][0]:.1f}"), neg(f"{r['log'][1]:.1f}")
        srows.append(f"{labels[name]} {frac(r['V'])} | {l0} | {l1} | {r['draws']} |")
    rows_once(errors, text, srows, "§5")
    ln = unique_line(errors, text, "- **dispersione**")
    need(errors, ln, ["`V_alt = 1.25·V` e `0.75·V`"], "§5")
    if SNR_SPREAD_ALT != (Fr(5, 4), Fr(3, 4)):
        errors.append("§5: alternative della dispersione diverse da 1.25 e 0.75")
    # §6: SIG-01.
    g = c["sig"]
    sgr = []
    for name, r in g["rows"].items():
        sgr.append(f"| `{name}` | {frac(r['VX'])} | {r['sd']:.3f} | {r['ratio']:.4f} | {r['Tneed']} |")
    rows_once(errors, text, sgr, "§6")
    ln = unique_line(errors, text, "**Forma del segno** (`sigma_clip`, `median`, `winsorized`)")
    need(errors, ln, [f"la scena sta in `[{g['smin']:.3f}, {g['smax']:.3f}]`", f"= [{g['lo_ok']:.3f}, {g['hi_ok']:.3f}]`",
                      f"Picco della stella `{g['peak']:.3f}` ADU"], "§6")
    ln = unique_line(errors, text, "**Grandezza e ipotesi.** Perdita di segnale")
    need(errors, ln, [f"`N = {SIG['N']}`", f"{SIG['W']} × {SIG['W']}", f"`σ = {SIG['sigma']}` ADU", f"{SIG['stars']} stelle",
                      f"`F = {SIG['F']}` ADU", f"`b0 = {SIG['b0']}` ADU", f"`n_A = {g['nA']}`", f"`m = {M['SIG']}`, `K = {SIG['K']}`, `T = {g['sign']['T']}`"], "§6")
    # §7: ART-01.
    a = c["art"]
    ln = unique_line(errors, text, "**Grandezza e ipotesi.** Bias per gruppo")
    need(errors, ln, [f"`m = {M['ART']}`", f"`P = {ART['group_px']}` pixel per gruppo, `K = {ART['K']}`, `T = {a['T']}`",
                      f"`K·P` minimo {a['kp_min']}"], "§7")
    # §8: BIAS-01 e regioni del segno.
    if M["BIAS"] != 8:
        errors.append("§8: m di BIAS-01 diverso da 8")
    ln = unique_line(errors, text, "**(a) Bias dei metodi d'ordine e della rejection.**")
    need(errors, ln, [f"`K = {BIAS_A['K']}`, `T = {b['sign']['T']}`", f"`N = {BIAS_A['N']}`"], "§8 (a)")
    ln = unique_line(errors, text, "**(c) Controllo con pesi stimati dagli stessi frame**")
    need(errors, ln, [f"cioè `K = {b['Kc']}` con `P = {BIAS_C['P']}`", f"i primi {BIAS_C['P']} pixel"], "§8 (c)")
    ln = unique_line(errors, text, "**(d) Controllo con pesi da dati disgiunti.**")
    need(errors, ln, [f"`K = {b['Kc']}`, `P = {BIAS_C['P']}`"], "§8 (d)")
    sr = [(f"| T-M3H-SIG-01 | {M['SIG']} |", g["sign"]), (f"| T-M3H-ART-01 | {M['ART']} |", a["sign"]),
          (f"| T-M3H-BIAS-01 (a) | {M['BIAS']} |", b["sign"])]
    rows_once(errors, text, [f"{p_} {st['T']} | [{st['a']}, {st['b']}] | {sci(st['miss'], 3)} |" for p_, st in sr], "§8.1")
    # §9: test di §8.8.
    w = c["w88"]
    frows = []
    for i, (f_, g_) in enumerate(zip(W88["fwhm"], W88["gain"])):
        fs = f"{float(f_):g}"
        gs = f"{float(g_):g}"
        frows.append(f"| {i} | {fs} | {gs} | {w['a0'][i]:.4f} | {w['snr'][i]:.1f} | {w['peaks'][i]:.0f} |")
    rows_once(errors, text, frows, "§9.5")
    ln = unique_line(errors, text, "Normalizzazione (definizione, costante per costruzione)")
    need(errors, ln, [f"`s_j = {w['s']:.2f}` ADU"], "§9.5")
    ln = unique_line(errors, text, "Scena del frame `i`:")
    need(errors, ln, [f"`b0 = {W88['b0']}` ADU", f"`F = {W88['F']}` ADU", f"{w['ns']} stelle",
                      f"`c_j = ({W88['first']} + {W88['spacing']}u, {W88['first']} + {W88['spacing']}v)`",
                      f"`n_A = {w['nA']}` pixel", f"raggio {W88['r_ap']} px", "`(88, 88)`, `(168, 88)`, `(88, 168)`, `(168, 168)`",
                      f"fl(16 + fl(scena_i(p)/g_i))"], "§9.5")
    if W88["rn"] ** 2 != 16:
        errors.append("§9.5: rn² diverso da 16")
    centers = [W88["first"] + W88["spacing"] * i for i in range(W88["grid"])]
    if not {88, 168} <= set(centers):
        errors.append("§9.5: le stelle designate non sono centri della griglia")
    ln = unique_line(errors, text, "Per la realizzazione `k`: `X_k`")
    need(errors, ln, [f"`z_(1−α/{2 * M['BIAS']}) = {b['z']:.4f}`", f"`m = {M['BIAS']}`"], "§9.6")
    ln = unique_line(errors, text, "Stime della parte non verificata")
    need(errors, ln, [f"sqrt(2·{w['n_r']})·σ/{W88['cell'] ** 2} = {sci(w['db'], 3)}·σ", f"= {w['dz']:.3f}`",
                      f"`{W88['W'] ** 2}·φ(5)·δz = {sci(w['flips'], 3)}`", f"≤ `{sci(w['flips_rel'], 3)}` del margine",
                      f"`{w['n_iv']}·(1 − Φ(5)) = {sci(w['new_iv'], 3)}`", f"≤ `{sci(w['new_iv_rel'], 3)}` del margine",
                      f"tutti i {w['n_r']} pixel"], "§9.4")
    ln = unique_line(errors, text, "**Notazione.** `J'`")
    need(errors, ln, [f"`k = {W88['k']}`", f"quadrato {W88['stamp']} × {W88['stamp']}", f"`stamp_side_px = {W88['stamp']}`",
                      f"il raggio dell'apertura è {W88['r_ap']} = semilato dello stampo", f"{w['n_r']} pixel per frame"], "§9.3")
    if W88["r_ap"] != w["fmax"]:
        errors.append("§9.3: il raggio dell'apertura non è il semilato dello stampo")
    if W88["b0"] + w["peak_max"] + float(ZMAX) * math.sqrt(16 + (W88["b0"] + w["peak_max"]) / 0.5) >= 65535:
        errors.append("§9.7: la scena di §9.5 può saturare")
    check_prose(errors, text, c)
    ln = unique_line(errors, text, "Versione 1. Unità H1")
    need(errors, ln, [f"`{C06[1]}` del commit `{C06[0]}`", f"SHA-256 `{C06[2]}`"], "fonti, C-06")
    try:
        r = subprocess.run(["git", "-C", ROOT, "show", f"{C06[0]}:{C06[1]}"], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        fail(f"git show di C-06 non eseguibile: {exc}")
    if r.returncode != 0:
        errors.append(f"C-06 al commit {C06[0]} non leggibile: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    elif hashlib.sha256(r.stdout).hexdigest() != C06[2]:
        errors.append(f"C-06 al commit {C06[0]}: SHA-256 diverso da quello citato")
    census(errors, text)
    # Record e immutabilità.
    rec = read(RECORD)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    mm = re.findall(r"SHA-256 del protocollo[^`]*`([0-9a-f]{64})`", rec)
    if len(mm) != 1:
        errors.append(f"{RECORD}: SHA-256 del protocollo assente o ripetuto")
    elif mm[0] != digest:
        errors.append(f"{RECORD}: SHA-256 del protocollo {mm[0][:12]}… diverso da quello del file {digest[:12]}…")
    return errors


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit("check_m3h_protocol: interrotto")
    except Exception as exc:
        sys.exit(f"check_m3h_protocol: errore inatteso: {exc!r}")
