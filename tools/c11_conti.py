"""Conti di M3.j (J0): numeri ed esempi di C-11, citazioni, mappa, esiti delle lacune, controllati nel loro posto.

Uso: python3 -S tools/c11_conti.py            controlla ogni numero scritto nei documenti e stampa i conti
     python3 -S tools/c11_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore calcolato coincide con quello scritto nella riga o nella cella che lo dichiara; altrimenti la
diagnosi su stderr e uscita non nulla.

Documenti controllati: docs/contracts/C-11-maschere.md (§6.1 limiti, §6.2 esempi, §6.5 invert e opacity, §6.6 feather,
§7 e §8.4 stop del lettore FITS, §9.3 gate, §10.2 categorie e test degli stop, §11.3 selezione e sequenze, §12 test,
intestazione), docs/contracts/ADR-10-colore-wcs.md,
docs/decisions/M3j-lacune.md (esiti), plans/M3j.md (ID dei test), tests/trace/M3j.tsv, tools/check.sh,
docs/contracts/README.md, docs/contracts/C-04-stelle.md (dominio di `bkg_cell_px`), righe citate di src/core. Le verifiche numeriche sono esatte (interi e razionali) o su insiemi finiti dichiarati.
"""

import math
import random
import re
import struct
import subprocess
import sys
from fractions import Fraction

sys.dont_write_bytecode = True

C11 = "docs/contracts/C-11-maschere.md"
ADR10 = "docs/contracts/ADR-10-colore-wcs.md"
LACUNE = "docs/decisions/M3j-lacune.md"
PLAN = "plans/M3j.md"
MASTER = "ASTRO_POSTPROCESSING_PLAN_v2.2.1.md"
TSV = "tests/trace/M3j.tsv"

# --- scelte di C-11 §6.1 (valori dichiarati, non derivati) ---------------------------------------------------------------
Q = 256
C_MAX = 2**25
R_MAX = 2**24
P_MAX = 2**13
B_MAX = 2**18
RHO_MAX = 2**16
K_EV = 2**36
K_CHAIN = 2**48
U32 = Fraction(1, 2**24)


def p2(e):
    return f"`2^{e}`" if e >= 0 else f"`2^−{-e}`"


def log2_exact(v):
    if v <= 0 or v & (v - 1):
        sys.exit(f"c11_conti: {v} non è una potenza di 2")
    return v.bit_length() - 1


# --- conti -------------------------------------------------------------------------------------------------------------
def read(rel):
    try:
        with open(rel, encoding="utf-8") as fh:
            return fh.read()
    except OSError as exc:
        sys.exit(f"c11_conti: impossibile leggere {rel}: {exc}")


def code_const(rel, line_no, name):
    line = read(rel).split("\n")[line_no - 1]
    m = re.search(rf"\b{name} = (\d+);", line)
    if not m:
        sys.exit(f"c11_conti: {rel}:{line_no} non dichiara {name}")
    return int(m.group(1))


def model():
    m = {}
    m["L_ax"] = code_const("src/core/include/astro/fits.hpp", 34, "max_axis_length")
    m["max_pixels"] = code_const("src/core/include/astro/input_format.hpp", 21, "max_pixels")
    m["centre_max"] = Q * (m["L_ax"] - 1)
    m["D_max_raw"] = max(C_MAX + m["centre_max"], 2 * C_MAX)
    m["D_max"] = 1 << (m["D_max_raw"] - 1).bit_length()
    m["X_max"] = 2 * m["D_max"] ** 2
    m["Z_max"] = m["X_max"] ** 2
    m["Y_max"] = R_MAX**2 * m["X_max"]
    pt = f"[{-C_MAX},{-C_MAX}],"
    m["point_bytes"] = len(pt.encode())
    m["points_bytes"] = P_MAX * m["point_bytes"]
    m["rest_bytes"] = B_MAX - m["points_bytes"]
    m["feather_cost"] = 6 * m["max_pixels"]
    m["morph_width"] = K_EV // m["max_pixels"]
    m["rho_morph"] = (m["morph_width"] - 1) // 2
    m["N"] = K_CHAIN // K_EV
    m["chain_bytes"] = m["N"] * B_MAX
    # più piccolo f32 positivo: 2^−149; ogni f32 in [0, 1] è X·2^−149 con X intero ≤ 2^149
    tiny = struct.unpack("<f", struct.pack("<I", 1))[0]
    m["f32_tiny_exp"] = -Fraction(tiny).denominator.bit_length() + 1
    m["S_fe"] = m["L_ax"] * 2 ** (-m["f32_tiny_exp"])
    # e_op: per α < 1/2, 1 − α ∈ (1/2, 1]; ulp f64 in [1/2, 1) = 2^−53, mezzo ulp = 2^−54
    m["e_op_exp"] = -54
    m["p_dr"] = (53, 2 * 24 + 2)
    return m


# --- rasterizzatore v1 (C-11 §6.4), in interi --------------------------------------------------------------------------
def in_capsule(px, py, a, b, r):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    pa2 = (px - ax) ** 2 + (py - ay) ** 2
    if L == 0:
        return pa2 <= r * r
    t = (px - ax) * dx + (py - ay) * dy
    if t <= 0:
        return pa2 <= r * r
    if t >= L:
        return (px - bx) ** 2 + (py - by) ** 2 <= r * r
    cross = dx * (py - ay) - dy * (px - ax)
    return cross * cross <= r * r * L


def brush_cover(points, r, w, h):
    segs = [(points[0], points[0])] if len(points) == 1 else list(zip(points, points[1:]))
    return {(i, j) for j in range(h) for i in range(w)
            if any(in_capsule(Q * i, Q * j, a, b, r) for a, b in segs)}


