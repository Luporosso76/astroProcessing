"""Conti di M3.h (H0): numeri di C-07, piano di memoria del job stack.combine, decisioni, mappe e tabelle, controllati nel loro posto.

Uso: python3 -S tools/m3h_conti.py            controlla ogni numero scritto nei documenti e stampa i conti
     python3 -S tools/m3h_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore calcolato coincide con quello scritto nella riga o nella cella che lo dichiara; altrimenti la
diagnosi su stderr e uscita non nulla.

Documenti controllati: docs/contracts/C-07-stacking.md (domini, Samuelson, pesi, probabilità di rifiuto, potenza,
citazioni del codice), docs/contracts/ADR-06-budget-scheduler.md (Estensione M3.h), docs/contracts/ADR-03-pixel-maschere.md
(riga stack), docs/contracts/ADR-17-varianza.md (emendamenti di H0), docs/decisions/M3h-lacune.md (esiti), plans/M3h.md
(tabella ID -> test), docs/test-matrix.md (sezione M3.h), tests/trace/M3h.tsv, tools/check.sh, docs/contracts/README.md.
Ogni costante del modello di memoria è un limite, non una misura: la conferma l'unità che la usa, la verifica T-M3H-MEM-01.
"""

import math
import os
import re
import subprocess
import sys
from fractions import Fraction

sys.dont_write_bytecode = True

# --- costanti del modello di memoria (ADR-06, Estensione M3.h): limiti dichiarati, non misure ---------------------------
Q_R = 192          # byte di una voce di riga o di accumulatore: identità della sorgente e coefficiente f64 (tetto di M3.g)
F_T = 2**14        # accumulatori e scalari di un task
SLOTS = 5          # voci per campione d'ingresso: la sorgente del light più i quattro master con varianza (ADR-16.b §b.2)
MASTERS = 4        # artefatti master distinti con varianza in una catena (ADR-16.b §b.2)
PER_FRAME_TASK = 41  # per frame e per task: ordinamento 16, indicatore 1, tre contatori f64 24
C_BASE = 2**16     # costanti del nodo, parte fissa
C_FRAME = 64       # costanti per frame e per piano: pesi, e, mediana del piano, livelli, κ
L_TAB = 2**24      # tabelle di λ_T (tetto, H4c)
U_TILE = 32        # lato delle mattonelle con digest degli artefatti a monte
T_MAX = 128        # lato massimo del tile d'uscita
MARGIN = 2**20     # margine M come in R3.1
D_BUF = 2**20      # buffer di lettura dello staging nel finalize
MAX_HEADER_CARDS = 10000
ROLE_PLANES = 4    # artefatti per ruolo f32: campioni validi, tenuti, saturi, Neff
HB = 5 * (MAX_HEADER_CARDS * 80 + 2 * 2880) + ROLE_PLANES * (MAX_HEADER_CARDS * 80 + 2880)
WORKERS_CPU = 4
BUDGET_WIDE = 536870912
B_REF = 8 * 2**30  # budget dei casi di prova (ADR-06, Estensione M3.h)


def cdiv(a, b):
    return -(-a // b)


def plan(n, w, h, npl, e, var, kc, qr, bu, ru, jac, q, rj, pl, sl):
    """jac = (J_yy, J_yx, J_xx, J_xy) in unità di 2^-16: maggioranti di |∂y_L/∂y_o|, |∂y_L/∂x_o|, |∂x_L/∂x_o|, |∂x_L/∂y_o|."""
    s = w * h
    jyy, jyx, jxx, jxy = jac
    per_sample = npl * (2 * e + 2 + e * var) + 3 * e * kc
    t0 = min(T_MAX, max(1, cdiv(h, 16)))
    g_in = 3 + var + kc
    g_out = g_in + ROLE_PLANES
    a_out = s * (per_sample + 4 * ROLE_PLANES * npl)
    l_buf = cdiv(s, 8) + s * e
    c_n = C_BASE + C_FRAME * n * npl + L_TAB
    tpl = 2**20 + 2880 + 2 * (HB + g_out * 2880 * cdiv(8 * npl * w, 2880)) + 50 * npl * w
    dig_up = 32 * cdiv(h, U_TILE) * cdiv(w, U_TILE) * (n + MASTERS) if bu else 0
    weights_pass = q * (pl + sl * e + 160 * rj)

    def tiles(t):
        return cdiv(h, t) * cdiv(w, t)

    def win(t):
        if not bu:
            return 0, 0
        hw = cdiv(jyy * t + jyx * t, 65536) + 2 * ru + 2
        ww = cdiv(jxx * t + jxy * t, 65536) + 2 * ru + 2
        return (min((cdiv(hw, U_TILE) + 1) * U_TILE, cdiv(h, U_TILE) * U_TILE),
                min((cdiv(ww, U_TILE) + 1) * U_TILE, cdiv(w, U_TILE) * U_TILE))

    def task(t):
        r_u, c_u = win(t)
        return n * (2 * t * t * per_sample + r_u * c_u * bu) + PER_FRAME_TASK * n + SLOTS * npl * n * qr * Q_R + F_T

    def prep(t):
        band = 2 * t * w * per_sample
        return max(band + cdiv(s, 8), band + l_buf, U_TILE * w * bu, weights_pass)

    def shared_w(t):
        return prep(t) + c_n + 32 * tiles(t) * g_in * n + dig_up + a_out + (a_out + HB) + MARGIN

    def out_tile(t):
        return t * t * (per_sample + 4 * ROLE_PLANES * npl)

    def task_b(t):
        return task(t) + out_tile(t)

    def shared_b(t):
        return prep(t) + c_n + 32 * tiles(t) * g_in * n + dig_up + 32 * tiles(t) * g_out + tpl + MARGIN + D_BUF

    w_full = shared_w(t0) + task(t0)
    b_min = min(shared_b(t) + task_b(t) for t in range(1, t0 + 1))
    r_u, c_u = win(t0)
    return {"per_sample": per_sample, "t0": t0, "tiles": tiles(t0), "R_u": r_u, "C_u": c_u, "L_buf": l_buf,
            "prep": prep(t0), "C_n": c_n, "dig_up": dig_up, "A_out": a_out, "enc": a_out + HB, "task": task(t0),
            "shared_w": shared_w(t0), "W_full": w_full, "TPL": tpl, "B_min": b_min, "Z": a_out,
            "_f": {"tiles": tiles, "task": task, "task_b": task_b, "shared_w": shared_w, "shared_b": shared_b}}


def decide(p, b, workers=None):
    """(residenza, tile, workers, picco) oppure ('stop', None, None, minimo)."""
    f, t0 = p["_f"], p["t0"]
    if b >= p["W_full"]:
        k = workers if workers is not None else min(WORKERS_CPU, f["tiles"](t0), (b - f["shared_w"](t0)) // f["task"](t0))
        return ("whole", t0, k, f["shared_w"](t0) + k * f["task"](t0))
    k1 = workers if workers is not None else 1
    tile = next((t for t in range(t0, 0, -1) if f["shared_b"](t) + k1 * f["task_b"](t) <= b), None)
    if tile is None:
        return ("stop", None, None, min(f["shared_b"](t) + k1 * f["task_b"](t) for t in range(1, t0 + 1)))
    k = workers if workers is not None else min(WORKERS_CPU, f["tiles"](tile), (b - f["shared_b"](tile)) // f["task_b"](tile))
    return ("blocks", tile, k, f["shared_b"](tile) + k * f["task_b"](tile))


def rot(deg):
    c = abs(math.cos(math.radians(deg)))
    s = abs(math.sin(math.radians(deg)))
    return (round(c * 65536), round(s * 65536), round(c * 65536), round(s * 65536))


PUB = dict(n=15, w=1030, h=1030, npl=1, e=4, var=1, kc=0, qr=16, bu=26, ru=2, jac=rot(0), q=1, rj=65536,
           pl=20_000_000, sl=1030 * 1030)
RGB = dict(n=8, w=1000, h=1000, npl=3, e=4, var=1, kc=1, qr=400, bu=26, ru=4, jac=rot(0), q=0, rj=0, pl=0, sl=0)
NOVAR = dict(n=3, w=1000, h=1000, npl=1, e=4, var=0, kc=0, qr=0, bu=0, ru=0, jac=rot(0), q=0, rj=0, pl=0, sl=0)
OSC = dict(n=100, w=6000, h=4000, npl=3, e=4, var=1, kc=1, qr=400, bu=26, ru=4, jac=rot(1), q=1, rj=65536,
           pl=480_000_000, sl=24_000_000)
OSC45 = dict(OSC, jac=rot(45))
OSC90 = dict(OSC, jac=rot(90))


def model():
    return {"pub": plan(**PUB), "rgb": plan(**RGB), "novar": plan(**NOVAR), "osc": plan(**OSC),
            "osc45": plan(**OSC45), "osc90": plan(**OSC90)}


def n_max(base, budget=B_REF):
    """N massimo: max su t di floor((B − c0(t)) / c1(t)), c0 e c1 parti fissa e per frame di shared_b(t) + task_b(t)."""
    p0, p1 = plan(**dict(base, n=0)), plan(**dict(base, n=1))
    best = 0
    for t in range(1, p0["t0"] + 1):
        c0 = p0["_f"]["shared_b"](t) + p0["_f"]["task_b"](t)
        c1 = p1["_f"]["shared_b"](t) + p1["_f"]["task_b"](t) - c0
        if budget >= c0:
            best = max(best, (budget - c0) // c1)
    best = min(best, 2**24)
    if plan(**dict(base, n=best))["B_min"] > budget or (best < 2**24 and plan(**dict(base, n=best + 1))["B_min"] <= budget):
        sys.exit("m3h_conti: la formula di N massimo non coincide con il piano")
    return best


def fmt(x):
    return f"{x:,}".replace(",", " ")


def cite(v):
    return fmt(v) if v >= 10000 else str(v)


def expected_cases(m):
    """Righe sa..sz: nome -> (B atteso, sottostringhe attese in Atteso, sottostringa attesa in Variante)."""
    p, r, o = m["pub"], m["rgb"], m["novar"]
    x1, x45, x90 = m["osc"], m["osc45"], m["osc90"]
    invalid = "stop `invalid_input`, `resources.planner_input`"

    def run(q, b, workers=None):
        res, tile, k, peak = decide(q, b, workers)
        if res == "stop":
            return [f"`minimum_feasible_bytes` {fmt(peak)}"] if workers is None else ["stop", f"`peak` {fmt(peak)}"]
        return [f"`{res}`", f"tile {tile}", f"workers {k}", f"`peak` {fmt(peak)}"]

    t_red = next(tt for tt in range(p["t0"] - 1, 0, -1)
                 if decide(p, p["_f"]["shared_b"](tt) + p["_f"]["task_b"](tt))[1] == tt)
    b10 = p["_f"]["shared_b"](t_red) + p["_f"]["task_b"](t_red)
    cases = {
        "sa": (p["W_full"], run(p, p["W_full"]), ""),
        "sb": (p["W_full"] - 1, run(p, p["W_full"] - 1), ""),
        "sc": (p["B_min"], run(p, p["B_min"]), ""),
        "sd": (p["B_min"] - 1, run(p, p["B_min"] - 1), ""),
        "se": (p["W_full"] - 1, [f"`minimum_feasible_bytes` {fmt(p['W_full'])}", "«scratch non dichiarato»"], "senza `scratch`"),
        "sf": (p["B_min"], ["`spill.quota_exceeded`"], f"quota {fmt(p['Z'] - 1)}"),
        "sg": (b10, run(p, b10), ""),
        "sh": (p["B_min"], run(p, p["B_min"], workers=2), "workers 2 espliciti"),
        "si": (BUDGET_WIDE, run(p, BUDGET_WIDE), ""),
        "sj": (r["W_full"], run(r, r["W_full"]), "`rgb`"),
        "sk": (r["B_min"], run(r, r["B_min"]), "`rgb`"),
        "sl": (r["B_min"] - 1, run(r, r["B_min"] - 1), "`rgb`"),
        "sm": (o["W_full"], run(o, o["W_full"]), "senza varianza"),
        "sn": (o["B_min"] - 1, run(o, o["B_min"] - 1), "senza varianza"),
        "so": (B_REF, run(x1, B_REF), "`osc`, 1°"),
        "sp": (B_REF, run(x45, B_REF), "`osc`, 45°"),
        "sq": (B_REF, run(x90, B_REF), "`osc`, 90°"),
        "sr": (x45["B_min"] - 1, run(x45, x45["B_min"] - 1), "`osc`, 45°"),
        "ss": (BUDGET_WIDE, [invalid], "`checkpoint` dichiarato"),
        "st": (BUDGET_WIDE, [invalid], "`frame_count` 1"),
        "su": (BUDGET_WIDE, [invalid], "`stack_channel_block` 1 e `stack_planes` 1"),
        "sv": (BUDGET_WIDE, [invalid], "`stack_row_taps` 0 e `stack_variance` 1"),
        "sw": (BUDGET_WIDE, [invalid], "`stack_quality` 1 e `stack_score_bytes` 0"),
        "sx": (BUDGET_WIDE, [invalid], "`out_sample_bytes` 16"),
        "sy": (BUDGET_WIDE, [invalid], "`stack_frames` 0 e `stack_planes` 1"),
        "sz": (BUDGET_WIDE, [invalid], "`stack_upstream_pixel_bytes` 0 e `stack_variance` 1"),
    }
    if decide(p, p["W_full"])[0] != "whole" or decide(p, p["W_full"] - 1)[0] != "blocks":
        sys.exit("m3h_conti: il caso sa non è al confine di W_full")
    for q in (x1, x45, x90):
        if decide(q, B_REF)[0] == "stop":
            sys.exit("m3h_conti: la pila osc non entra nel budget dei casi")
    if decide(p, b10)[1] >= p["t0"]:
        sys.exit("m3h_conti: il caso sg non riduce il tile")
    return cases


# --- numeri statistici di C-07 --------------------------------------------------------------------------------------

def first_non_inert(kappa):
    k = Fraction(kappa)
    n = 2
    while not Fraction(n - 1) ** 2 > k * k * n:
        n += 1
    return n


def t_abs_below(t, nu):
    """P(|T| < t) per Student con nu gradi interi, forma finita (Abramowitz e Stegun 26.7.3, 26.7.4)."""
    th = math.atan(t / math.sqrt(nu))
    c, s = math.cos(th), math.sin(th)
    if nu % 2 == 0:
        term, acc = 1.0, 1.0
        for k in range(1, nu // 2):
            term *= c * c * (2 * k - 1) / (2 * k)
            acc += term
        return s * acc
    acc = 0.0
    if nu > 1:
        term, acc = 1.0, 1.0
        for k in range(1, (nu - 1) // 2):
            term *= c * c * (2 * k) / (2 * k + 1)
            acc += term
        acc *= s * c
    return 2.0 / math.pi * (th + acc)


def p_reject(n, kappa):
    """P(|x_i − x̄| > κ s) per n campioni iid gaussiani, una iterazione (C-07 §9.2)."""
    if (n - 1) ** 2 <= n * kappa * kappa:
        return 0.0
    t = kappa * math.sqrt(n * (n - 2) / ((n - 1) ** 2 - n * kappa * kappa))
    return 1.0 - t_abs_below(t, n - 2)


def p_reject_beta(n, kappa, steps=200000):
    """Lo stesso valore dall'integrale della densità Beta(1/2, (n − 2)/2) oltre n κ²/(n − 1)² (Simpson), controllo indipendente."""
    a, b = 0.5, (n - 2) / 2
    z = n * kappa * kappa / (n - 1) ** 2
    beta = math.exp(math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b))
    h = 1.0 / steps
    acc = 0.0
    for j in range(steps + 1):
        u = j * h
        x = 1 - (1 - z) * u
        f = x ** (a - 1) * ((1 - z) * u) ** (b - 1) * (1 - z) if u > 0 else 0.0
        acc += (1 if j in (0, steps) else (4 if j % 2 else 2)) * f
    return acc * h / 3 / beta


def binom_window(trials, p):
    mu = trials * p
    sd = math.sqrt(trials * p * (1 - p))
    lo = max(0, int(mu - 40 * sd) - 50)
    hi = min(trials, int(mu + 40 * sd) + 50)
    lt = math.lgamma(trials + 1)
    vals = [math.exp(lt - math.lgamma(k + 1) - math.lgamma(trials - k + 1) + k * math.log(p) + (trials - k) * math.log1p(-p))
            for k in range(lo, hi + 1)]
    return lo, vals


def acceptance(trials, p, alpha):
    lo, v = binom_window(trials, p)
    acc, a = 0.0, lo
    for i, x in enumerate(v):
        if acc + x > alpha / 2:
            a = lo + i
            break
        acc += x
    acc, b = 0.0, lo + len(v) - 1
    for i in range(len(v) - 1, -1, -1):
        if acc + v[i] > alpha / 2:
            b = lo + i
            break
        acc += v[i]
    return a, b


def prob_in(trials, p, a, b):
    lo, v = binom_window(trials, p)
    return sum(x for i, x in enumerate(v) if a <= lo + i <= b)


def nea_error(fwhm):
    """Errore relativo massimo fra Σ_x P² campionata e ∫P² per una gaussiana 2D (somma di Poisson, centro peggiore)."""
    s = fwhm / (2 * math.sqrt(2 * math.log(2)))
    e1 = 2 * sum(math.exp(-math.pi ** 2 * k * k * s * s) for k in range(1, 60))
    return (1 + e1) ** 2 - 1


def sci_it(x, digits):
    """6.3478e-3 -> «6,3478·10⁻³» con `digits` cifre significative."""
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    e = math.floor(math.log10(abs(x)))
    mant = x / 10 ** e
    if round(mant, digits - 1) >= 10:
        mant /= 10
        e += 1
    return f"{mant:.{digits - 1}f}".replace(".", ",") + "·10" + str(e).translate(sup)


def inv_norm_upper(alpha):
    """z con P(Z > z) = alpha, per bisezione su erfc (errore sotto 1e-12)."""
    lo, hi = 0.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(mid / math.sqrt(2)) > alpha:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def threshold_case():
    """Caso esatto sulla soglia (C-07 §9.2): scarti (3, −2, −1, 1, −1), κ = 3/2."""
    x = [Fraction(v) for v in (3, -2, -1, 1, -1)]
    n = len(x)
    mu = sum(x) / n
    ss = sum((v - mu) ** 2 for v in x)
    s2_n1, s2_n = ss / (n - 1), ss / n
    k = Fraction(3, 2)
    d = x[0] - mu
    strict_keeps = not (d * d > k * k * s2_n1)          # x − μ > κ s, stretta, con s² = 4: tenuto
    nonstrict_rejects = d * d >= k * k * s2_n1          # ≥: rifiutato
    div_n_rejects = d * d > k * k * s2_n                # divisore n: rifiutato
    non_inert = Fraction(n - 1) ** 2 > k * k * n
    return {"mu": mu, "s2": s2_n1, "ok": strict_keeps and nonstrict_rejects and div_n_rejects and non_inert and mu == 0}


def stats():
    n, k = 20, 2.5
    p0 = p_reject(n, k)
    alts = {"lo": p_reject(n, 0.9 * k), "hi": p_reject(n, 1.1 * k), "div": p_reject(n, k * math.sqrt((n - 1) / n))}
    t_ex = 100000
    a, b = acceptance(t_ex, p0, 1e-3)
    miss = {key: prob_in(t_ex, v, a, b) for key, v in alts.items()}
    a10, b10 = acceptance(10000, p0, 1e-3)
    miss10_div = prob_in(10000, alts["div"], a10, b10)
    for kk in (2.5, 2.25, 2.75, 3.0, k * math.sqrt((n - 1) / n)):
        if abs(p_reject(n, kk) - p_reject_beta(n, kk)) > 1e-9 * max(1e-12, p_reject(n, kk)) + 1e-12:
            sys.exit(f"m3h_conti: forma chiusa e integrale Beta differiscono per κ = {kk}")
    err = nea_error(2.0)
    for fw in (2.5, 3.0, 5.0, 31.0):
        if nea_error(fw) > err:
            sys.exit("m3h_conti: l'errore dell'area equivalente non decresce con la FWHM")
    # Test del segno (metodi simmetrici): p = 1/2 sotto H0, alternativa |p − 1/2| ≥ 0,02.
    t_sign = 30000
    sa, sb = acceptance(t_sign, 0.5, 1e-3)
    sign_miss = max(prob_in(t_sign, 0.52, sa, sb), prob_in(t_sign, 0.48, sa, sb))
    # Test normale (pesi fissati o stimati su dati disgiunti): K·P ≥ ((z_{1−α/(2m)} + z_{1−β}) / 0,1)².
    kp = {mm: math.ceil(((inv_norm_upper(1e-3 / (2 * mm)) + inv_norm_upper(1e-3)) / 0.1) ** 2) for mm in (1, 10)}
    # Neff = m dopo l'arrotondamento a f32 con pesi uguali qualsiasi: γ_{2m+1} < 2^-25 per m ≤ 2^24.
    u = Fraction(1, 2**53)
    mm = 2**24
    gam = (2 * mm + 1) * u / (1 - (2 * mm + 1) * u)
    neff_ok = gam < Fraction(1, 2**25)
    # Bilancio d'errore del blocco fra canali dei metodi d'ordine contro ε = 2^-21 di ADR-17.b §b.4.
    eps = Fraction(1, 2**21)
    g_sum = Fraction(1, 2**26)
    u32 = Fraction(1, 2**24)
    rho_err = (1 + g_sum) * (1 + u32) / ((1 - g_sum) * (1 - u32)) - 1
    lam_ok = rho_err < eps
    # Bias con pesi stimati dagli stessi frame: K ≥ ((z_{1−α/16} + z_{1−β}) / (√P·δ))², P = 10 000, δ = 0,01,
    # Bonferroni sulle m = 8 statistiche di T-M3H-BIAS-01.
    k_bias = math.ceil(((inv_norm_upper(1e-3 / 16) + inv_norm_upper(1e-3)) / (math.sqrt(10000) * 0.01)) ** 2)
    return {"p0": p0, "alts": alts, "a": a, "b": b, "miss": miss, "t_ex": t_ex, "miss10_div": miss10_div,
            "nea": err, "loss": err * err / (1 - err) ** 2,
            "inert": {kap: first_non_inert(kap) for kap in (2.0, 2.5, 3.0, 3.5, 4.0)},
            "bilinear_half": 4 * Fraction(1, 4) ** 2, "thr": threshold_case(),
            "t_sign": t_sign, "sign_ab": (sa, sb), "sign_miss": sign_miss, "kp": kp, "neff_ok": neff_ok,
            "rho_err": float(rho_err), "lam_ok": lam_ok, "k_bias": k_bias,
            "nmax": {"osc": n_max(OSC), "osc45": n_max(OSC45), "osc90": n_max(OSC90), "pub": n_max(PUB), "rgb": n_max(RGB)}}


def report(m, st):
    lines = []
    for name, v in m.items():
        lines.append(f"{name}: " + ", ".join(f"{key}={fmt(val)}" for key, val in v.items() if key != "_f"))
    for name, p in m.items():
        for lab, b in (("W_full", p["W_full"]), ("W_full-1", p["W_full"] - 1), ("B_min", p["B_min"]),
                       ("B_min-1", p["B_min"] - 1), ("ampio", BUDGET_WIDE), ("riferimento", B_REF)):
            lines.append(f"{name} B={lab}={fmt(b)} -> {decide(p, b)}")
    lines.append(f"HB_s={fmt(HB)}")
    al = st["alts"]
    lines.append(f"p0(20,2.5)={st['p0']:.10g} p(2.25)={al['lo']:.10g} p(2.75)={al['hi']:.10g} p(2.5·√(19/20))={al['div']:.10g}")
    lines.append(f"T={st['t_ex']}: [a,b]=[{st['a']},{st['b']}] mancata rilevazione={st['miss']}; con T=10000 divisore n: {st['miss10_div']:.4g}")
    lines.append(f"soglia esatta: {st['thr']}")
    lines.append(f"segno T={st['t_sign']}: {st['sign_ab']} mancata={st['sign_miss']:.4g}; normale K·P={st['kp']}")
    lines.append(f"Neff f32 esatto={st['neff_ok']}; errore relativo di ρ del blocco={st['rho_err']:.4g} (ε=2^-21) ok={st['lam_ok']}")
    lines.append(f"N massimo nel budget di riferimento: {st['nmax']}")
    lines.append(f"errore area equivalente FWHM 2 px={st['nea']:.6g}, perdita d'efficienza={st['loss']:.6g}")
    lines.append("primo n non inerte: " + ", ".join(f"κ={k}: {v}" for k, v in st["inert"].items()))
    return lines


# --- lettura dei documenti -------------------------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C07 = "docs/contracts/C-07-stacking.md"
ADR06 = "docs/contracts/ADR-06-budget-scheduler.md"
ADR03 = "docs/contracts/ADR-03-pixel-maschere.md"
ADR17 = "docs/contracts/ADR-17-varianza.md"
LACUNE = "docs/decisions/M3h-lacune.md"
PLAN = "plans/M3h.md"
MATRIX = "docs/test-matrix.md"
TSV = "tests/trace/M3h.tsv"
CHECK_SH = "tools/check.sh"
README = "docs/contracts/README.md"
SECTION = "## Estensione M3.h: piano del job della pila"


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"m3h_conti: impossibile leggere {rel}: {exc}")


def section(text, title, rel, errors):
    """Il corpo della sezione che inizia con la riga `title` fino al titolo successivo di pari livello o superiore; errore se manca o compare più volte."""
    lines = text.splitlines()
    level = len(title) - len(title.lstrip("#"))
    starts = [i for i, ln in enumerate(lines) if ln.startswith(title)]
    if len(starts) != 1:
        errors.append(f"{rel}: la sezione «{title}» compare {len(starts)} volte invece di 1")
        return None
    end = len(lines)
    fence = False
    for i in range(starts[0] + 1, len(lines)):
        if lines[i].startswith("```"):
            fence = not fence
        elif not fence and re.match(rf"^#{{1,{level}}} ", lines[i]):
            end = i
            break
    return "\n".join(lines[starts[0]:end])


def lines_starting(text, prefix):
    return [ln for ln in text.splitlines() if ln.startswith(prefix)]


def unique_line(errors, rel, text, prefix):
    hits = lines_starting(text, prefix)
    if len(hits) != 1:
        errors.append(f"{rel}: la riga che inizia con «{prefix}» compare {len(hits)} volte invece di 1")
        return None
    return hits[0]


def term_regex(label, value):
    return rf"`{re.escape(label)}` = (?:[^;`]*?= )?{re.escape(cite(value))}(?!\d)(?! \d{{3}})"


def check_terms(errors, rel, line, terms, who):
    for label, value in terms:
        if not re.search(term_regex(label, value), line):
            errors.append(f"{rel}: «{label}» di {who} non vale {cite(value)} nella riga «{line[:60]}»")


def table_rows(text, first_cell_re):
    rows = {}
    for ln in text.splitlines():
        mm = re.match(rf"^\| ({first_cell_re}) \| (.*) \|$", ln)
        if mm:
            rows[mm.group(1)] = [c.strip() for c in mm.group(2).split(" | ")]
    return rows


def code_line(errors, rel, line_no, needle):
    lines = read(rel).splitlines()
    if line_no > len(lines) or needle not in lines[line_no - 1]:
        errors.append(f"{rel}:{line_no}: atteso «{needle}» (citato da C-07)")


# --- controlli -------------------------------------------------------------------------------------------------------

def check_c07(errors, st):
    text = read(C07)
    inert = st["inert"]
    ln = unique_line(errors, C07, text, "- `sigma_clip` inerte in `N`:")
    if ln:
        want = (f"il primo `n` non inerte vale {inert[2.0]} con `κ = 2`, {inert[2.5]} con `κ = 2,5`, {inert[3.0]} con `κ = 3`, "
                f"{inert[3.5]} con `κ = 3,5`, {inert[4.0]} con `κ = 4`")
        if want not in ln:
            errors.append(f"{C07}: §2.3, primi n non inerti diversi da «{want}»")
    ln = unique_line(errors, C07, text, "- `min_samples_per_pixel` è libero")
    if ln and f"({inert[3.0]} con `κ = 3`" not in ln:
        errors.append(f"{C07}: §2.3, il valore di A2 non è {inert[3.0]}")
    ln = unique_line(errors, C07, text, "**Effetto di un errore del modello**")
    if ln:
        for needle in (f"al più `{sci_it(st['nea'], 3)}` per FWHM ≥ 2 px", f"≤ `{sci_it(st['loss'], 3)}`"):
            if needle not in ln:
                errors.append(f"{C07}: §6.2, «{needle}» assente")
    ln = unique_line(errors, C07, text, "- **Rejection** (T-M3H-C07-05)")
    if ln:
        al, ms = st["alts"], st["miss"]
        for needle in (f"`p_0(20, 2,5) = {sci_it(st['p0'], 5)}`", f"`p(20, 2,25) = {sci_it(al['lo'], 6)}`",
                       f"`p(20, 2,75) = {sci_it(al['hi'], 5)}`", f"`p(20, 2,5·√(19/20)) = {sci_it(al['div'], 5)}`",
                       f"`T = {fmt(st['t_ex'])}`", f"`[a, b] = [{st['a']}, {st['b']}]`",
                       f"mancata rilevazione `{sci_it(ms['div'], 3)}` per il divisore `n`",
                       f"con probabilità `{st['miss10_div']:.3f}`".replace(".", ","), "`α = 10⁻³`, `m = 1`", "`β = 10⁻³`",
                       "scarti `(3, −2, −1, 1, −1)`, `μ = 0`, `s² = 4` esatti, `κ = 1,5`, `n = 5` non inerte"):
            if needle not in ln:
                errors.append(f"{C07}: §9.2, «{needle}» assente nella riga della rejection")
        if max(ms.values()) > 1e-3:
            errors.append("la potenza dell'esempio di T-M3H-C07-05 non raggiunge β = 1e-3")
        if not st["thr"]["ok"] or st["thr"]["s2"] != 4:
            errors.append("il caso esatto sulla soglia non separa le tre regole")
    ln = unique_line(errors, C07, text, "- **SNR e bias** (T-M3H-SNR-01")
    if ln:
        sa, sb = st["sign_ab"]
        for needle in (f"cioè {st['kp'][1]} con `m = 1` e {st['kp'][10]} con `m = 10`",
                       f"`T = {fmt(st['t_sign'])}`, regione `[{fmt(sa)}, {fmt(sb)}]`, mancata rilevazione `{sci_it(st['sign_miss'], 3)}`"):
            if needle not in ln:
                errors.append(f"{C07}: §9.2, «{needle}» assente nella riga di SNR e bias")
        if st["sign_miss"] > 1e-3:
            errors.append("la potenza del test del segno non raggiunge β = 1e-3")
    ln = unique_line(errors, C07, text, "Regola: `s_1 = Σ_{i∈K} w_i`")
    if ln and ("sotto `2⁻²⁵` per `m ≤ 2^24`" not in ln or not st["neff_ok"]):
        errors.append(f"{C07}: §6.3, l'argomento di Neff con pesi uguali non regge o non è scritto")
    ln = unique_line(errors, C07, text, "**Garanzia sul blocco consegnato.**")
    margin = 2.0**-21 - st["rho_err"]
    if ln and (f"`e_f ≤ {sci_it(st['rho_err'], 3)}`" not in ln or f"`δ_λ ≤ 2⁻²¹ − e_f = {sci_it(margin, 3)}`" not in ln
               or not st["lam_ok"] or "`e_f + δ_λ` per ogni `(m, g)`" not in ln):
        errors.append(f"{C07}: §6.6.1, il bilancio d'errore del blocco non coincide ({sci_it(st['rho_err'], 3)}, {sci_it(margin, 3)})")
    ln = unique_line(errors, C07, text, "**Tetto di costo del preflight.**")
    if ln and ("al più 16 MiB" not in ln or "al più 256 operazioni f64" not in ln or L_TAB != 2**24):
        errors.append(f"{C07}: §6.6.1, tetto di costo diverso da quello di ADR-06")
    ln = unique_line(errors, C07, text, "- **SNR e bias** (T-M3H-SNR-01")
    if ln and (f"cioè `K = {st['k_bias']}` realizzazioni con `P = 10 000`" not in ln or "`m = 8` statistiche" not in ln
               or ln.count("z_{1−α/16}") != 2):
        errors.append(f"{C07}: §9.2, K o quantile del test dei pesi stimati diversi da {st['k_bias']}, z_(1−α/16)")
    ln = unique_line(errors, C07, text, "| T-M3H-BIAS-01 | H1, H10 |")
    if ln and f"(`K = {st['k_bias']}`, `slow`)" not in ln:
        errors.append(f"{C07}: §12, K del controllo di T-M3H-BIAS-01 diverso da {st['k_bias']}")
    nm = st["nmax"]
    for label, rotn, key in (("`osc`, `rgb` 6000×4000 con varianza", "1°", "osc"), ("`osc`, `rgb` 6000×4000 con varianza", "45°", "osc45"),
                             ("`osc`, `rgb` 6000×4000 con varianza", "90°", "osc90"), ("`pub`, mono 1030×1030 con varianza", "0°", "pub"),
                             ("`rgb` 1000×1000 con varianza", "0°", "rgb")):
        row = f"  | {label} | {rotn} | {fmt(nm[key])} |"
        if text.count(row) != 1:
            errors.append(f"{C07}: §14, riga «{row.strip()}» assente")
    # Citazioni del codice esistente.
    code_line(errors, "src/core/master.cpp", 1242, "pixel_value mean_value(")
    code_line(errors, "src/core/master.cpp", 1267, "pixel_value weighted_value(")
    code_line(errors, "src/core/master.cpp", 1296, "pixel_value robust_value(")
    code_line(errors, "src/core/master.cpp", 1338, "clip_outcome clip_value(")
    code_line(errors, "src/core/master.cpp", 252, "bool samuelson_admits(")
    code_line(errors, "src/core/operations.cpp", 83, "void require_operation_allowed(")
    code_line(errors, "src/core/include/astro/master_kappa.hpp", 15, "kappa_n_max = 1024")
    code_line(errors, "src/core/include/astro/master_kappa.hpp", 26, "robust_kappa(")
    code_line(errors, "src/core/include/astro/master_kappa.hpp", 30, "check_kappa_accuracy(")
    for cite_txt in ("`src/core/master.cpp:1242`, `:1267`, `:1296`, `:1338`", "`src/core/master.cpp:252`",
                     "`src/core/operations.cpp:83`", "`src/core/include/astro/master_kappa.hpp:15`",
                     "`master_kappa.hpp:26`, `:30`"):
        if cite_txt not in text:
            errors.append(f"{C07}: citazione del codice «{cite_txt}» assente")
    # Ogni stop della tabella ha un test con ID.
    start = text.index("### 10.2 Stop")
    end = text.index("### 10.3 Report e avvisi")
    for ln in text[start:end].splitlines():
        if ln.startswith("| ") and not ln.startswith("| Condizione") and not ln.startswith("|---"):
            cells = [c.strip() for c in ln.strip("|").split(" | ")]
            if len(cells) != 4 or not re.fullmatch(r"T-[A-Z0-9-]+", cells[3]):
                errors.append(f"{C07}: §10.2, stop senza test con ID: «{ln[:70]}»")
    return text


def check_adr06(errors, m):
    text = read(ADR06)
    sec = section(text, SECTION, ADR06, errors)
    if sec is None:
        return
    simboli = unique_line(errors, ADR06, sec, "Simboli:")
    if simboli:
        for needle in (f"`Q_r = {Q_R}`", "`F_t = 2^14`",
                       f"`HB_s = 5·(max_header_cards·80 + 2·2880) + {ROLE_PLANES}·(max_header_cards·80 + 2880) = {fmt(HB)}`",
                       "`D = 2^20`", f"`C_n = 2^16 + {C_FRAME}·N·n_p + 2^24`", f"`t0 = min({T_MAX}, max(1, ceil(H / 16)))`",
                       f"`u = {U_TILE}`"):
            if simboli.count(needle) != 1:
                errors.append(f"{ADR06}: «{needle}» compare {simboli.count(needle)} volte nella riga dei simboli")
    formulas = {
        "per_sample = ": "n_p·(2E + 2 + E·V) + 3·E·K_c",
        "h_w        = ": "ceil((J_yy·t + J_yx·t) / 2^16) + 2·r_u + 2",
        "w_w        = ": "ceil((J_xx·t + J_xy·t) / 2^16) + 2·r_u + 2",
        "R_u        = ": "min((ceil(h_w / u) + 1)·u, ceil(H / u)·u)",
        "C_u        = ": "min((ceil(w_w / u) + 1)·u, ceil(W / u)·u)",
        "L_buf      = ": "ceil(S / 8) + S·E",
        "prep       = ": "max(2·t·W·per_sample + ceil(S / 8), 2·t·W·per_sample + L_buf, u·W·b_u, Q·(P_L + S_L·E + 160·R_j))",
        "dig_up     = ": f"32·ceil(H / u)·ceil(W / u)·(N + {MASTERS})",
        "A_out      = ": f"S·(per_sample + {4 * ROLE_PLANES}·n_p)",
        "task       = ": f"N·(2·t²·per_sample + R_u·C_u·b_u) + {PER_FRAME_TASK}·N + {SLOTS}·n_p·N·q_r·Q_r + F_t",
        "shared_w   = ": "prep + C_n + 32·tiles·G_in·N + dig_up + A_out + enc + M",
        "task_b     = ": f"task + t²·(per_sample + {4 * ROLE_PLANES}·n_p)",
        "TPL        = ": "2^20 + 2880 + 2·(HB_s + G_out·2880·ceil(8·n_p·W / 2880)) + 50·n_p·W",
        "shared_b   = ": "prep + C_n + 32·tiles·G_in·N + dig_up + 32·tiles·G_out + TPL + M + D",
        "G_in       = ": "3 + V + K_c",
        "G_out      = ": f"G_in + {ROLE_PLANES}",
        "W_full     = ": "shared_w(t0) + task(t0)",
        "B_min      = ": "min su t ∈ [1, t0] di shared_b(t) + task_b(t)",
    }
    for prefix, formula in formulas.items():
        ln = unique_line(errors, ADR06, sec, prefix)
        if ln is not None and formula not in ln:
            errors.append(f"{ADR06}: la formula «{prefix.strip()}» non è «{formula}»")
    keys = [("t0", "t0"), ("tiles(t0)", "tiles"), ("per_sample", "per_sample"), ("R_u(t0)", "R_u"), ("C_u(t0)", "C_u"),
            ("L_buf", "L_buf"), ("prep(t0)", "prep"), ("C_n", "C_n"), ("dig_up", "dig_up"), ("A_out", "A_out"),
            ("enc", "enc"), ("task(t0)", "task"), ("shared_w(t0)", "shared_w"), ("W_full", "W_full"), ("TPL", "TPL"),
            ("B_min", "B_min"), ("Z", "Z")]
    for prefix, name in (("- Caso `pub`:", "pub"), ("- Caso `rgb`:", "rgb"), ("- Caso senza varianza:", "novar"),
                         ("- Caso `osc`, 1°:", "osc"), ("- Caso `osc`, 45°:", "osc45"), ("- Caso `osc`, 90°:", "osc90")):
        ln = unique_line(errors, ADR06, sec, prefix)
        if ln:
            check_terms(errors, ADR06, ln, [(lab, m[name][k]) for lab, k in keys], name)
    amp = {k: m[k]["R_u"] * m[k]["C_u"] / m[k]["t0"] ** 2 for k in ("osc", "osc45", "osc90")}
    want_amp = f"vale {amp['osc']:.2f} a 1° e 90° e {amp['osc45']:.2f} a 45°".replace(".", ",")
    if amp["osc"] != amp["osc90"] or want_amp not in sec:
        errors.append(f"{ADR06}: fattore di rilettura a monte diverso da «{want_amp}»")
    if f"`B_ref` = 8 GiB = {fmt(B_REF)} byte" not in sec:
        errors.append(f"{ADR06}: il budget dei casi non è scritto come atteso")
    rows = {}
    for name, cells in table_rows(sec, r"s[a-z]").items():
        if len(cells) != 3:
            errors.append(f"{ADR06}: la riga {name} ha {len(cells)} celle dopo il nome invece di 3")
            continue
        rows[name] = cells
    want = expected_cases(m)
    for name, (want_b, want_att, want_var) in want.items():
        if name not in rows:
            errors.append(f"{ADR06}: manca la riga {name} della tabella")
            continue
        got_b, got_var, got_att = rows[name]
        if got_b != fmt(want_b):
            errors.append(f"{ADR06}: riga {name}, B = «{got_b}» invece di «{fmt(want_b)}»")
        if want_var and want_var not in got_var:
            errors.append(f"{ADR06}: riga {name}, Variante senza «{want_var}»")
        if not want_var and got_var != "—":
            errors.append(f"{ADR06}: riga {name}, Variante «{got_var}» invece di «—»")
        for sub in want_att:
            if sub not in got_att:
                errors.append(f"{ADR06}: riga {name}, Atteso senza «{sub}»")
    if len(rows) != len(want):
        errors.append(f"{ADR06}: righe sa..sz trovate {len(rows)} invece di {len(want)}")
    mem = [ln for ln in sec.splitlines() if ln.startswith("| T-M3H-MEM-01 |")]
    if len(mem) != 1 or "sa-sz" not in mem[0]:
        errors.append(f"{ADR06}: la clausola di T-M3H-MEM-01 manca o non cita i casi sa-sz")
    for unit in ("H4c", "H7a", "H9"):
        if f"conferma {unit}" not in sec:
            errors.append(f"{ADR06}: l'unità {unit} non è nominata come conferma di una costante")


def check_adr03_adr17(errors):
    a3 = read(ADR03)
    row = "| `stack` | frame allineati sulla stessa griglia: uscite di nodi `warp.resample` del progetto, oppure FITS con fase `calibrated` dichiarata (C-07 §2.1) | `calibrated` | `linear` |"
    if a3.count(row) != 1:
        errors.append(f"{ADR03}: riga `stack` di §b.14 assente o diversa")
    for needle in ("`prestacked` non è ammessa in nessuna delle sei righe", "Regole della riga `stack`",
                   "impilata, importata o prodotta"):
        if needle not in a3:
            errors.append(f"{ADR03}: «{needle}» assente")
    a17 = read(ADR17)
    for needle in ("**Metodi d'ordine** (emendamento di H0 di M3.h", "`κ(m) · v̄_ind + V_M`",
                   "Testo emendato (H0 di M3.h, L15 = A"):
        if needle not in a17:
            errors.append(f"{ADR17}: «{needle}» assente")


def check_lacune(errors):
    text = read(LACUNE)
    want = {"L1": "B", "L2": "A", "L3": "A3", "L4": "A", "L5": "D", "L6": "A", "L7": "B", "L8": "A", "L9": "A",
            "L10": "B", "L11": "E", "L12": "A", "L13": "A", "L14": "A", "L15": "A", "L18": "A", "L19": "B"}
    for lid, opt in want.items():
        pat = rf"\*\*Esito: DECISA: {re.escape(opt)}\b[^*]*\*\*, coordinatore, punto 77"
        sec_start = text.find(f"## {lid}. ")
        if sec_start < 0:
            errors.append(f"{LACUNE}: manca la sezione {lid}")
            continue
        nxt = text.find("\n## ", sec_start + 4)
        sec = text[sec_start:nxt if nxt > 0 else len(text)]
        if not re.search(pat, sec):
            errors.append(f"{LACUNE}: {lid} senza «Esito: DECISA: {opt} …, coordinatore, punto 77»")
    sec_start = text.find("## L21. ")
    if sec_start < 0 or not re.search(r"\*\*Esito: DECISA: D\*\*, coordinatore, punto 100", text[sec_start:]):
        errors.append(f"{LACUNE}: L21 senza «Esito: DECISA: D, coordinatore, punto 100»")
    if "Stato: **DECISE**" not in text:
        errors.append(f"{LACUNE}: lo stato in testa non è DECISE")


def run_trace(args):
    """Esegue tools/trace.py come processo (nessun import degli script del progetto) e restituisce le righe dell'uscita."""
    cmd = [sys.executable, "-S", os.path.join(ROOT, "tools", "trace.py")] + args
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"m3h_conti: trace.py {' '.join(args)} non eseguibile: {exc}")
    return res.returncode, [ln.strip() for ln in res.stdout.splitlines() if ln.strip()], res.stderr.strip()


def expand_ids(cell):
    out = []
    for part in re.split(r",\s*", cell.replace(" e ", ", ")):
        part = part.strip()
        mm = re.fullmatch(r"(T-[A-Z0-9-]+?-)(\d{2})…(\d{2})", part)
        if mm:
            out += [f"{mm.group(1)}{i:02d}" for i in range(int(mm.group(2)), int(mm.group(3)) + 1)]
            continue
        mm = re.fullmatch(r"(T-[A-Z0-9-]+)", part.split(" ")[0])
        if mm:
            out.append(mm.group(1))
    return out


def check_plan_matrix_tsv(errors, c07_text):
    plan_text = read(PLAN)
    tests_c07 = re.findall(r"^\| (T-[A-Z0-9-]+) \| H", c07_text[c07_text.index("## 12. Test pianificati"):], re.M)
    matrix = read(MATRIX)
    msec = section(matrix, "## M3.h: ID di lavoro di C-07", MATRIX, errors) or ""
    for tid in tests_c07:
        if tid.startswith("T-M3C-VAR"):
            continue
        if not re.search(rf"^\| {re.escape(tid)} \|", msec, re.M):
            errors.append(f"{MATRIX}: {tid} di C-07 §12 assente dalla sezione M3.h")
    tsv_rows = {}
    for ln in read(TSV).splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        cells = ln.split("\t")
        if len(cells) < 2:
            errors.append(f"{TSV}: riga malformata «{ln[:40]}»")
            continue
        tsv_rows[cells[0]] = [t for t in cells[1].split(",") if t]
    rc, universe, err = run_trace(["ids", "--stage", "M3"])
    if rc != 0:
        sys.exit(f"m3h_conti: trace.py ids --stage M3 fallito: {err}")
    rc, stage_h, err = run_trace(["ids", "--stage", "M3.h"])
    if rc != 0:
        sys.exit(f"m3h_conti: trace.py ids --stage M3.h fallito: {err}")
    universe = set(universe)
    need = set()
    for i in stage_h:
        rc, cl, err = run_trace(["prereqs", i])
        if rc != 0:
            sys.exit(f"m3h_conti: trace.py prereqs {i} fallito: {err}")
        need |= (set(cl) & universe) | {i}
    for i in tsv_rows:
        rc, _, err = run_trace(["prereqs", i])
        if rc != 0:
            errors.append(f"{TSV}: ID sconosciuto al registro: {i} ({err})")
    for i in sorted(need):
        if i not in tsv_rows:
            errors.append(f"{TSV}: manca la riga del prerequisito {i}")
    if "M3.h" not in tsv_rows or tsv_rows["M3.h"]:
        errors.append(f"{TSV}: la riga M3.h deve esistere senza test (aggregato)")
    map_start = plan_text.index("**Tabella ID → test → unità**")
    map_end = plan_text.index("- **Fixture**", map_start)
    for ln in plan_text[map_start:map_end].splitlines():
        mm = re.match(r"^\| (F-STK-0[123]|C-07) \| (.+) \| ([^|]+) \|$", ln)
        if not mm:
            continue
        rid = mm.group(1)
        want_ids = expand_ids(mm.group(2))
        have = set(tsv_rows.get(rid, []))
        missing = [t for t in want_ids if t not in have]
        if missing:
            errors.append(f"{TSV}: la riga {rid} non contiene {missing}")
    for tid in tests_c07:
        if not any(tid in v for v in tsv_rows.values()):
            errors.append(f"{TSV}: {tid} di C-07 §12 non compare in nessuna riga")
    c07_row = set(tsv_rows.get("C-07", []))
    gate = ["T-STK-03", "T-M3H-C07-02", "T-M3H-C07-03", "T-M3H-C07-04", "T-M3H-SNR-01", "T-M3H-BIAS-01", "T-M3H-COV-01"]
    for tid in gate:
        if tid not in c07_row:
            errors.append(f"{TSV}: il test del gate {tid} manca dalla riga C-07")
    if "Stato: **PLANNED**, H0 scritta" not in plan_text:
        errors.append(f"{PLAN}: lo stato non dichiara H0 scritta")


def check_misc(errors):
    sh = read(CHECK_SH)
    if '"M3.h:tests/trace/M3h.tsv:trace-check-m3h.txt"' not in sh:
        errors.append(f"{CHECK_SH}: manca la voce M3.h nel ciclo delle mappe")
    rd = read(README)
    if "[C-07-stacking.md](C-07-stacking.md)" not in rd:
        errors.append(f"{README}: manca la voce di C-07")


def check_all(m, st):
    errors = []
    c07_text = check_c07(errors, st)
    check_adr06(errors, m)
    check_adr03_adr17(errors)
    check_lacune(errors)
    check_plan_matrix_tsv(errors, c07_text)
    check_misc(errors)
    return errors


def main(argv):
    m = model()
    st = stats()
    for line in report(m, st):
        print(line)
    if "--print" in argv:
        return
    errors = check_all(m, st)
    if errors:
        sys.exit("m3h_conti:\n" + "\n".join(errors))
    print("m3h_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"m3h_conti: errore inatteso: {type(e).__name__}: {e}")