def winding(px, py, verts):
    w = 0
    n = len(verts)
    for k in range(n):
        ax, ay = verts[k]
        bx, by = verts[(k + 1) % n]
        orient = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
        if ay <= py < by and orient > 0:
            w += 1
        elif by <= py < ay and orient < 0:
            w -= 1
    return w


def poly_cover(verts, w, h):
    return {(i, j) for j in range(h) for i in range(w) if winding(Q * i, Q * j, verts) != 0}


def capsule_exact(px, py, a, b, r):
    """Distanza punto-segmento al quadrato in razionali, confrontata con r²."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    if L == 0:
        d2 = Fraction((px - ax) ** 2 + (py - ay) ** 2)
    else:
        t = Fraction((px - ax) * dx + (py - ay) * dy, L)
        t = min(max(t, Fraction(0)), Fraction(1))
        qx, qy = ax + t * dx, ay + t * dy
        d2 = (px - qx) ** 2 + (py - qy) ** 2
    return d2 <= r * r


def raster_checks(errors, m):
    rng = random.Random(20261203)
    lim = [C_MAX, m["centre_max"], R_MAX]
    bad = 0
    for k in range(4000):
        span = 4096 if k % 2 == 0 else C_MAX
        a = (rng.randint(-span, span), rng.randint(-span, span))
        b = a if k % 7 == 0 else (rng.randint(-span, span), rng.randint(-span, span))
        p = (rng.randint(0, lim[1]) if span == C_MAX else rng.randint(0, 4096),
             rng.randint(0, lim[1]) if span == C_MAX else rng.randint(0, 4096))
        r = rng.randint(1, R_MAX if span == C_MAX else 4096)
        if in_capsule(p[0], p[1], a, b, r) != capsule_exact(p[0], p[1], a, b, r):
            bad += 1
    if bad:
        errors.append(f"{C11} §6.4: predicato della capsula diverso dalla distanza esatta in {bad} casi")
    # confine dei limiti: i prodotti restano nei tipi dichiarati
    a, b, p = (-C_MAX, -C_MAX), (C_MAX, C_MAX), (lim[1], 0)
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    if not (abs(cross) <= m["X_max"] < 2**63 and L <= m["X_max"] and cross * cross <= m["Z_max"] < 2**127
            and R_MAX**2 * L <= m["Y_max"] < 2**127):
        errors.append(f"{C11} §6.1: prodotti del caso limite fuori dai tipi dichiarati")


# --- f32 e razionali ---------------------------------------------------------------------------------------------------
def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def round_f32(q):
    """Arrotondamento corretto al più vicino, pari, di un razionale q in [0, 2) a f32 (subnormali compresi)."""
    if q == 0:
        return Fraction(0)
    e = q.numerator.bit_length() - q.denominator.bit_length()
    while Fraction(2) ** e > q:
        e -= 1
    while Fraction(2) ** (e + 1) <= q:
        e += 1
    ue = max(e - 23, -149)
    s = q / Fraction(2) ** ue
    n = s.numerator // s.denominator
    rem = s - n
    if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and n % 2 == 1):
        n += 1
    return Fraction(n) * Fraction(2) ** ue


def box_pass(vals, r, rounded):
    w = len(vals)
    out = []
    for i in range(w):
        lo, hi = max(0, i - r), min(w - 1, i + r)
        mean = sum(vals[lo:hi + 1], Fraction(0)) / (hi - lo + 1)
        out.append(round_f32(mean) if rounded else mean)
    return out


def feather_profile(r, k):
    """Profilo esatto P(U1 + … + Uk ≤ d), Ui uniformi su {−r, …, r}, per d in −k·r … k·r."""
    dist = {0: Fraction(1)}
    for _ in range(k):
        nd = {}
        for s, p in dist.items():
            for u in range(-r, r + 1):
                nd[s + u] = nd.get(s + u, Fraction(0)) + p / (2 * r + 1)
        dist = nd
    out = []
    acc = Fraction(0)
    for d in range(-k * r, k * r + 1):
        acc += dist.get(d, Fraction(0))
        out.append(acc)
    return out


def frac_text(f):
    return "1" if f == 1 else f"{f.numerator}/{f.denominator}"


def feather_checks(errors):
    prof = feather_profile(1, 3)
    # profilo analitico contro tre passate esatte del filtro (gradino lontano dai bordi)
    row = [Fraction(0)] * 12 + [Fraction(1)] * 12
    ex = row
    fl = row
    for _ in range(3):
        ex = box_pass(ex, 1, False)
        fl = box_pass(fl, 1, True)
    if ex[9:16] != prof:
        errors.append(f"{C11} §6.6: tre passate esatte diverse dalla ripartizione della somma di uniformi")
    tol = (1 + U32) ** 3 - 1
    for v, p in zip(fl[9:16], prof):
        if abs(v - p) > tol * p:
            errors.append(f"{C11} §9.2: feather f32 fuori dal bound assoluto ((1 + u_32)^3 − 1)·p: {float(v)} contro {p}")
            break
    # spigolo: prodotto dei due profili di bordo, sei arrotondamenti
    tol6 = (1 + U32) ** 6 - 1
    grid = [[Fraction(1) if (i >= 12 and j >= 12) else Fraction(0) for i in range(24)] for j in range(24)]
    for _ in range(3):
        grid = [box_pass(r, 1, True) for r in grid]
    cols = [box_pass([grid[j][i] for j in range(24)], 1, True) for i in range(24)]
    for _ in range(2):
        cols = [box_pass(c, 1, True) for c in cols]
    for i in range(9, 16):
        for j in range(9, 16):
            p = prof[i - 9] * prof[j - 9]
            if abs(cols[i][j] - p) > tol6 * p:
                errors.append(f"{C11} §9.2: feather f32 sullo spigolo fuori dal bound ((1 + u_32)^6 − 1)·p")
                return prof
    # casi avversi: tutto 1, nextafter(1, 0), mescolati: nessun valore fuori [0, 1], costante preservata
    na = Fraction(f32(1.0 - 2.0**-24))
    for case in ([Fraction(1)] * 9, [na] * 9, [Fraction(1), na] * 5):
        v = case
        for _ in range(3):
            v = box_pass(v, 2, True)
        if any(x < 0 or x > 1 for x in v):
            errors.append(f"{C11} §6.6: feather fuori da [0, 1] su un caso avverso")
        if len(set(case)) == 1 and set(v) != set(case):
            errors.append(f"{C11} §6.6: feather non preserva la costante")
    return prof


def f64_checks(errors):
    """Invert (doppio arrotondamento), product (prodotto esatto), opacity (s ≤ 1), su insiemi strutturati."""
    rng = random.Random(79)
    vals = {0.0, 1.0, 0.5, 2.0**-30, 2.0**-149 * 3, f32(1.0 - 2.0**-24), f32(0.1), f32(1 / 3)}
    for e in range(-149, 1):
        vals.add(f32(2.0**e))
        vals.add(f32(min(1.0, 2.0**e * 1.5)))
    while len(vals) < 3000:
        vals.add(f32(rng.random()))
    vals = sorted(vals)
    bad_inv = sum(1 for v in vals if Fraction(f32(1.0 - v)) != round_f32(1 - Fraction(v)))
    if bad_inv:
        errors.append(f"{C11} §6.5: invert non correttamente arrotondato in {bad_inv} casi")
    if f32(1.0 - 2.0**-30) != 1.0:
        errors.append(f"{C11} §6.5: l'esempio m = 2^−30 non dà 1")
    bad_prod = 0
    for k in range(3000):
        a, b = vals[k], vals[(k * 7919) % len(vals)]
        if Fraction(a * b) != Fraction(a) * Fraction(b):
            bad_prod += 1
    if bad_prod:
        errors.append(f"{C11} §6.5: prodotto f64 di due f32 non esatto in {bad_prod} casi")
    alphas = [0.0, 1.0, 0.5, 2.0**-60, 1 - 2.0**-53, 0.5 - 2.0**-54, 0.5 + 2.0**-53]
    alphas += [rng.random() for _ in range(400)] + [rng.random() * 2.0**-rng.randint(1, 60) for _ in range(200)]
    over = 0
    for al in alphas:
        a1 = 1.0 - al
        for ma, mb in ((1.0, 1.0), (f32(1.0 - 2.0**-24), 1.0), (1.0, f32(1.0 - 2.0**-24))):
            s = a1 * ma + 0.0
            s = s + al * mb
            if not 0.0 <= s <= 1.0:
                over += 1
        for _ in range(20):
            ma, mb = vals[rng.randrange(len(vals))], vals[rng.randrange(len(vals))]
            s = (a1 * ma) + (al * mb)
            if not 0.0 <= s <= 1.0:
                over += 1
    if over:
        errors.append(f"{C11} §6.5: opacity fuori da [0, 1] in {over} casi")
    # e_op: errore massimo di fl(1 − α) per α < 1/2
    worst = max(abs(Fraction(1.0 - al) - (1 - Fraction(al))) for al in alphas if al < 0.5)
    return worst


def star_checks(errors):
    """Stella satura, f_sat = 1: il disco di raggio ⌈fl(√(w² + h²))·128⌉ copre ogni centro del rettangolo."""
    miss = 0
    for w in range(1, 65):
        for h in range(1, 65):
            x0, y0 = 3, 5
            x1, y1 = x0 + w - 1, y0 + h - 1
            cx, cy = 128 * (x0 + x1), 128 * (y0 + y1)
            ru = math.ceil(math.sqrt(w * w + h * h) * 128)
            for j in range(y0, y1 + 1):
                for i in range(x0, x1 + 1):
                    if (Q * i - cx) ** 2 + (Q * j - cy) ** 2 > ru * ru:
                        miss += 1
    if miss:
        errors.append(f"{C11} §10.3: disco della stella satura non copre {miss} centri")
    return miss


# --- lettura dei documenti ---------------------------------------------------------------------------------------------
def section(text, title, rel, errors):
    lines = text.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.strip() == title]
    if len(idx) != 1:
        errors.append(f"{rel}: sezione «{title}» trovata {len(idx)} volte")
        return ""
    level = len(title) - len(title.lstrip("#"))
    out = []
    for ln in lines[idx[0] + 1:]:
        if ln.startswith("#") and len(ln) - len(ln.lstrip("#")) <= level:
            break
        out.append(ln)
    return "\n".join(out)


def row(errors, rel, sec, first):
    hits = [ln for ln in sec.split("\n") if ln.startswith(f"| {first} |")]
    if len(hits) != 1:
        errors.append(f"{rel}: riga «{first}» trovata {len(hits)} volte")
        return ""
    return hits[0]


def need(errors, rel, where, line, terms):
    for t in terms:
        if t not in line:
            errors.append(f"{rel} {where}: manca «{t}»")


def check_limits(errors, text, m):
    sec = section(text, "### 6.1 Limiti e conti", C11, errors)
    L = m["L_ax"]
    exp = {
        "`Q`": [f"{Q} unità per pixel"],
        "`L_ax`": [f"{p2(log2_exact(L))} = {L} px", f"`fits.hpp:34`", f"{m['centre_max']} < {p2(24)}"],
        "`max_pixels`": [f"{p2(log2_exact(m['max_pixels']))} = {m['max_pixels']} px", "`input_format.hpp:21`"],
        "`C_max`": [f"{p2(log2_exact(C_MAX))} = {C_MAX} unità", f"{p2(log2_exact(C_MAX // Q))} px"],
        "`R_max`": [f"{p2(log2_exact(R_MAX))} = {R_MAX} unità", f"fino a `L_ax` px"],
        "`D_max`": [f"| {p2(log2_exact(m['D_max']))} |", f"`C_max` + {p2(24)}", f"≤ {p2(log2_exact(m['D_max']))}"],
        "`X_max`": [f"| {p2(log2_exact(m['X_max']))} |", f"= {p2(log2_exact(m['X_max']))} < {p2(63)}"],
        "`Z_max`": [f"| {p2(log2_exact(m['Z_max']))} |", f"= {p2(log2_exact(m['Z_max']))} < {p2(127)}"],
        "`Y_max`": [f"| {p2(log2_exact(m['Y_max']))} |",
                    f"{p2(2 * log2_exact(R_MAX))}·{p2(log2_exact(m['X_max']))} = {p2(log2_exact(m['Y_max']))} < {p2(127)}"],
        "`P_max`": [f"{p2(log2_exact(P_MAX))} = {P_MAX} punti"],
        "`B_max`": [f"{p2(log2_exact(B_MAX))} = {B_MAX} byte", f"al più {m['point_bytes']} byte",
                    f"`[{-C_MAX},{-C_MAX}],`", f"`P_max`·{m['point_bytes']} = {m['points_bytes']}",
                    f"restano {m['rest_bytes']} byte ≥ {p2(16)}"],
        "`ρ_max`": [f"{p2(log2_exact(RHO_MAX))} = {RHO_MAX} px"],
        "`K_ev`": [f"| {p2(log2_exact(K_EV))} unità di costo",
                   f"6·{p2(log2_exact(m['max_pixels']))} < {p2(31)}",
                   f"su {p2(log2_exact(m['max_pixels']))} pixel ammette `2ρ + 1` ≤ {p2(log2_exact(m['morph_width']))}",
                   f"ρ ≤ {m['rho_morph']}"],
        "`K_chain`": [f"| {p2(log2_exact(K_CHAIN))} unità di costo"],
        "`N`": [f"| {p2(log2_exact(m['N']))} = {m['N']} |", f"`N`·`B_max` = {p2(log2_exact(m['chain_bytes']))} byte"],
        "`S_fe`": [f"| {p2(log2_exact(m['S_fe']))} |", f"`X·2^−{-m['f32_tiny_exp']}`",
                   f"{p2(16)}·{p2(-m['f32_tiny_exp'])} = {p2(log2_exact(m['S_fe']))} < {p2(192)}"],
        "`u_32`": [f"| {p2(-24)} |", "`(1 + u_32)^3 − 1`", "`(1 + u_32)^6 − 1`"],
        "`e_op`": [f"| {p2(m['e_op_exp'])} |", f"al più {p2(m['e_op_exp'])}", f"1 + {p2(m['e_op_exp'])}"],
        "`p_dr`": [f"| {m['p_dr'][0]} ≥ {m['p_dr'][1]} |", f"2·24 + 2 = {m['p_dr'][1]}"],
    }
    for k, terms in exp.items():
        need(errors, C11, f"§6.1 riga {k}", row(errors, C11, sec, k), terms)
    if not (m["feather_cost"] < 2**31 < K_EV and m["points_bytes"] + 2**16 <= B_MAX and m["Y_max"] == 2**101):
        errors.append(f"{C11} §6.1: disuguaglianze dei limiti violate")
    if m["L_ax"] > RHO_MAX or m["N"] * K_EV > K_CHAIN:
        errors.append(f"{C11} §6.1: raggi o catena oltre i tetti")


def check_examples(errors, text, prof):
    sec = section(text, "### 6.2 Esempi verificati", C11, errors)
    disk = brush_cover([(512, 512)], 256, 5, 5)
    sq = [(0, 0), (1024, 0), (1024, 1024), (0, 1024)]
    a, b = poly_cover(sq, 8, 8), poly_cover(sq[::-1], 8, 8)
    expect_sq = {(i, j) for i in range(4) for j in range(4)}
    if a != expect_sq or b != expect_sq:
        errors.append(f"{C11} §6.2: il quadrato non copre i centri con x, y in {{0, 1, 2, 3}}")
    deg = poly_cover([(0, 0), (512, 512), (1024, 1024)], 8, 8)
    need(errors, C11, "§6.2 brush", row(errors, C11, sec, "Brush di un punto in `(512, 512)`, `radius` = 256, immagine 5×5"),
         [f"{len(disk)} centri"])
    if disk != {(2, 2), (1, 2), (3, 2), (2, 1), (2, 3)}:
        errors.append(f"{C11} §6.2: il disco non è il pixel (2, 2) con i quattro vicini")
    need(errors, C11, "§6.2 quadrato",
         row(errors, C11, sec, "Poligono `(0, 0)`, `(1024, 0)`, `(1024, 1024)`, `(0, 1024)`, immagine 8×8, in entrambi i versi"),
         [f"{len(a)} centri", "`{0, 1, 2, 3}`"])
    need(errors, C11, "§6.2 degenere", row(errors, C11, sec, "Poligono degenere `(0, 0)`, `(512, 512)`, `(1024, 1024)`"),
         [f"{len(deg)} centri"])
    need(errors, C11, "§6.2 feather", row(errors, C11, sec, "Feather `radius` = 1 su un gradino 0 → 1, lontano dai bordi"),
         [", ".join(f"`{frac_text(p)}`" for p in prof), "distanze −3…3"])
    need(errors, C11, "§6.2 stella", row(errors, C11, sec, "Stella satura, `f_sat` = 1, rettangoli da 1×1 a 64×64"),
         ["da 1×1 a 64×64"])
    sec66 = section(text, "### 6.6 Feather (L5 = A, punto 79)", C11, errors)
    need(errors, C11, "§6.6", sec66, ["`k = 3` passate", "interi esatti a 192 bit", "`X_q = m_q·2^149`"])


def check_opacity_text(errors, text, worst):
    sec = section(text, "### 6.5 Edit", C11, errors)
    if worst > Fraction(1, 2**54):
        errors.append(f"{C11} §6.5: errore di fl(1 − α) oltre 2^−54: {float(worst)}")
    need(errors, C11, "§6.5", sec, ["`p₁ + p₂ ≤ 1 + 2^−54`", "il primo f64 sopra 1 è `1 + 2^−52`",
                                     "per esempio `m = 2^−30` dà 1", "48 bit di mantissa ≤ 53"])
    if Fraction(1) + Fraction(1, 2**54) - 1 >= Fraction(1, 2**53):
        errors.append(f"{C11} §6.5: 1 + 2^−54 non si arrotonda a 1")


def check_generators(errors, text, m):
    """Numeri di §2.2, §9.2 (ii), §10.3: geometria della radice, normalità del feather, bkg_cell_px, raggi."""
    sec22 = section(text, "### 2.2 Nodi e ricetta", C11, errors)
    need(errors, C11, "§2.2 radice", row(errors, C11, sec22, "`mask.paint` radice"),
         ["`1 ≤ width ≤ L_ax`", "`1 ≤ height ≤ L_ax`", "`width·height ≤ max_pixels`", "`mask.event_invalid`",
          "`mask.event_limit`"])
    if m["L_ax"] ** 2 <= m["max_pixels"]:
        errors.append(f"{C11} §2.2: il tetto max_pixels non limita width·height")
    sec92 = section(text, "### 9.2 Soglie (ADR-09.b §b.4)", C11, errors)
    low = (1 - U32) ** 6 * Fraction(1, (2 * RHO_MAX + 1) ** 6)
    if not low > Fraction(1, 2**126):
        errors.append(f"{C11} §9.2: il minimo del profilo del feather non è normale")
    need(errors, C11, "§9.2 feather", sec92, ["regola 3 di ADR-09.b §b.3", "`|v − p| ≤ ((1 + u_32)^3 − 1)·p`",
                                              "`|v − p| ≤ ((1 + u_32)^6 − 1)·p`",
                                              "`(1 − u_32)^6·(2ρ_max + 1)^−6` > `2^−126`"])
    c04 = read("docs/contracts/C-04-stelle.md")
    cell = re.search(r"^\| `bkg_cell_px` \| intero `c ∈ \[(\d+), (\d+)\]` \|", c04, re.M)
    if not cell:
        errors.append("docs/contracts/C-04-stelle.md §2.2: riga di `bkg_cell_px` non trovata")
        return
    sec103 = section(text, "### 10.3 Generatori", C11, errors)
    obj = [ln for ln in sec103.split("\n") if ln.startswith("- **`object`**")]
    stars = [ln for ln in sec103.split("\n") if ln.startswith("- **`stars`**")]
    if len(obj) != 1 or len(stars) != 1:
        errors.append(f"{C11} §10.3: voci di `object` o `stars` non uniche")
        return
    need(errors, C11, "§10.3 object", obj[0], [f"`bkg_cell_px` intero in `[{cell.group(1)}, {cell.group(2)}]`",
                                               "`stars.background_not_evaluable`", "`stars.median_sum`",
                                               "maschera d'esclusione del passo 1", "`rho_open` oltre `ρ_max`"])
    need(errors, C11, "§10.3 stars", stars[0], [f"`⌈fl(r_fixed·{Q})⌉` unità", f"`R_max` = {p2(log2_exact(R_MAX))}",
                                                f"`|{Q}·x|`"])
    # i raggi sotto R_max sono interi esatti in f64 e la conversione non perde nulla
    if R_MAX > 2**53:
        errors.append(f"{C11} §10.3: R_max oltre gli interi esatti di f64")


def check_adr10_tests(errors, rows):
    adr_m = section(read(ADR10), "## Maschere (sezione di M3.j, J0)", ADR10, errors)
    m5 = adr_m.split("### m.5 Test")[-1]
    want = set(re.findall(r"T-M3[AJ]-[A-Z]+-\d\d", m5))
    got = set(filter(None, rows.get("ADR-10", ("", ""))[0].split(",")))
    if not want or got != want:
        errors.append(f"{TSV}: riga ADR-10 diversa dai test di ADR-10 §m.5: {sorted(got ^ want)}")
    if "M3j-J2.md" not in rows.get("ADR-10", ("", ""))[1]:
        errors.append(f"{TSV}: riga ADR-10 senza M3j-J2.md (T-M3A-TYP-09)")


def ids_in(s):
    out = set()
    for m in re.finditer(r"T-M3([AJ])-([A-Z]+)-(\d\d)((?:, \d\d)*)", s):
        out.add(f"T-M3{m.group(1)}-{m.group(2)}-{m.group(3)}")
        for extra in re.findall(r"\d\d", m.group(4)):
            out.add(f"T-M3{m.group(1)}-{m.group(2)}-{extra}")
    return out


def check_tests_and_stops(errors, text):
    sec12 = section(text, "## 12. Test pianificati", C11, errors)
    ids12 = [ln.split("|")[1].strip() for ln in sec12.split("\n") if ln.startswith("| T-M3")]
    if len(ids12) != len(set(ids12)):
        errors.append(f"{C11} §12: ID ripetuti")
    verify = {ln.split("|")[1].strip(): ln.split("|")[3] for ln in sec12.split("\n") if ln.startswith("| T-M3")}
    ids12 = set(ids12)
    plan_ids = set(re.findall(r"T-M3J-[A-Z]+-\d\d", read(PLAN)))
    if {i for i in ids12 if i.startswith("T-M3J")} != plan_ids:
        errors.append(f"{C11} §12: ID dei test diversi da {PLAN}: {sorted(plan_ids ^ {i for i in ids12 if i.startswith('T-M3J')})}")
    cats = set(re.findall(r"^\s+([a-z_]+),$", read("src/core/include/astro/error.hpp"), re.M))
    sec102 = section(text, "### 10.2 Stop", C11, errors)
    for ln in sec102.split("\n"):
        if not ln.startswith("| ") or ln.startswith("| Condizione") or ln.startswith("|---"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) != 4:
            errors.append(f"{C11} §10.2: riga con {len(cells)} celle: {ln[:60]}")
            continue
        for c in re.findall(r"`([a-z_]+)`", cells[1]):
            if c not in cats:
                errors.append(f"{C11} §10.2: categoria `{c}` assente da error.hpp")
        for t in ids_in(cells[3]):
            if t not in ids12:
                errors.append(f"{C11} §10.2: test {t} assente da §12")
        if not ids_in(cells[3]):
            errors.append(f"{C11} §10.2: riga senza test: {cells[2]}")
        for code in re.findall(r"`([a-z_]+\.[a-z0-9_.<>]+)`", cells[2]):
            for tid in sorted(ids_in(cells[3])):
                if tid in verify and f"`{code}`" not in verify[tid]:
                    errors.append(f"{C11} §12: lo stop `{code}` di §10.2 manca dalla colonna «Verifica» di {tid}")
    codes = set(re.findall(r"`([a-z_]+\.[a-z0-9_.<>]+)`", sec102))
    for c in ("mask.event_invalid", "mask.event_limit", "mask.cost_limit", "mask.rasterizer_version", "mask.edit_geometry",
              "mask.edit_range", "mask.info", "mask.raster_format", "mask.import_unit", "mask.param.<nome>",
              "mask.ref_not_mask", "mask.policy_missing", "mask.policy_kind", "mask.reorder_source",
              "mask.transform_unsupported", "mask.source_geometry", "mask.source_lineage", "mask.source_variance_absent",
              "mask.input_absent", "mask.asset_digest", "mask.asset_missing", "mask.apply_mismatch.<campo>",
              "var.scope_unknown_input", "var.marginal_input", "var.channel_covariance_absent", "dag.cycle",
              "dag.missing_parent", "input.missing", "op.phase_blocked", "op.linearity_blocked",
              "op.linear_ancestor_missing", "fits.float_scaling", "fits.extension_kind", "fits.int64_scaling",
              "fits.extension_geometry", "fits.extension_encoding", "stars.none_detected", "stars.background_not_evaluable", "stars.median_sum",
              "sched.job_exceeds_budget", "resources.planner_input"):
        if c not in codes:
            errors.append(f"{C11} §10.2: manca lo stop `{c}`")
    sec93 = section(text, "### 9.3 Gate", C11, errors)
    gate = ids_in(sec93.split("; gli altri test")[0])
    if not gate <= ids12:
        errors.append(f"{C11} §9.3: test del gate assenti da §12")
    return ids12, gate


def check_citations(errors, text):
    head = text.split("\n## 1.")[0]
    master = read(MASTER).split("\n")
    cites = {3442: "| C-11 | C | P0 | M3.entry | Maschere |", 4126: "| C-11 | decided_by | ADR-03.b |",
             1550: "### 10.12 C-11", 3236: "| F-POST-08.a.1 |", 1887: "| **F-POST-08** |", 3567: "| G-MASK |",
             2692: "| **M3.j** |", 3805: "| F-POST-08.a.1 | requires_all | F-POST-02.a |",
             3806: "| F-POST-08.a.1 | requires_all | C-11 |", 4409: "| F-POST-08.a.1 | requires_when | F-REG-01 | P-STAR-MASK |",
             4380: "| G-MASK | requires_all | F-POST-08.a.1 |", 866: "### 7.14", 1988: "| Maschera derivata dopo un riordino |",
             2293: "L'editor delle maschere", 2571: "| **ADR-10** |", 2847: "| Semantica delle maschere dopo riordino |"}
    for n, needle in cites.items():
        if not master[n - 1].startswith(needle):
            errors.append(f"{MASTER}:{n}: atteso «{needle}»")
    for n in (3442, 4126, 3236, 1887, 3567, 2692, 4409, 4380, 1988, 2293):
        if f"{n}" not in head:
            errors.append(f"{C11} intestazione: manca la riga {n}")
    if not master[1565].startswith("La maschera di editing non sostituisce") or "righe 1550-1566" not in head:
        errors.append(f"{C11} intestazione: §10.12 non finisce alla riga 1566")
    for rel, n, needle in (("src/core/resources.cpp", 326, "__extension__ typedef unsigned __int128"),
                           ("src/core/master.cpp", 141, "__extension__ typedef unsigned __int128"),
                           ("src/core/fits_header.cpp", 330, 'idx.find("BUNIT")'),
                           ("src/core/fits_header.cpp", 331, "upper("),
                           ("src/core/fits_scan.cpp", 307, 'e.extname != "VARIANCE"'),
                           ("src/core/fits_scan.cpp", 308, '"fits.extension_kind"'),
                           ("src/core/fits_scan.cpp", 348, "bscale != 1.0 || bzero != 0.0"),
                           ("src/core/fits_scan.cpp", 349, '"fits.float_scaling"'),
                           ("src/core/fits_scan.cpp", 342, "bscale != 1.0 || bzero != 0.0"),
                           ("src/core/fits_scan.cpp", 343, '"fits.int64_scaling"'),
                           ("src/core/fits_scan.cpp", 314, "if (e.width() != p.width()"),
                           ("src/core/fits_scan.cpp", 316, '"fits.extension_geometry"'),
                           ("src/core/fits_scan.cpp", 326, '"fits.extension_encoding"'),
                           ("src/core/fits_scan.cpp", 327, '"VARIANCE: BITPIX uguale al tipo dei campioni'),
                           ("plans/M3g.md", 24, "HDU `COVERAGE` nello scrittore e nel lettore FITS"),
                           ("plans/M3d.md", 19, "HDU `CHANCOV`"),
                           ("plans/M3j.md", 38, "| J2, J3, J4, J5a, J5b |"),
                           ("docs/contracts/ADR-03-pixel-maschere.md", 345, "`EXTNAME = 'COVERAGE'`"),
                           ("docs/contracts/ADR-03-pixel-maschere.md", 385, "HDU `COVERAGE` ammesso"),
                           ("docs/contracts/ADR-17-varianza.md", 256, "- FITS: HDU `CHANCOV`")):
        if needle not in read(rel).split("\n")[n - 1]:
            errors.append(f"{rel}:{n}: atteso «{needle}»")
    need(errors, C11, "§6.4", text, ["`resources.cpp:326` e `master.cpp:141`"])
    need(errors, C11, "§8.4", section(text, "### 8.4 Import (L10 = A)", C11, errors),
         ["`fits_header.cpp:330`", "`fits.bunit`", "`fits_scan.cpp:348-349`", "`fits_scan.cpp:307-309`",
          "`fits_scan.cpp:342-343`", "`fits_scan.cpp:314-327`",
          "`fits.float_scaling`", "`fits.extension_kind`", "`mask.param.declared_unit`"])
    need(errors, PLAN, "riga 38 (J2)", read(PLAN).split("\n")[37],
         ["M3.g (lettore di `COVERAGE`, `plans/M3g.md:24`)", "M3.d (lettore di `CHANCOV`, T-M3C-VAR-05, `plans/M3d.md:19`)"])
    need(errors, C11, "§7", section(text, "## 7. Maschere, metadati e bordi", C11, errors),
         ["`fits.float_scaling`, `fits_scan.cpp:348-349`", "`fits.extension_kind`, `fits_scan.cpp:307-309`",
          "`fits.int64_scaling`, `fits_scan.cpp:342-343`", "`fits.extension_encoding`, `fits_scan.cpp:314-327`",
          "`ADR-03-pixel-maschere.md:345` e `385`", "`ADR-17-varianza.md:256`", "Limite del codice attuale, non regola"])
    need(errors, C11, "§10.2", section(text, "### 10.2 Stop", C11, errors), ["`fits_scan.cpp:348-349` e `307-309`"])
    need(errors, C11, "§11.3", section(text, "### 11.3 `mask.apply`", C11, errors),
         ["coppia con `inv_y[c] ≠ 0` o `inv_y[d] ≠ 0`: `NaN`", "`g_c = fl(a + fl(b·J_p[c][c]))`",
          "`Var(y_c) = fl(fl(g_c·Var(x_c))·g_c)`", "`Cov(y_c, y_d) = +0` con `x` `independent`",
          "`fl(fl(g_c·Cov(x_c, x_d))·g_d)`", "`Cov(y_c, y_d)` con `c ≠ d` del caso per righe", "`(t₁ + t₂) + t₃`",
          "ogni altro errore sui parametri",
          "il piano `c` di `z` è invalido se esiste `d` con `J_p[c][d] ≠ 0` e `x_d` invalido",
          "con i soli termini il cui coefficiente di `J_y` è non nullo (somma vuota `+0`)",
          "`T[c][e]` si calcola per `c` valido in `y` ed `e` valido in `x`",
          "trattando `inv_z[c]` come invalido nella chiamata alla primitiva di §11.2", "nessun `0·NaN`"])
    need(errors, C11, "§12 T-M3J-APPLY-01", row(errors, C11, section(text, "## 12. Test pianificati", C11, errors),
                                                "T-M3J-APPLY-01"),
         ["`J_p` non diagonale con un piano invalido in `x`", "riga di `J_p` lo coinvolge invalido",
          "riga non lo coinvolge finito, senza `0·NaN`", "`rgb` `marginal` senza blocco, `J_p` diagonale e un piano invalido"])
    need(errors, C11, "§12 T-M3J-TYPE-01", row(errors, C11, section(text, "## 12. Test pianificati", C11, errors),
                                               "T-M3J-TYPE-01"),
         ["raster ben formato con HDU `INVALID`, `VARIANCE`, `COVERAGE` o `CHANCOV`", "`EXTNAME = 'FOO'` (`fits.extension_kind`)"])
    adr_m = section(read(ADR10), "## Maschere (sezione di M3.j, J0)", ADR10, errors)
    if "riga 2571" not in adr_m:
        errors.append(f"{ADR10} «Maschere»: manca la riga 2571 del piano")
    if "| **M3.j** |" not in read("plans/M3.md").split("\n")[86] or "`plans/M3.md` riga 87" not in text:
        errors.append(f"{C11} §9.3: riga 87 di plans/M3.md")


def trace_ids(args):
    try:
        out = subprocess.run([sys.executable, "-S", "tools/trace.py"] + args, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"c11_conti: trace.py {' '.join(args)} fallito: {exc}")
    return out.stdout.split()


def load_tsv(errors, rel):
    rows = {}
    for n, ln in enumerate(read(rel).split("\n"), 1):
        if not ln.strip() or ln.startswith("#"):
            continue
        c = ln.split("\t")
        if len(c) != 3:
            errors.append(f"{rel}:{n}: {len(c)} colonne")
            continue
        if c[0] in rows:
            errors.append(f"{rel}:{n}: ID ripetuto {c[0]}")
        rows[c[0]] = (c[1], c[2])
    return rows


def check_map(errors, ids12, gate):
    universe = set(trace_ids(["ids", "--stage", "M3"]))
    stage = trace_ids(["ids", "--stage", "M3.j"])
    want = set()
    for i in stage + ["G-MASK"]:
        want |= (set(trace_ids(["prereqs", i])) & universe) | {i}
    first = read(TSV).split("\n")[0]
    if first != "# ID del piano\ttest ctest (token T-XXXX-NN o nome completo, separati da virgola)\trecord di evidenza":
        errors.append(f"{TSV}: intestazione diversa dalle altre mappe")
    rows = load_tsv(errors, TSV)
    if set(rows) != want:
        errors.append(f"{TSV}: righe diverse dalla chiusura dei prerequisiti: {sorted(set(rows) ^ want)}")
    a, b = load_tsv(errors, "tests/trace/M3a.tsv"), load_tsv(errors, "tests/trace/M3b.tsv")
    own = {"F-POST-08.a.1", "G-MASK", "M3.j", "C-11", "ADR-03.b", "ADR-10", "ADR-17.b"}
    for i, (tok, rec) in rows.items():
        if i in own:
            continue
        src = b.get(i) or a.get(i) or ("", "")
        if (tok, rec) != src:
            errors.append(f"{TSV}: riga {i} diversa da M3b/M3a")
    tok = lambda i: set(filter(None, rows.get(i, ("", ""))[0].split(",")))
    if tok("F-POST-08.a.1") != ids12:
        errors.append(f"{TSV}: F-POST-08.a.1 non elenca esattamente i test di C-11 §12")
    if not gate <= tok("G-MASK") <= ids12:
        errors.append(f"{TSV}: G-MASK non contiene il gate di §9.3 o cita test fuori da §12")
    for i in ("C-11", "ADR-10", "ADR-17.b"):
        if not tok(i) or not tok(i) <= ids12:
            errors.append(f"{TSV}: riga {i} vuota o con test fuori da §12")
    if tok("ADR-03.b") != set(filter(None, b["ADR-03.b"][0].split(","))) | {"T-M3A-TYP-09", "T-M3A-TYP-10"}:
        errors.append(f"{TSV}: ADR-03.b non è M3b più T-M3A-TYP-09 e 10")
    check_adr10_tests(errors, rows)
    if rows.get("M3.j", ("x", ""))[0]:
        errors.append(f"{TSV}: la riga aggregata M3.j deve avere token vuoti")
    return len(rows)


def check_misc(errors):
    chk = read("tools/check.sh")
    if '"M3.j:tests/trace/M3j.tsv:trace-check-m3j.txt"' not in chk:
        errors.append("tools/check.sh: manca la mappa di M3.j nel passo trace")
    if "[C-11-maschere.md](C-11-maschere.md)" not in read("docs/contracts/README.md"):
        errors.append("docs/contracts/README.md: manca C-11")
    lac = read(LACUNE)
    for lid in ("L1", "L1-R", "L2", "L4", "L5", "L7", "L8", "L9", "L10", "L11", "L13", "L13-P", "L15"):
        hdr = re.search(rf"^#+ {re.escape(lid)}\. .*\n\n\*\*Stato: DECISA dal coordinatore\*\* \([^)]*punto 79\): ", lac, re.M)
        if not hdr:
            errors.append(f"{LACUNE}: {lid} senza esito del punto 79")
    if not lac.split("\n")[2].startswith("Stato: **DECISE**"):
        errors.append(f"{LACUNE}: riga di stato non aggiornata")
    adr_m = section(read(ADR10), "## Maschere (sezione di M3.j, J0)", ADR10, errors)
    if "(C-11-maschere.md)" not in adr_m:
        errors.append(f"{ADR10} «Maschere»: rinvio a C-11 mancante")
    l5 = section(lac, "## L5. Metodo e profilo del feather", LACUNE, errors)
    if "col punto 66 conta come base" not in l5 or "senza aspettare il Gate M3.k" not in l5:
        errors.append(f"{LACUNE} L5: opzione B non corretta col punto 66")


def report(m, prof, worst):
    yield f"L_ax = {m['L_ax']}, centro massimo = {m['centre_max']} unità, D_max = 2^{log2_exact(m['D_max'])}"
    yield f"X_max = 2^{log2_exact(m['X_max'])}, Z_max = 2^{log2_exact(m['Z_max'])}, Y_max = 2^{log2_exact(m['Y_max'])}"
    yield f"byte per punto = {m['point_bytes']}, P_max·byte = {m['points_bytes']}, resto = {m['rest_bytes']}"
    yield f"feather su 2^28 pixel = {m['feather_cost']}, larghezza morfologica = {m['morph_width']}, ρ ≤ {m['rho_morph']}"
    yield f"N = {m['N']}, parametri della catena = {m['chain_bytes']} byte, S_fe = 2^{log2_exact(m['S_fe'])}"
    yield f"profilo del feather r = 1: {', '.join(frac_text(p) for p in prof)}"
    yield f"errore massimo di fl(1 − α), α < 1/2, sul campione = {float(worst)!r}"


def main(argv):
    m = model()
    errors = []
    prof = feather_checks(errors)
    worst = f64_checks(errors)
    for line in report(m, prof, worst):
        print(line)
    if "--print" in argv:
        return
    text = read(C11)
    raster_checks(errors, m)
    star_checks(errors)
    check_limits(errors, text, m)
    check_examples(errors, text, prof)
    check_opacity_text(errors, text, worst)
    check_generators(errors, text, m)
    ids12, gate = check_tests_and_stops(errors, text)
    check_citations(errors, text)
    n = check_map(errors, ids12, gate)
    check_misc(errors)
    if errors:
        sys.exit("c11_conti:\n" + "\n".join(errors))
    print(f"c11_conti: tutti i valori coincidono ({len(ids12)} test, {n} righe di mappa)")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"c11_conti: errore inatteso: {type(e).__name__}: {e}")
