#!/usr/bin/env python3 -S
"""Verifiche numeriche di G-PSF (docs/contracts/C-04-stelle.md, §4.5, §6.7, §9.3, §14).

Ogni sezione ricalcola i numeri che il contratto marca «(V, `<sezione>`)» e li confronta col letterale scritto nel
tratto che li dichiara (dalla marca al «Fatto» seguente della stessa riga) (`vcheck` di c04_numerics: mezza unità dell'ultima cifra; `ucheck` e `lcheck` per i letterali
scritti come «al più» e «almeno», entro un'unità dell'ultima cifra); i controlli di disuguaglianza usano `check`. Uscita 1 con la diagnosi se un controllo non torna. Solo libreria standard, f64. Le simulazioni Monte Carlo
usano un generatore per realizzazione, col seed ricavato da SHA-256 dell'etichetta del lavoro e dell'indice (`seeded`),
e il numero di realizzazioni è scritto nella sezione: l'uscita è deterministica, anche con più processi.

Il modello delle simulazioni è quello del prodotto (C-04 §6.7): per ogni stella centro, flusso e fondo locale liberi,
forma `(A, B, C₂[, γ])` comune, minimi quadrati pesati con Levenberg–Marquardt e complemento di Schur. Dove è scritto
«campionato», il profilo è valutato con la regola di quadratura indicata sia nei dati sia nel fit (modello coerente).

Sezioni (tempo indicativo):
  const      quantili e costanti di §6.7 e §9.3 (< 1 s)
  fisher     σ di forma per stella per unità di SNR, costo del fondo libero e di γ libera (≈ 2 s)
  nuisance   risposta della forma a costante, gradiente e curvatura del fondo (≈ 1 s)
  joint      Monte Carlo del fit congiunto, P-GAUSS: bias, correzione, efficienza, criterio di PSF-01 (≈ 90 s)
  jointm     lo stesso per P-MOFFAT con γ libera (≈ 70 s)
  perstar    alternativa «fit per stella e media pesata» sugli stessi dati (≈ 70 s)
  crowd      estensione della componente e bound di livello; ali dei vicini; vicino dentro lo stampo (≈ 10 s)
  undet      sorgenti non rilevate: media nulla e varianza contro ν²·ε_max (≈ 5 s)
  field      variabilità sul campo: costanti geometriche e livello del test (≈ 70 s)
  fieldrad   potenza del test per una variazione radiale della FWHM (≈ 60 s)
  fieldlin   potenza del test per un gradiente della FWHM (≈ 60 s)
  psf01      K di PSF-01, PSF-03 e PSF-05 dalla binomiale esatta (< 5 s)
  margin     varianti al margine di PSF-01 e dominio delle configurazioni di PSF-05 (≈ 30 s)

Uso: python3 -S tools/c04_psf.py [sezione ...]   (senza argomenti: tutte, circa 8 minuti con 6 processi;
ogni sezione da sola resta sotto i 3 minuti)
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import math
import os
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c04_numerics as base

check = base.check
vcheck = base.vcheck


def _bound_check(value, lit, anchor, upper):
    """Letterale scritto come maggiorante («al più») o minorante («almeno»): deve stare nel tratto che segue l'àncora
    (fino al «Fatto» successivo), dalla parte giusta del valore ed entro un'unità dell'ultima cifra scritta."""
    rows = [seg for seg in base.segments(anchor) if lit in seg]
    if not rows:
        base.FAILS.append(f"letterale {lit!r} non trovato in una riga con {anchor!r}")
        return
    want, tol = base.parse_literal(lit)
    unit = 2.0 * tol
    ok = (want - unit < value <= want * (1.0 + 1e-12)) if upper else (want * (1.0 - 1e-12) <= value < want + unit)
    if not ok:
        base.FAILS.append(f"{anchor}: calcolato {value!r}, scritto {'al più' if upper else 'almeno'} {lit}")


def ucheck(value, lit, anchor):
    _bound_check(value, lit, anchor, True)


def lcheck(value, lit, anchor):
    _bound_check(value, lit, anchor, False)
K_FWHM_G = 2.3548200450309493
GAMMA_MAX = 2.0 / 3.0


# --- algebra piccola ---------------------------------------------------------------------------------------------
def solve_multi(a, rhs):
    """Risolve a·X = rhs (rhs: lista di colonne) con eliminazione di Gauss e pivoting parziale."""
    n = len(a)
    k = len(rhs)
    m = [a[i][:] + [rhs[c][i] for c in range(k)] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if m[p][c] == 0.0:
            raise ZeroDivisionError("matrice singolare")
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        for r in range(c + 1, n):
            f = m[r][c] / piv
            if f != 0.0:
                rowr = m[r]
                rowc = m[c]
                for j in range(c, n + k):
                    rowr[j] -= f * rowc[j]
    out = []
    for c in range(k):
        x = [0.0] * n
        for r in range(n - 1, -1, -1):
            x[r] = (m[r][n + c] - sum(m[r][j] * x[j] for j in range(r + 1, n))) / m[r][r]
        out.append(x)
    return out


def inverse(a):
    n = len(a)
    cols = solve_multi(a, [[1.0 if i == j else 0.0 for i in range(n)] for j in range(n)])
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def matvec(a, x):
    return [sum(r[j] * x[j] for j in range(len(x))) for r in a]


def quad(a, x, y):
    return sum(x[i] * a[i][j] * y[j] for i in range(len(x)) for j in range(len(y)))


def seeded(tag, index):
    """Generatore della realizzazione `index` del lavoro `tag`: seed = primi 8 byte di SHA-256("tag:index")."""
    return random.Random(int.from_bytes(hashlib.sha256(f"{tag}:{index}".encode("utf-8")).digest()[:8], "big"))


# --- esecuzione in parallelo, deterministica ------------------------------------------------------------------------
def pmap(func, jobs):
    """Applica `func` ai lavori nell'ordine dato; con più processi il risultato non cambia (ogni lavoro porta il suo
    seed). Processi: variabile C04_PSF_WORKERS, altrimenti min(6, CPU/2); 1 = in serie."""
    try:
        workers = int(os.environ.get("C04_PSF_WORKERS", "0"))
    except ValueError:
        sys.exit("c04_psf: C04_PSF_WORKERS non è un intero")
    if workers <= 0:
        workers = max(1, min(6, (os.cpu_count() or 2) // 2))
    if workers == 1 or len(jobs) < 2:
        return [func(j) for j in jobs]
    import multiprocessing
    ctx = multiprocessing.get_context("fork")
    with ctx.Pool(workers) as pool:
        return pool.map(func, jobs, chunksize=max(1, len(jobs) // (8 * workers)))


# --- profili -----------------------------------------------------------------------------------------------------
def rule_points(n):
    """Regola di Gauss–Legendre a n nodi per asse sul pixel: lista di (ox, oy, peso), pesi a somma 1."""
    if n == 1:
        return [(0.0, 0.0, 1.0)]
    nodes = base.gl_nodes(n)
    return [(0.5 * xn, 0.5 * yn, 0.25 * wx * wy) for xn, wx in nodes for yn, wy in nodes]


def lam_of_fwhm(fam, gamma, fwhm):
    if fam == "g":
        return 8.0 * math.log(2.0) / fwhm ** 2
    if gamma == 0.0:
        return 4.0 * math.log(2.0) / fwhm ** 2
    return 4.0 * (2.0 ** gamma - 1.0) / (gamma * fwhm ** 2)


def kf_of(fam, gamma):
    if fam == "g":
        return 2.0 * math.sqrt(2.0 * math.log(2.0))
    if gamma == 0.0:
        return 2.0 * math.sqrt(math.log(2.0))
    return 2.0 * math.sqrt((2.0 ** gamma - 1.0) / gamma)


def shape_from(fam, gamma, fwhm, e1=0.0, e2=0.0):
    """(A, B, C₂) con FWHM equivalente `fwhm` e componenti (e₁, e₂): e₁ = (C₂ − A)/(A + C₂), e₂ = −2B/(A + C₂)."""
    lam = lam_of_fwhm(fam, gamma, fwhm)
    ee = e1 * e1 + e2 * e2
    t = 2.0 * lam / math.sqrt(1.0 - ee)          # A + C₂, da D = (t/2)²(1 − |e|²) = lam²
    return [0.5 * t * (1.0 - e1), -0.5 * t * e2, 0.5 * t * (1.0 + e1)]


def profile_rows(fam, pts, rule, x0, y0, sa, sb, sc, g, hess):
    """Per pixel: [P, Px, Py, PA, PB, PC, Pg, Pxx, Pxy, Pyy] del profilo integrato con `rule`
    (derivate rispetto a x₀, y₀, A, B, C₂, γ; derivate seconde rispetto al centro se `hess`)."""
    d = sa * sc - sb * sb
    ca = sc / (2.0 * d)
    cb = -sb / d
    cc = sa / (2.0 * d)
    out = []
    exp = math.exp
    if fam == "g":
        c0 = math.sqrt(d) / (2.0 * math.pi)
        for px, py in pts:
            p0 = p1 = p2 = p3 = p4 = p5 = p7 = p8 = p9 = 0.0
            for ox, oy, w in rule:
                dx = px + ox - x0
                dy = py + oy - y0
                u = sa * dx + sb * dy
                v = sb * dx + sc * dy
                p = w * c0 * exp(-0.5 * (u * dx + v * dy))
                p0 += p
                p1 += p * u
                p2 += p * v
                p3 += p * (ca - 0.5 * dx * dx)
                p4 += p * (cb - dx * dy)
                p5 += p * (cc - 0.5 * dy * dy)
                if hess:
                    p7 += p * (u * u - sa)
                    p8 += p * (u * v - sb)
                    p9 += p * (v * v - sc)
            out.append([p0, p1, p2, p3, p4, p5, 0.0, p7, p8, p9])
        return out
    log1p = math.log1p
    if g > 0.0:
        c0 = (1.0 - g) * math.sqrt(d) / math.pi
        gl = -1.0 / (1.0 - g)
    else:
        c0 = math.sqrt(d) / math.pi
        gl = -1.0
    for px, py in pts:
        p0 = p1 = p2 = p3 = p4 = p5 = p6 = p7 = p8 = p9 = 0.0
        for ox, oy, w in rule:
            dx = px + ox - x0
            dy = py + oy - y0
            u = sa * dx + sb * dy
            v = sb * dx + sc * dy
            q = u * dx + v * dy
            if g > 0.0:
                t = 1.0 + g * q
                lt = log1p(g * q)
                p = w * c0 * exp(-lt / g)
                it = 1.0 / t
                if g * q >= 2.0 ** -10:
                    dg = gl + lt / (g * g) - q * it / g
                else:
                    dg = gl + q * q * (0.5 - g * q * (2.0 / 3.0 - 0.75 * g * q))
            else:
                p = w * c0 * exp(-q)
                it = 1.0
                dg = gl + 0.5 * q * q
            p0 += p
            p1 += p * 2.0 * u * it
            p2 += p * 2.0 * v * it
            p3 += p * (ca - dx * dx * it)
            p4 += p * (cb - 2.0 * dx * dy * it)
            p5 += p * (cc - dy * dy * it)
            p6 += p * dg
            if hess:
                k2 = 4.0 * (1.0 + g) * it * it
                p7 += p * (k2 * u * u - 2.0 * sa * it)
                p8 += p * (k2 * u * v - 2.0 * sb * it)
                p9 += p * (k2 * v * v - 2.0 * sc * it)
        out.append([p0, p1, p2, p3, p4, p5, p6, p7, p8, p9])
    return out


def stamp_points(ax, ay, half):
    return [(ax + i, ay + j) for j in range(-half, half + 1) for i in range(-half, half + 1)]


class Star:
    __slots__ = ("pts", "x", "w", "nu", "pos")

    def __init__(self, pts, x, w, nu, pos=(0.0, 0.0)):
        self.pts = pts          # pixel dello stampo
        self.x = x              # campioni
        self.w = w              # pesi 1/v
        self.nu = nu            # [x₀, y₀, F, b]
        self.pos = pos          # posizione sul campo normalizzata (ξ, η)


def blocks(fam, rule, star, nu, th, free_g, want_bias=False):
    """Blocchi normali di una stella al punto (nu, th): χ², H (4+p)×(4+p), gradiente JᵀW r, e, a richiesta, il vettore
    JᵀW m del bias da parametri incidentali, m_p = tr(Σ_nn·∂²μ_p/∂n∂n) con Σ_nn = H_nn⁻¹ (condizionata a θ)."""
    x0, y0, flux, bkg = nu
    g = th[3] if fam == "m" else 0.0
    rows = profile_rows(fam, star.pts, rule, x0, y0, th[0], th[1], th[2], g, want_bias)
    npar = 4 + (4 if (fam == "m" and free_g) else 3)
    h = [[0.0] * npar for _ in range(npar)]
    grad = [0.0] * npar
    chi2 = 0.0
    xs = star.x
    ws = star.w
    jr = []
    for k, r in enumerate(rows):
        j = [flux * r[1], flux * r[2], r[0], 1.0, flux * r[3], flux * r[4], flux * r[5]]
        if npar == 8:
            j.append(flux * r[6])
        res = xs[k] - bkg - flux * r[0]
        w = ws[k]
        chi2 += w * res * res
        wr = w * res
        for a in range(npar):
            ja = j[a]
            grad[a] += ja * wr
            wja = w * ja
            ha = h[a]
            for b2 in range(a, npar):
                ha[b2] += wja * j[b2]
        if want_bias:
            jr.append(j)
    for a in range(npar):
        for b2 in range(a):
            h[a][b2] = h[b2][a]
    bias = None
    if want_bias:
        snn = inverse([row[:4] for row in h[:4]])
        bias = [0.0] * npar
        for k, r in enumerate(rows):
            mp = flux * (snn[0][0] * r[7] + 2.0 * snn[0][1] * r[8] + snn[1][1] * r[9]) \
                + 2.0 * (snn[0][2] * r[1] + snn[1][2] * r[2])
            wm = ws[k] * mp
            j = jr[k]
            for a in range(npar):
                bias[a] += j[a] * wm
    return chi2, h, grad, bias


def reduce_star(h, grad, lam, dn, extra=None):
    """Complemento di Schur di una stella: X = (H_nn + λD²)⁻¹H_nθ, x_g = (H_nn + λD²)⁻¹g_n, S_i, s_i (e la riduzione
    di un vettore in più, per il bias)."""
    npar = len(h)
    p = npar - 4
    hnn = [[h[a][b2] + (lam * dn[a] * dn[a] if a == b2 else 0.0) for b2 in range(4)] for a in range(4)]
    cols = [[h[a][4 + c] for a in range(4)] for c in range(p)] + [grad[:4]]
    if extra is not None:
        cols.append(extra[:4])
    sol = solve_multi(hnn, cols)
    xt = sol[:p]                     # xt[c][a] = X[a][c]
    xg = sol[p]
    s = [[h[4 + a][4 + c] - sum(h[4 + a][n] * xt[c][n] for n in range(4)) for c in range(p)] for a in range(p)]
    sg = [grad[4 + a] - sum(h[4 + a][n] * xg[n] for n in range(4)) for a in range(p)]
    se = None
    if extra is not None:
        xe = sol[p + 1]
        se = [extra[4 + a] - sum(h[4 + a][n] * xe[n] for n in range(4)) for a in range(p)]
    return xt, xg, s, sg, se


class FitResult:
    __slots__ = ("ok", "reason", "th", "nus", "chi2", "iters", "s_i", "g_i", "cov", "bias", "free_g", "hs", "xts")


def in_domain(fam, th, fmin, fmax):
    sa, sb, sc = th[0], th[1], th[2]
    d = sa * sc - sb * sb
    if sa <= 0.0 or d <= 0.0:
        return False
    g = th[3] if fam == "m" else 0.0
    tr = sa + sc
    disc = math.sqrt(max(0.0, 0.25 * tr * tr - d))
    lmax = 0.5 * tr + disc
    lmin = 0.5 * tr - disc
    kf = kf_of(fam, g)
    fwhm_min = kf / math.sqrt(lmax) if fam == "m" else kf / math.sqrt(lmax)
    fwhm_max = kf / math.sqrt(lmin)
    return fwhm_min >= fmin and fwhm_max <= fmax


EPS_DECR = 1e-12


def joint_fit(fam, rule, stars, th0, fmin, fmax, max_iter=200, want_bias=True, eps_decr=EPS_DECR, design=None, fix_g=False):
    """Fit congiunto di C-04 §6.7: per stella (x₀, y₀, F, b). Senza `design`: forma comune θ = (A, B, C₂[, γ]).
    Con `design` = [φ(i)]: modello di campo q_i = Σ_k φ_k(i)·c_k su q = (ln FWHM_eq, e₁, e₂[, γ]), θ_i = θ(q_i), e
    `th0` è la forma comune di partenza. Levenberg–Marquardt con complemento di Schur.
    Arresto sul decremento di Newton Λ² = gᵀH⁻¹g ≤ eps_decr al punto corrente; passo accettato se
    χ²_t ≤ χ²·(1 + (n + 4)·2⁻⁵²). Forma comune: `γ` (solo P-MOFFAT) proiettata su [0, 2/3], e con γ = 0 attivo la
    forma libera è (A, B, C₂). Modello di campo: passo rifiutato se la forma di una stella esce dal dominio;
    `fix_g` tiene γ fissa al valore iniziale."""
    res = FitResult()
    n = len(stars)
    p = 4 if fam == "m" else 3
    nb = len(design[0]) if design else 1
    phis = design if design else [[1.0]] * n
    if design and fix_g and fam == "m":
        raise ValueError("modello di campo con γ fissa: non previsto nelle verifiche")
    coef = (q_of(fam, th0) if design else th0[:]) + [0.0] * ((nb - 1) * p)          # c_k,a in posizione k·p + a
    tjac = [None] * n
    nus = [s.nu[:] for s in stars]
    npix = sum(len(s.pts) for s in stars)
    slack = 1.0 + (npix + 4) * 2.0 ** -52
    res.ok = False
    res.reason = None
    res.iters = 0

    def shapes(cf):
        lin = [[sum(phis[i][k] * cf[k * p + a] for k in range(nb)) for a in range(p)] for i in range(n)]
        if not design:
            return lin
        out = []
        for i in range(n):
            if lin[i][1] ** 2 + lin[i][2] ** 2 >= 1.0:
                return None
            out.append(theta_of_q(fam, lin[i]))
            tjac[i] = theta_jac(fam, lin[i])
        return out

    def domain_ok(ths):
        if ths is None:
            return False
        for th_i in ths:
            if fam == "m" and not (0.0 <= th_i[3] <= GAMMA_MAX):
                return False
            if not in_domain(fam, th_i, fmin, fmax):
                return False
        return True

    ths = shapes(coef)
    if not domain_ok(ths):
        res.reason = "invalid_start"
        return res

    def evaluate(ths_c, nus_c):
        tot = 0.0
        hs = []
        gs = []
        for i in range(n):
            c2, h, g, _ = blocks(fam, rule, stars[i], nus_c[i], ths_c[i], True)
            tot += c2
            hs.append(h)
            gs.append(g)
        return tot, hs, gs

    def to_q(s, sg, tj):
        st = [[sum(s[a][b2] * tj[b2][c] for b2 in range(p)) for c in range(p)] for a in range(p)]
        return ([[sum(tj[b2][a] * st[b2][c] for b2 in range(p)) for c in range(p)] for a in range(p)],
                [sum(tj[b2][a] * sg[b2] for b2 in range(p)) for a in range(p)])

    def reduce_all(hs, gs, lam, dn, dcf, free, jacs):
        """Riduzione nell'ordine della lista sui coefficienti liberi `free` (indici k·p + a): S + λD², s, Σ g_nᵀx_g."""
        nf = len(free)
        ssum = [[0.0] * nf for _ in range(nf)]
        sgsum = [0.0] * nf
        red = []
        dec = 0.0
        for i in range(n):
            xt, xg, s, sg, _ = reduce_star(hs[i], gs[i], lam, dn[i])
            red.append((xt, xg))
            dec += sum(gs[i][a] * xg[a] for a in range(4))
            phi = phis[i]
            if design:
                s, sg = to_q(s, sg, jacs[i])
            for a, fa in enumerate(free):
                ka, aa = divmod(fa, p)
                wa = phi[ka]
                sgsum[a] += wa * sg[aa]
                ra = ssum[a]
                sa_row = s[aa]
                for c, fc in enumerate(free):
                    kc, ac = divmod(fc, p)
                    ra[c] += wa * phi[kc] * sa_row[ac]
        for a, fa in enumerate(free):
            ssum[a][a] += lam * dcf[fa] ** 2
        return red, ssum, sgsum, dec

    chi2, hs, gs = evaluate(ths, nus)
    dn = [[math.sqrt(h[a][a]) for a in range(4)] for h in hs]
    jac_cur = tjac[:]

    def diag_q(i, a):
        if not design:
            return hs[i][4 + a][4 + a]
        tj = jac_cur[i]
        return sum(tj[b2][a] * hs[i][4 + b2][4 + c] * tj[c][a] for b2 in range(p) for c in range(p))

    dcf = [math.sqrt(sum(phis[i][k] ** 2 * diag_q(i, a) for i in range(n))) for k in range(nb) for a in range(p)]
    zero_n = [[0.0] * 4 for _ in range(n)]
    lam = 1e-3
    it = 0
    all_free = [k * p + a for k in range(nb) for a in range(p) if not (fix_g and fam == "m" and a == 3)]
    free = all_free
    try:
        while True:
            free = all_free
            if fam == "m" and nb == 1 and not fix_g:
                # γ sul bordo con lo score che spinge fuori resta fissa (vincolo attivo)
                gsum = sum(reduce_star(hs[i], gs[i], 0.0, zero_n[i])[3][3] for i in range(n))
                if (coef[3] <= 0.0 and gsum < 0.0) or (coef[3] >= GAMMA_MAX and gsum > 0.0):
                    free = [0, 1, 2]
            _, s0, sg0, dec = reduce_all(hs, gs, 0.0, zero_n, dcf, free, jac_cur)
            d0 = solve_multi(s0, [sg0])[0]
            decr = dec + sum(sg0[a] * d0[a] for a in range(len(free)))
            if decr <= eps_decr:
                break
            it += 1
            if it > max_iter or lam > 1e10:
                res.reason = "not_converged"
                res.iters = it
                return res
            red, sl, sgl, _ = reduce_all(hs, gs, lam, dn, dcf, free, jac_cur)
            dfree = solve_multi(sl, [sgl])[0]
            dcoef = [0.0] * len(coef)
            for a, fa in enumerate(free):
                dcoef[fa] = dfree[a]
            coef_t = [coef[k] + dcoef[k] for k in range(len(coef))]
            if fam == "m" and nb == 1:
                coef_t[3] = min(GAMMA_MAX, max(0.0, coef_t[3]))
                dcoef[3] = coef_t[3] - coef[3]
            jac_keep = tjac[:]
            ths_t = shapes(coef_t)
            okdom = domain_ok(ths_t)
            jac_t = tjac[:]
            tjac[:] = jac_keep
            nus_t = []
            if okdom:
                for i in range(n):
                    xt, xg = red[i]
                    dth_i = [ths_t[i][a] - ths[i][a] for a in range(p)]
                    nt = [nus[i][a] + xg[a] - sum(xt[c][a] * dth_i[c] for c in range(p)) for a in range(4)]
                    if nt[2] <= 0.0 or abs(nt[0] - stars[i].nu[0]) > 0.5 * fmax or abs(nt[1] - stars[i].nu[1]) > 0.5 * fmax:
                        okdom = False
                        break
                    nus_t.append(nt)
            if not okdom:
                lam *= 10.0
                continue
            chi2_t, hs_t, gs_t = evaluate(ths_t, nus_t)
            if chi2_t <= chi2 * slack:
                coef, ths, nus, chi2, hs, gs = coef_t, ths_t, nus_t, chi2_t, hs_t, gs_t
                jac_cur = jac_t
                lam /= 10.0
            else:
                lam *= 10.0
    except ZeroDivisionError:
        res.reason = "degenerate"
        res.iters = it
        return res
    res.iters = it
    res.th = coef
    res.nus = nus
    res.chi2 = chi2
    free_g = fam == "m" and (3 in free)
    res.free_g = free_g
    if fam == "m" and nb == 1 and coef[3] >= GAMMA_MAX:
        res.reason = "bound_reached"
        return res
    pf = 4 if free_g else 3
    nf = len(free)
    s_tot = [[0.0] * nf for _ in range(nf)]
    bsum = [0.0] * nf
    res.s_i = []
    res.g_i = []
    res.hs = []
    res.xts = []
    for i in range(n):
        c2, h, g, bias = blocks(fam, rule, stars[i], nus[i], ths[i], free_g, want_bias)
        xt, xg, s, sg, se = reduce_star(h, g, 0.0, [0.0] * 4, bias)
        res.s_i.append(s)
        res.g_i.append(sg)
        res.hs.append(h)
        res.xts.append(xt)
        phi = phis[i]
        if design:
            s, se = to_q(s, se if want_bias else [0.0] * p, jac_cur[i])
        for a, fa in enumerate(free):
            ka, aa = divmod(fa, p)
            if want_bias:
                bsum[a] += phi[ka] * se[aa]
            for c, fc in enumerate(free):
                kc, ac = divmod(fc, p)
                s_tot[a][c] += phi[ka] * phi[kc] * s[aa][ac]
    try:
        res.cov = inverse(s_tot)
    except ZeroDivisionError:
        res.reason = "degenerate"
        return res
    res.bias = [-0.5 * v for v in matvec(res.cov, bsum)] if want_bias else None
    if nb == 1:
        res.th = coef[:pf] if fam == "g" or free_g else coef[:4]
    res.ok = True
    return res


def q_of(fam, th):
    """Grandezze di forma pubblicate: (ln FWHM_eq, e₁, e₂[, γ])."""
    sa, sb, sc = th[0], th[1], th[2]
    g = th[3] if (fam == "m" and len(th) > 3) else 0.0
    d = sa * sc - sb * sb
    out = [math.log(kf_of(fam, g)) - 0.25 * math.log(d), (sc - sa) / (sa + sc), -2.0 * sb / (sa + sc)]
    if fam == "m" and len(th) > 3:
        out.append(g)
    return out


def q_jac(fam, th, pf):
    """Jacobiana ∂q/∂θ per differenze centrali (solo per le verifiche; il prodotto usa le derivate analitiche)."""
    nq = pf
    jac = [[0.0] * pf for _ in range(nq)]
    for a in range(pf):
        hstep = 1e-6 * (abs(th[a]) + 1e-3)
        tp = th[:]
        tm = th[:]
        tp[a] += hstep
        tm[a] -= hstep
        qp = q_of(fam, tp)
        qm = q_of(fam, tm)
        for k in range(nq):
            jac[k][a] = (qp[k] - qm[k]) / (2.0 * hstep)
    return jac


def theta_of_q(fam, q):
    """θ = (A, B, C₂[, γ]) da q = (ln FWHM_eq, e₁, e₂[, γ]): √D = k_F(γ)²·e^{−2t}, A + C₂ = 2√D/√(1 − |e|²)."""
    g = q[3] if (fam == "m" and len(q) > 3) else 0.0
    lam = kf_of(fam, g) ** 2 * math.exp(-2.0 * q[0])
    t = 2.0 * lam / math.sqrt(1.0 - q[1] * q[1] - q[2] * q[2])
    out = [0.5 * t * (1.0 - q[1]), -0.5 * t * q[2], 0.5 * t * (1.0 + q[1])]
    if fam == "m" and len(q) > 3:
        out.append(g)
    return out


def theta_jac(fam, q):
    """∂θ/∂q per differenze centrali (solo per le verifiche; nel prodotto le derivate sono analitiche)."""
    pf = len(q)
    jac = [[0.0] * pf for _ in range(pf)]
    for c in range(pf):
        hstep = 1e-6
        qp = q[:]
        qm = q[:]
        qp[c] += hstep
        qm[c] -= hstep
        tp = theta_of_q(fam, qp)
        tm = theta_of_q(fam, qm)
        for a in range(pf):
            jac[a][c] = (tp[a] - tm[a]) / (2.0 * hstep)
    return jac


def q_cov(fam, th, cov):
    pf = len(cov)
    jac = q_jac(fam, th, pf)
    return [[quad(cov, jac[a], jac[c]) for c in range(pf)] for a in range(pf)], jac


def make_star(fam, rule, rng, anchor, half, nu_true, th_true, sigma, noise=True, pos=(0.0, 0.0)):
    pts = stamp_points(anchor[0], anchor[1], half)
    g = th_true[3] if fam == "m" else 0.0
    rows = profile_rows(fam, pts, rule, nu_true[0], nu_true[1], th_true[0], th_true[1], th_true[2], g, False)
    xs = [nu_true[3] + nu_true[2] * r[0] + (rng.gauss(0.0, sigma) if noise else 0.0) for r in rows]
    return Star(pts, xs, [1.0 / (sigma * sigma)] * len(pts), nu_true[:], pos)


def flux_for_snr(fam, rule, half, th, snr, sigma=1.0):
    """Flusso che dà F/σ_F = snr per una stella al centro del pixel, col modello completo (fondo e forma liberi)."""
    pts = stamp_points(0, 0, half)
    st = Star(pts, [0.0] * len(pts), [1.0 / sigma ** 2] * len(pts), [0.0, 0.0, 1.0, 0.0])
    _, h, _, _ = blocks(fam, rule, st, st.nu, th, True)
    # con F = 1 la colonna del flusso non dipende da F; le altre scalano con F: σ_F è indipendente da F
    cov = inverse(h)
    return snr * math.sqrt(cov[2][2])


# --- const -------------------------------------------------------------------------------------------------------
def norm_ppf(p):
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def norm_cdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


ALPHA_V = 1e-3
BETA_V = 0.1
N_TERMS = 5
Z_C = None
Z_V = {}
Z_B = None


def sec_const():
    global Z_C, Z_B
    Z_C = norm_ppf(1.0 - 1e-3)
    Z_B = norm_ppf(1.0 - BETA_V)
    print(f"z_c = Φ⁻¹(1 − 10⁻³) = {Z_C:.4f}; z_β = Φ⁻¹(0,9) = {Z_B:.4f}")
    vcheck(Z_C, "3.0902", "z_c = Φ⁻¹(1 − 10⁻³)")
    vcheck(Z_B, "1.2816", "z_β = Φ⁻¹(1 − β_V)")
    for ps, lit in ((3, "3.9879"), (4, "4.0556")):
        Z_V[ps] = norm_ppf(1.0 - ALPHA_V / (2.0 * N_TERMS * ps))
        print(f"p_s = {ps}: z_V = Φ⁻¹(1 − α_V/(10·p_s)) = {Z_V[ps]:.4f}")
        vcheck(Z_V[ps], lit, "z_V = Φ⁻¹(1 − α_V/(10·p_s))")
    eps, nu = 0.01, 5.0
    print(f"ν·√ε_max a ν = 5: {nu * math.sqrt(eps):.2f}")
    vcheck(nu * math.sqrt(eps), "0,50", "uguale a `ν·√ε_max·σ_stat,q`")
    # troncamento: spostamento massimo della media di una gaussiana standard tolta una frazione f, B(f) = φ(Φ⁻¹(f))/(1 − f)
    def b_of(f):
        z = norm_ppf(f)
        return math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi) / (1.0 - f)
    f08 = 1.0 - norm_cdf(0.8)
    print(f"B(10⁻³) = {b_of(1e-3):.5f}; FWHM vera a 0,8σ dal bordo: esce {f08:.4f}, spostamento {b_of(f08):.4f}; B(0,01) = {b_of(0.01):.4f}")
    vcheck(b_of(1e-3), "0,0034", "Fatto (V, `const`): troncamento")
    vcheck(f08, "21%", "Fatto (V, `const`): troncamento")
    vcheck(f08, "0,212", "Fatto (V, `const`): troncamento")
    vcheck(b_of(f08), "0,37", "Fatto (V, `const`): troncamento")
    vcheck(b_of(0.01), "0,027", "Fatto (V, `const`): troncamento")
    check(abs(b_of(f08) - (math.exp(-0.32) / math.sqrt(2.0 * math.pi)) / norm_cdf(0.8)) < 1e-9, "B(f) diverso da φ(c)/Φ(c) con f = 1 − Φ(c)")
    # copertura per frame di σ_crowd: z_w = √(2·ln(50·N_s)) dà P(Z < −z_w) ≤ ½·exp(−z_w²/2) = 10⁻²/N_s
    n_s = 1000
    z_w = math.sqrt(2.0 * math.log(50.0 * n_s))
    tail = norm_cdf(-z_w)
    print(f"N_s = {n_s}: z_w = {z_w:.4f}, P(Z < −z_w) = {tail:.3e} ≤ {1e-2 / n_s:.1e}; fattore (ν + z_w)/(ν + z_c) = {(nu + z_w) / (nu + Z_C):.4f}")
    check(tail <= 1e-2 / n_s, "z_w non garantisce 10⁻²/N_s")
    for z in (0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0):
        check(norm_cdf(-z) <= 0.5 * math.exp(-0.5 * z * z) * (1.0 + 1e-12), f"P(Z < −z) > ½·exp(−z²/2) a z = {z}")
    vcheck(z_w, "4,6518", "Fatto (V, `const`): copertura")
    vcheck((nu + z_w) / (nu + Z_C), "1,1930", "Fatto (V, `const`): copertura")
    # invalid_start (§6.7): stelle measured a γ = 0 e 0,66 con FWHM (1 + 10⁻⁵)·min_fwhm_px; θ⁰ ha γ⁰ = 0,33 e λ⁰ medio
    kf = lambda g: 4.0 * math.log(2.0) if g == 0.0 else 4.0 * (2.0 ** g - 1.0) / g
    ratio = (1.0 + 1e-5) * math.sqrt(kf(0.33) / (0.5 * (kf(0.0) + kf(0.66))))
    print(f"invalid_start: FWHM di θ⁰ / min_fwhm_px = {ratio:.5f}")
    check(0.66 < 2.0 / 3.0 and 1e-5 > 1e-6, "le stelle del caso di invalid_start non sono measured (§6.3)")
    check(ratio < 1.0, f"il caso di invalid_start non porta θ⁰ fuori dal dominio: {ratio}")
    for anchor, frags in (("`θ⁰` fuori dal dominio di §6.3 → `invalid`, `invalid_start`", ("`γ = 0` e `γ = 0,66`", "`(1 + 10⁻⁵)·min_fwhm_px`", "`K_F(0,33) < ½(K_F(0) + K_F(0,66))`")),
                          ("| `invalid_start` |", ("`γ = 0` e `γ = 0,66`", "`(1 + 10⁻⁵)·F_lo`")),
                          ("| T-M3E-PSF-02 |", ("(`γ = 0` e `0,66`, FWHM `(1 + 10⁻⁵)·F_lo`)",))):
        for frag in frags:
            check(any(frag in seg for seg in base.segments(anchor)), f"caso di invalid_start: {frag} non scritto dopo {anchor}")


# --- fisher: σ di forma per stella, costo del fondo libero e di γ libera ----------------------------------------
def rule_for(fwhm):
    """Regola di quadratura delle verifiche deterministiche: più fine dove il pixel è grande rispetto alla stella."""
    if fwhm <= 3.0:
        return rule_points(4)
    if fwhm <= 8.0:
        return rule_points(2)
    return rule_points(1)


def star_info(fam, g, fwhm, half, e1=0.0, e2=0.0, center=(0.3, -0.2), rule=None):
    """Informazione di una stella di flusso unitario e rumore unitario: H completo (4 + p) e punto vero."""
    rule = rule or rule_for(fwhm)
    th = shape_from(fam, g, fwhm, e1, e2) + ([g] if fam == "m" else [])
    pts = stamp_points(0, 0, half)
    st = Star(pts, [0.0] * len(pts), [1.0] * len(pts), [center[0], center[1], 1.0, 0.0])
    _, h, _, _ = blocks(fam, rule, st, st.nu, th, True)
    return h, th, st, rule


def sigma_q(fam, th, h, drop=()):
    """σ di (F, q) con i parametri in `drop` (indici di H) tenuti fissi; q = (ln FWHM_eq, e₁, e₂[, γ])."""
    keep = [i for i in range(len(h)) if i not in drop]
    cov_k = inverse([[h[a][c] for c in keep] for a in keep])
    n = len(h)
    cov = [[0.0] * n for _ in range(n)]
    for a, ia in enumerate(keep):
        for c, ic in enumerate(keep):
            cov[ia][ic] = cov_k[a][c]
    pf = n - 4
    jac = q_jac(fam, th, pf)
    sh = [[cov[4 + a][4 + c] for c in range(pf)] for a in range(pf)]
    return math.sqrt(cov[2][2]), [math.sqrt(max(0.0, quad(sh, jac[k], jac[k]))) for k in range(pf)]


FISHER_PROFILES = (("g", 0.0, "`P-GAUSS`"), ("m", 0.2099, "`P-MOFFAT`, γ = 0,2099"), ("m", 0.4, "`P-MOFFAT`, γ = 0,4"),
                   ("m", 0.6, "`P-MOFFAT`, γ = 0,6"))
FISHER_CASES = ((1.0, 3), (1.5, 5), (2.0, 6), (3.0, 9), (5.0, 15), (8.0, 24), (16.0, 31), (5.0, 7), (6.65, 7), (29.45, 31))


def fmt(x, nd):
    return f"{x:.{nd}f}".replace(".", ",")


def sec_fisher():
    """Per profilo e per (FWHM, semilato dello stampo): c_q = σ_q·(F/σ_F) di una stella, con centro, flusso, fondo e
    forma liberi (γ libera per P-MOFFAT); κ_b = σ con fondo libero / σ con fondo fisso; κ_γ = σ con γ libera / fissa."""
    header = "| Profilo | Grandezza | " + " | ".join(f"{fmt(f, 2).rstrip('0').rstrip(',')} px, m = {2 * hh + 1}" for f, hh in FISHER_CASES) + " |"
    print(header)
    check(header in base.contract_lines(), f"intestazione della tabella (V, `fisher`) assente o diversa: {header}")
    worst_kb = 0.0
    worst_kg = 0.0
    for fam, g, label in FISHER_PROFILES:
        rows = {"c_F": [], "c_e": [], "c_γ": [], "κ_b": [], "κ_γ": []}
        for fwhm, half in FISHER_CASES:
            h, th, _, _ = star_info(fam, g, fwhm, half)
            sf, sq = sigma_q(fam, th, h)
            _, sq_b = sigma_q(fam, th, h, drop=(3,))
            rows["c_F"].append(fmt(sq[0] / sf, 2))
            rows["c_e"].append(fmt(max(sq[1], sq[2]) / sf, 2))
            kb = max(sq[k] / sq_b[k] for k in range(len(sq)))
            rows["κ_b"].append(fmt(kb, 2))
            worst_kb = max(worst_kb, kb)
            if fam == "m":
                rows["c_γ"].append(fmt(sq[3] / sf, 2))
                _, sq_g = sigma_q(fam, th, h, drop=(7,))
                kg = sq[0] / sq_g[0]
                rows["κ_γ"].append(fmt(kg, 2))
                worst_kg = max(worst_kg, kg)
        for name in ("c_F", "c_e", "c_γ", "κ_b", "κ_γ"):
            if not rows[name]:
                continue
            row = f"| {label} | `{name}` | " + " | ".join(rows[name]) + " |"
            print(row)
            check(row in base.contract_lines(), f"riga della tabella (V, `fisher`) assente o diversa: {row}")
    print(f"massimo di κ_b sulla tabella: {worst_kb:.2f}; massimo di κ_γ: {worst_kg:.2f}")


# --- nuisance: risposta della forma a costante, gradiente e curvatura del fondo --------------------------------
def response(fam, th, h, st, rule, pattern):
    """Risposta al primo ordine di q a una perturbazione dei dati `pattern` (per pixel), in unità di σ_q della stella:
    δθ = (H⁻¹JᵀW·pattern)_θ, poi q (σ_q e risposta scalano entrambe come 1/flusso: il rapporto non dipende dal
    flusso della stella)."""
    x0, y0, flux, bkg = st.nu
    g = th[3] if fam == "m" else 0.0
    rows = profile_rows(fam, st.pts, rule, x0, y0, th[0], th[1], th[2], g, False)
    npar = len(h)
    jt = [0.0] * npar
    for k, r in enumerate(rows):
        j = [flux * r[1], flux * r[2], r[0], 1.0, flux * r[3], flux * r[4], flux * r[5]]
        if npar == 8:
            j.append(flux * r[6])
        for a in range(npar):
            jt[a] += j[a] * pattern[k]
    cov = inverse(h)
    dth = matvec(cov, jt)[4:]
    pf = npar - 4
    jac = q_jac(fam, th, pf)
    sh = [[cov[4 + a][4 + c] for c in range(pf)] for a in range(pf)]
    out = []
    for k in range(pf):
        out.append(sum(jac[k][a] * dth[a] for a in range(pf)) / math.sqrt(quad(sh, jac[k], jac[k])))
    return out


def sec_nuisance():
    worst_c = worst_g = 0.0
    curv = {}
    for fam, g, label in FISHER_PROFILES[:3]:
        for fwhm, half in ((1.5, 5), (3.0, 9), (5.0, 15), (5.0, 7)):
            for center in ((0.0, 0.0), (0.5, 0.5), (0.3, -0.2)):
                h, th, st, rule = star_info(fam, g, fwhm, half, 0.15, 0.1, center)
                pts = st.pts
                const = response(fam, th, h, st, rule, [1.0] * len(pts))
                grad = response(fam, th, h, st, rule, [p[0] / half for p in pts])
                bowl = response(fam, th, h, st, rule, [(p[0] ** 2 + p[1] ** 2) / half ** 2 for p in pts])
                worst_c = max(worst_c, max(abs(v) for v in const))
                worst_g = max(worst_g, max(abs(v) for v in grad))
                key = (label, fwhm, half)
                curv[key] = max(curv.get(key, 0.0), max(abs(v) for v in bowl))
    print(f"risposta massima di q a una costante (in σ_q per σ di rumore): {worst_c:.2e}")
    print(f"risposta massima di q a un gradiente di ±1σ sul semilato dello stampo: {worst_g:.4f} σ_q")
    for key, v in curv.items():
        print(f"   curvatura, {key[0]}, FWHM {key[1]}, m = {2 * key[2] + 1}: {v:.3f} σ_q per conca di 1σ a un semilato dal centro")
    check(worst_c < 1e-12, f"la risposta a una costante non è nulla: {worst_c}")
    check(any("Fatto (V, `nuisance`): costante" in ln and "< 10⁻¹²" in ln for ln in base.contract_lines()),
          "riga (V, `nuisance`): costante assente")
    ucheck(worst_g, "0,81", "Fatto (V, `nuisance`): gradiente")
    ucheck(max(curv.values()), "7,5", "Fatto (V, `nuisance`): curvatura")
    nuisance_cov_identity()


def nuisance_cov_identity():
    """Cov(n_i) di C-04 §6.7 («Covarianza, χ²») contro il blocco della covarianza a sandwich del sistema completo
    (disturbi di tutte le stelle più forma), con C non diagonale e con C = W⁻¹; Jacobiani, pesi e C casuali."""
    def mm(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]

    def tr(a):
        return [list(r) for r in zip(*a)]

    def add(*ms):
        return [[sum(m[i][j] for m in ms) for j in range(len(ms[0][0]))] for i in range(len(ms[0]))]

    def neg(a):
        return [[-v for v in r] for r in a]

    def rel(a, b):
        return max(abs(a[i][j] - b[i][j]) for i in range(len(a)) for j in range(len(a[0]))) / max(abs(v) for r in b for v in r)

    rng = seeded("nuisance-cov", 0)
    n_st, n_px, p = 3, 10, 3
    jn = [[[rng.gauss(0.0, 1.0) for _ in range(4)] for _ in range(n_px)] for _ in range(n_st)]
    jt = [[[rng.gauss(0.0, 1.0) for _ in range(p)] for _ in range(n_px)] for _ in range(n_st)]
    ws = [[rng.uniform(0.5, 2.0) for _ in range(n_px)] for _ in range(n_st)]
    worst = {}
    for corr in (0.3, 0.0):
        cs = [[[(1.0 if a == b else (corr if abs(a - b) == 1 else 0.0)) / math.sqrt(w[a] * w[b]) for b in range(n_px)]
               for a in range(n_px)] for w in ws]
        npar = 4 * n_st + p
        big_j = []
        for i in range(n_st):
            for r in range(n_px):
                row = [0.0] * npar
                row[4 * i:4 * i + 4] = jn[i][r]
                row[4 * n_st:] = jt[i][r]
                big_j.append(row)
        big_w = [ws[i][r] for i in range(n_st) for r in range(n_px)]
        big_c = [[0.0] * (n_st * n_px) for _ in range(n_st * n_px)]
        for i in range(n_st):
            for a in range(n_px):
                for b in range(n_px):
                    big_c[i * n_px + a][i * n_px + b] = cs[i][a][b]
        wj = [[big_w[r] * v for v in big_j[r]] for r in range(len(big_j))]
        a_inv = inverse(mm(tr(big_j), wj))
        full = mm(mm(a_inv, mm(tr(wj), mm(big_c, wj))), a_inv)
        parts = []
        s_tot = [[0.0] * p for _ in range(p)]
        om = [[0.0] * p for _ in range(p)]
        for i in range(n_st):
            wjn = [[ws[i][r] * v for v in jn[i][r]] for r in range(n_px)]
            hnn_inv = inverse(mm(tr(jn[i]), wjn))
            x = mm(hnn_inv, mm(tr(wjn), jt[i]))
            jtil = add(jt[i], neg(mm(jn[i], x)))
            wjt = [[ws[i][r] * v for v in jtil[r]] for r in range(n_px)]
            s_tot = add(s_tot, mm(tr(jtil), wjt))
            om = add(om, mm(tr(wjt), mm(cs[i], wjt)))
            parts.append((hnn_inv, x, wjn, wjt))
        s_inv = inverse(s_tot)
        sig_th = mm(mm(s_inv, om), s_inv)
        err = rel(sig_th, [r[4 * n_st:] for r in full[4 * n_st:]])
        for i, (hnn_inv, x, wjn, wjt) in enumerate(parts):
            sig_s = mm(mm(hnn_inv, mm(tr(wjn), mm(cs[i], wjn))), hnn_inv)
            k = mm(mm(hnn_inv, mm(tr(wjn), mm(cs[i], wjt))), s_inv)
            xs = mm(mm(x, sig_th), tr(x))
            cov_n = add(sig_s, xs, neg(mm(k, tr(x))), neg(mm(x, tr(k))))
            blk = [r[4 * i:4 * i + 4] for r in full[4 * i:4 * i + 4]]
            err = max(err, rel(cov_n, blk))
            reduced = add(hnn_inv, xs)
            if corr == 0.0:
                err = max(err, rel(reduced, blk), max(abs(v) for r in k for v in r) / max(abs(v) for r in xs for v in r))
            else:
                check(rel(reduced, blk) > 1e-3, "con C non diagonale H_nn⁻¹ + XΣ_θXᵀ coincide col blocco esatto (caso non discriminante)")
        worst[corr] = err
    print(f"Cov(n_i) per C qualunque contro la covarianza a sandwich del sistema completo: scarto relativo {worst[0.3]:.1e} "
          f"(C non diagonale), {worst[0.0]:.1e} (C = W⁻¹, con K_i = 0)")
    check(max(worst.values()) < 1e-10, f"Cov(n_i) di §6.7 diversa dal blocco esatto: {worst}")
    check(any("Fatto (V, `nuisance`): covarianza dei disturbi" in ln and "< 10⁻¹⁰" in ln for ln in base.contract_lines()),
          "riga (V, `nuisance`): covarianza dei disturbi assente")


# --- joint: Monte Carlo del fit congiunto ----------------------------------------------------------------------
def true_cov(fam, rule, stars, nus, th, free_g):
    pf = 4 if (fam == "m" and free_g) else 3
    s_tot = [[0.0] * pf for _ in range(pf)]
    for i, st in enumerate(stars):
        _, h, g, _ = blocks(fam, rule, st, nus[i], th, free_g)
        _, _, s, _, _ = reduce_star(h, g, 0.0, [0.0] * 4)
        for a2 in range(pf):
            for c in range(pf):
                s_tot[a2][c] += s[a2][c]
    return inverse(s_tot)


def frame_joint(job):
    """Un frame: N stelle uguali (centri sub-pixel uniformi), fit congiunto dal punto vero. Restituisce gli errori
    standardizzati con σ_CR del frame, prima e dopo la correzione del bias, e σ pubblicata/σ_CR."""
    fam, g, fwhm, e1, e2, half, snr, n, nrule, seed, per_star = job
    rule = rule_points(nrule)
    rng = seeded("joint", seed)
    th_true = shape_from(fam, g, fwhm, e1, e2) + ([g] if fam == "m" else [])
    flux = flux_for_snr(fam, rule, half, th_true, snr)
    stars = []
    for _ in range(n):
        cx = rng.uniform(-0.5, 0.5)
        cy = rng.uniform(-0.5, 0.5)
        stars.append(make_star(fam, rule, rng, (0, 0), half, [cx, cy, flux, 0.0], th_true, 1.0))
    nus_true = [s.nu[:] for s in stars]
    fmax = float(half)
    out = {"ok": False}
    cov_t = true_cov(fam, rule, stars, nus_true, th_true, fam == "m")
    qc_t, _ = q_cov(fam, th_true, cov_t)
    sig = [math.sqrt(qc_t[k][k]) for k in range(len(qc_t))]
    q_true = q_of(fam, th_true)
    th0 = th_true
    if per_star:
        # come nel prodotto: prima il fit di ogni stella da sola, poi il congiunto dalla media delle forme
        fits = []
        fail = 0
        at_zero = 0
        for st in stars:
            r1 = joint_fit(fam, rule, [st], th_true, 1.0, fmax, want_bias=False)
            if not r1.ok:
                fail += 1
                continue
            if fam == "m" and not r1.free_g:
                at_zero += 1
            fits.append((st, r1))
        out["ps_fail"] = fail
        out["ps_zero"] = at_zero
        if len(fits) < 6:
            return out
        p = len(th_true)
        th0 = [sum(r1.th[a2] for _, r1 in fits) / len(fits) for a2 in range(p)]
        stars = [Star(st.pts, st.x, st.w, r1.nus[0]) for st, r1 in fits]
        # A1: media pesata delle forme per stella con l'informazione di Schur di ciascuna (γ al bordo: peso sulla forma a 3)
        pf = p
        wsum = [[0.0] * pf for _ in range(pf)]
        wth = [0.0] * pf
        for _, r1 in fits:
            s1 = r1.s_i[0]
            k1 = len(s1)
            for a2 in range(k1):
                for c in range(k1):
                    wsum[a2][c] += s1[a2][c]
                    wth[a2] += s1[a2][c] * r1.th[c]
        try:
            th_a1 = solve_multi(wsum, [wth])[0]
            qa = q_of(fam, th_a1)
            out["a1"] = [(qa[k] - q_true[k]) / sig[k] for k in range(len(sig))]
        except ZeroDivisionError:
            out["a1"] = None
    res = joint_fit(fam, rule, stars, th0, 1.0, fmax)
    if not res.ok:
        out["reason"] = res.reason
        return out
    if fam == "m" and not res.free_g:
        out["reason"] = "gamma_at_zero"
        return out
    q_hat = q_of(fam, res.th)
    q_cor = q_of(fam, [res.th[a2] - res.bias[a2] for a2 in range(len(res.th))])
    qc, _ = q_cov(fam, res.th, res.cov)
    out["ok"] = True
    out["z_raw"] = [(q_hat[k] - q_true[k]) / sig[k] for k in range(len(sig))]
    out["z_cor"] = [(q_cor[k] - q_true[k]) / sig[k] for k in range(len(sig))]
    out["ratio"] = [math.sqrt(qc[k][k]) / sig[k] for k in range(len(sig))]
    out["iters"] = res.iters
    out["sig"] = sig
    return out


def summarize(results, key):
    vals = [r[key] for r in results if r.get(key) is not None]
    nq = len(vals[0])
    k = len(vals)
    mean = [sum(v[q] for v in vals) / k for q in range(nq)]
    sd = [math.sqrt(sum((v[q] - mean[q]) ** 2 for v in vals) / (k - 1)) for q in range(nq)]
    rms = [math.sqrt(sum(v[q] ** 2 for v in vals) / k) for q in range(nq)]
    return mean, sd, rms, k


def run_joint(label, fam, g, fwhm, e1, e2, half, snr, n, nrule, seed0, k, per_star=False):
    jobs = [(fam, g, fwhm, e1, e2, half, snr, n, nrule, seed0 + i, per_star) for i in range(k)]
    res = pmap(frame_joint, jobs)
    ok = [r for r in res if r["ok"]]
    out = {"k": k, "ok": len(ok), "res": res}
    if not ok:
        return out
    for key in ("z_raw", "z_cor", "ratio"):
        out[key] = summarize(ok, key)
    out["iters"] = sum(r["iters"] for r in ok) / len(ok)
    out["sig1"] = [v * math.sqrt(n) for v in ok[0]["sig"]]
    fm = lambda v: "[" + ", ".join(f"{x:+.3f}" for x in v) + "]"
    print(f"{label}: frame validi {len(ok)}/{k}, iterazioni medie {out['iters']:.1f}, σ_1 per stella {fm(out['sig1'])}")
    print(f"   errore/σ_CR senza correzione: media {fm(out['z_raw'][0])}, rms {fm(out['z_raw'][2])}")
    print(f"   errore/σ_CR con correzione:   media {fm(out['z_cor'][0])}, rms {fm(out['z_cor'][2])}"
          f"   (errore standard della media {1.0 / math.sqrt(len(ok)):.3f})")
    print(f"   σ pubblicata/σ_CR: media {fm(out['ratio'][0])}")
    return out


Z975 = 1.959964
M_P_PSF = 0.10
JOINT_G = (
    ("`P-GAUSS`, 2,5 px, m = 15, N = 25", "g", 0.0, 2.5, 7, 25, 600, 1000),
    ("`P-GAUSS`, 6 px, m = 15, N = 25", "g", 0.0, 6.0, 7, 25, 300, 3000),
    ("`P-GAUSS`, 2,5 px, m = 15, N = 6", "g", 0.0, 2.5, 7, 6, 1500, 5000),
)
JOINT_M = (("`P-MOFFAT` γ = 0,4, 2,5 px, m = 15, N = 25", "m", 0.4, 2.5, 7, 25, 1200, 2000),)


def joint_cases(cases, name, lits):
    """Fit congiunto, stelle a F/σ_F = 20, profilo campionato al centro del pixel (dati e fit con lo stesso modello):
    bias prima e dopo la correzione dei parametri incidentali, rms in unità di σ_CR, σ pubblicata, proporzione al
    criterio di PSF-01."""
    thr = Z975 * (1.0 + M_P_PSF)
    worst_cor = 0.0
    worst_rms = 0.0
    low_prop = 1.0
    first = True
    for label, fam, g, fwhm, half, n, k, seed in cases:
        out = run_joint(label, fam, g, fwhm, 0.10, 0.05, half, 20.0, n, 1, seed, k)
        check(out["ok"] == k, f"{label}: {k - out['ok']} fit non validi")
        ok = [r for r in out["res"] if r["ok"]]
        se = 1.0 / math.sqrt(len(ok))
        raw = out["z_raw"][0][0] / math.sqrt(n)
        corr = (out["z_cor"][0][0] - out["z_raw"][0][0]) / math.sqrt(n)
        nq = len(out["z_cor"][0])
        prop = [sum(1 for r in ok if abs(r["z_cor"][q]) <= thr) / len(ok) for q in range(nq)]
        print(f"   ln FWHM_eq: bias senza correzione {raw:+.4f}·√N σ_stat, correzione media applicata {corr:+.4f}·√N σ_stat; "
              f"proporzione di |errore| ≤ {thr:.3f}σ_CR: " + ", ".join(f"{v:.3f}" for v in prop))
        worst_cor = max(worst_cor, max(abs(v) for v in out["z_cor"][0]) / se)
        worst_rms = max(worst_rms, max(out["z_cor"][2]))
        low_prop = min(low_prop, min(prop))
        check(max(abs(v - 1.0) for v in out["ratio"][0]) <= 0.01, f"{label}: σ pubblicata diversa da σ_CR oltre l'1%")
        check(abs(raw - (-corr)) * math.sqrt(n) <= 3.5 * se, f"{label}: il bias misurato non è quello della formula")
        if first:
            vcheck(corr, lits[0], f"Fatto (V, `{name}`)")
            first = False
    print(f"massimo di |media dell'errore corretto|/errore standard: {worst_cor:.2f}; massimo dell'rms/σ_CR: {worst_rms:.3f}; "
          f"minimo della proporzione al criterio di PSF-01: {low_prop:.3f}")
    check(worst_cor <= 3.5, "dopo la correzione il bias non è compatibile con zero")
    ucheck(worst_rms, lits[1], f"Fatto (V, `{name}`)")
    lcheck(low_prop, lits[2], f"Fatto (V, `{name}`)")
    check(low_prop >= 0.95, "proporzione al criterio di PSF-01 sotto 0,95")


def sec_joint():
    joint_cases(JOINT_G, "joint", ("0,032", "1,05", "0,95"))


def sec_jointm():
    joint_cases(JOINT_M, "jointm", ("0,012", "1,06", "0,95"))


def sec_perstar():
    """Alternativa A1 (fit per stella e media pesata delle forme) sugli stessi dati del fit congiunto, che qui parte
    come nel prodotto dalla media delle forme per stella."""
    for label, fam, g, seed, lit, lit_it in (("`P-GAUSS`", "g", 0.0, 9500, "1,28", "7,0"), ("`P-MOFFAT` γ = 0,4", "m", 0.4, 9000, "1,31", "5,3")):
        out = run_joint(f"{label}, 2,5 px, m = 15, N = 25, partenza dai fit per stella", fam, g, 2.5, 0.10, 0.05, 7, 20.0, 25, 1, seed, 300, True)
        res = out["res"]
        check(out["ok"] == 300, f"{label}: fit congiunti non validi dalla partenza del prodotto")
        a1 = [r["a1"] for r in res if r.get("a1")]
        k = len(a1)
        mean = sum(v[0] for v in a1) / k
        rms = math.sqrt(sum(v[0] ** 2 for v in a1) / k)
        fail = sum(r.get("ps_fail", 0) for r in res)
        print(f"   A1 (media pesata delle forme per stella): errore di ln FWHM_eq, media {mean:+.2f} σ_CR, rms {rms:.2f} σ_CR; "
              f"fit per stella falliti {fail} su {25 * len(res)}")
        vcheck(mean, lit, "Fatto (V, `perstar`): media pesata")
        vcheck(out["iters"], lit_it, "Fatto (V, `perstar`): valutazioni")


# --- crowd: estensione della componente, bound di livello, ali dei vicini -----------------------------------------
NU_REF = 5.0
RK_REF = 2
TAU_W = 0.02


def kbin(rk):
    return [float(math.comb(2 * rk, rk + d)) for d in range(-rk, rk + 1)]


def n_eff_kernel(rk):
    k1 = kbin(rk)
    s1 = sum(k1)
    s2 = sum(v * v for v in k1)
    return (s1 * s1 / s2) ** 2


def n_eq_psf(fam, g, fwhm):
    """Area equivalente al rumore della PSF, 1/∫P²: 4π/√D (P-GAUSS), π(2 − γ)/((1 − γ)²√D) (P-MOFFAT)."""
    lam = lam_of_fwhm(fam, g, fwhm)
    if fam == "g":
        return 4.0 * math.pi / lam
    return math.pi * (2.0 - g) / ((1.0 - g) ** 2 * lam)


def radial(fam, g, lam, r):
    """Densità del profilo circolare a distanza r dal centro (flusso unitario)."""
    if fam == "g":
        return lam / (2.0 * math.pi) * math.exp(-0.5 * lam * r * r)
    if g == 0.0:
        return lam / math.pi * math.exp(-lam * r * r)
    return (1.0 - g) * lam / math.pi * math.exp(-math.log1p(g * lam * r * r) / g)


def rho_wing(fam, g, lam, dist, rplus):
    """Maggiorazione del rapporto fra il livello dell'ala a distanza `dist` e quello a `rplus` (C-04 §6.7)."""
    if dist <= rplus:
        return math.inf
    return radial(fam, g, lam, dist) / radial(fam, g, lam, rplus)


def r_plus(e_j, rk, delta_j=1.0):
    """R⁺ di C-04 §6.7 (mono): E_j + δ_j + √2·(1 + r_k) + √2/2 (pixel adiacente, supporto del kernel, punto del pixel)."""
    return e_j + delta_j + math.sqrt(2.0) * (1 + rk) + 0.5 * math.sqrt(2.0)


def component_radius(job):
    """Stella isolata di flusso F su rumore unitario, filtro K-BIN di raggio rk, soglia ν: raggio R della componente
    connessa (8) che contiene il picco di z, e rapporto fra il livello vero dell'ala a R⁺ = R + 1 + √2(1 + rk) + √2/2 e
    il bound L₀ = (ν + z_c)/√n_eff."""
    fam, g, fwhm, snr, rk, nu, half_img, seed, noisy = job
    rng = seeded("crowd", seed)
    lam = lam_of_fwhm(fam, g, fwhm)
    flux = snr * math.sqrt(n_eq_psf(fam, g, fwhm))
    cx = rng.uniform(-0.5, 0.5)
    cy = rng.uniform(-0.5, 0.5)
    n = 2 * half_img + 1
    img = [[flux * radial(fam, g, lam, math.hypot(i - half_img - cx, j - half_img - cy)) + (rng.gauss(0.0, 1.0) if noisy else 0.0)
            for i in range(n)] for j in range(n)]
    k1 = kbin(rk)
    tmp = [[sum(k1[d + rk] * row[i + d] for d in range(-rk, rk + 1)) if rk <= i < n - rk else 0.0 for i in range(n)] for row in img]
    sig_f = sum(v * v for v in k1)          # √(Σk²) in 2D = Σ_1D k²
    z = [[(sum(k1[d + rk] * tmp[j + d][i] for d in range(-rk, rk + 1)) / sig_f) if rk <= j < n - rk else 0.0 for i in range(n)]
         for j in range(n)]
    # picco di z nel quadrato centrale, poi componente connessa
    best = None
    for j in range(half_img - 2, half_img + 3):
        for i in range(half_img - 2, half_img + 3):
            if best is None or z[j][i] > z[best[1]][best[0]]:
                best = (i, j)
    if z[best[1]][best[0]] < nu:
        return None
    seen = {best}
    stack = [best]
    r2 = 0
    while stack:
        i, j = stack.pop()
        d2 = (i - best[0]) ** 2 + (j - best[1]) ** 2
        if d2 > r2:
            r2 = d2
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                q = (i + di, j + dj)
                if q not in seen and rk <= q[0] < n - rk and rk <= q[1] < n - rk and z[q[1]][q[0]] >= nu:
                    seen.add(q)
                    stack.append(q)
    rj = math.sqrt(r2)
    if rj + rk + 2 >= half_img:
        return ("img", rj)
    rplus = r_plus(rj, rk)
    l0 = (nu + Z_C) / math.sqrt(n_eff_kernel(rk))
    return (rj, flux * radial(fam, g, lam, rplus) / l0)


CROWD_PROFILES = (("g", 0.0, "`P-GAUSS`"), ("m", 0.4, "`P-MOFFAT`, γ = 0,4"), ("m", 0.6, "`P-MOFFAT`, γ = 0,6"))
CROWD_SNR = (10.0, 100.0, 1000.0, 10000.0)


def sec_crowd():
    fwhm = 3.0
    ne = n_eff_kernel(RK_REF)
    l0 = (NU_REF + Z_C) / math.sqrt(ne)
    print(f"K-BIN r_k = {RK_REF}: n_eff = {ne:.2f}; L₀ = (ν + z_c)/√n_eff = {l0:.3f} σ a ν = 5")
    vcheck(ne, "13,37", "Fatto (V, `crowd`): livello")
    vcheck(l0, "2,21", "Fatto (V, `crowd`): livello")
    # (1) copertura del bound di livello con rumore
    jobs = []
    for fam, g, _ in CROWD_PROFILES:
        for snr in (10.0, 100.0, 1000.0):
            half_img = 40 if snr < 500 else (60 if fam == "g" else 90)
            for rep in range(60):
                jobs.append((fam, g, fwhm, snr, RK_REF, NU_REF, half_img, 110000 + len(jobs), True))
    res = pmap(component_radius, jobs)
    bad = [r for r in res if r is not None and r[0] == "img"]
    check(not bad, f"immagine troppo piccola per {len(bad)} casi")
    vals = [r for r in res if r is not None and r[0] != "img"]
    viol = sum(1 for r in vals if r[1] > 1.0)
    worst = max(r[1] for r in vals)
    print(f"bound di livello: {len(vals)} componenti rilevate su {len(jobs)} prove, violazioni {viol}, "
          f"massimo di F·P(R⁺)/L₀ = {worst:.3f}")
    check(viol == 0, f"il bound di livello è violato in {viol} prove")
    vcheck(float(len(vals)), "540", "Fatto (V, `crowd`): livello")
    ucheck(worst, "0,14", "Fatto (V, `crowd`): livello")
    # (2) distanza minima fra il centro di un vicino e lo stampo perché il suo livello maggiorato sia ≤ τ_w σ
    print("| Profilo | Grandezza | " + " | ".join(f"SNR {int(v)}" for v in CROWD_SNR) + " |")
    for fam, g, label in CROWD_PROFILES:
        lam = lam_of_fwhm(fam, g, fwhm)
        rr, dd = [], []
        for snr in CROWD_SNR:
            half_img = 40 if snr < 500 else (60 if fam == "g" else (90 if snr < 5000 else 200))
            r = component_radius((fam, g, fwhm, snr, RK_REF, NU_REF, half_img, 1, False))
            check(r is not None and r[0] != "img", f"{label} SNR {snr}: componente non valutabile")
            rplus = r_plus(r[0], RK_REF)
            lo, hi = rplus, 100.0 * rplus
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if l0 * rho_wing(fam, g, lam, mid, rplus) <= TAU_W:
                    hi = mid
                else:
                    lo = mid
            rr.append(fmt(rplus / fwhm, 1))
            dd.append(fmt(hi / fwhm, 1))
        for name, cells in (("`R⁺/FWHM`", rr), ("`D_min/FWHM`", dd)):
            row = f"| {label} | {name} | " + " | ".join(cells) + " |"
            print(row)
            check(row in base.contract_lines(), f"riga della tabella (V, `crowd`) assente o diversa: {row}")
    # (3) effetto vero di un vicino al limite di ammissione contro il bound al caso peggiore
    half = 9
    worst_ratio = 0.0
    worst_act = 0.0
    for fam, g, label in CROWD_PROFILES:
        lam = lam_of_fwhm(fam, g, fwhm)
        h, th, st, rule = star_info(fam, g, fwhm, half, 0.1, 0.05, (0.3, -0.2))
        npix = len(st.pts)
        for snr in (100.0, 10000.0):
            half_img = 40 if snr < 500 else (60 if fam == "g" else 200)
            r = component_radius((fam, g, fwhm, snr, RK_REF, NU_REF, half_img, 1, False))
            rplus = r_plus(r[0], RK_REF)
            flux_j = snr * math.sqrt(n_eq_psf(fam, g, fwhm))
            lo, hi = rplus, 100.0 * rplus
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if l0 * rho_wing(fam, g, lam, mid, rplus) <= TAU_W:
                    hi = mid
                else:
                    lo = mid
            for ux, uy in ((half + hi, 0.0), (half + hi / math.sqrt(2.0), half + hi / math.sqrt(2.0)), (half + hi, 0.5 * half)):
                pat = [flux_j * radial(fam, g, lam, math.hypot(p[0] - ux, p[1] - uy)) for p in st.pts]
                act = max(abs(v) for v in response(fam, th, h, st, rule, pat))
                bound = 0.5 * TAU_W * math.sqrt(npix)
                worst_act = max(worst_act, act)
                worst_ratio = max(worst_ratio, act / bound)
            print(f"   {label}, vicino SNR {int(snr)} al limite: effetto vero massimo {worst_act:.5f} σ_q")
    bound = 0.5 * TAU_W * math.sqrt((2 * half + 1) ** 2)
    print(f"vicino al limite di ammissione (τ_w = {TAU_W}, m = 19): bound al caso peggiore {bound:.3f} σ_q per stella; "
          f"effetto vero massimo {worst_act:.4f} σ_q; rapporto massimo {worst_ratio:.3f}")
    check(worst_ratio <= 1.0, "l'effetto vero di un vicino al limite supera il bound al caso peggiore")
    vcheck(bound, "0,19", "Fatto (V, `crowd`): residuo")
    ucheck(worst_act, "0,0004", "Fatto (V, `crowd`): residuo")
    # (4) vicino dentro lo stampo, non rilevabile: stella gaussiana di SNR adattato 20, vicino al 10% del flusso
    h, th, st, rule = star_info("g", 0.0, 3.0, 9, 0.0, 0.0, (0.0, 0.0))
    lam = lam_of_fwhm("g", 0.0, 3.0)
    f_star = 20.0 * math.sqrt(n_eq_psf("g", 0.0, 3.0))
    out = []
    for dist in (2.0, 2.5, 2.9):
        pat = [0.1 * f_star * radial("g", 0.0, lam, math.hypot(p[0] - dist * 3.0, p[1])) for p in st.pts]
        out.append(response("g", th, h, st, rule, pat)[0])
    print("sorgente di flusso 2 volte il rumore sull'area equivalente, a 2,0, 2,5, 2,9 FWHM dentro lo stampo (m = 19): "
          "bias di ln FWHM_eq in σ di una stella: " + ", ".join(f"{v:+.2f}" for v in out))
    vcheck(out[1], "−0,12", "Fatto (V, `crowd`): vicino dentro lo stampo")
    # (5) la risposta lineare contro il fit vero (senza rumore): stella più ala di un vicino al limite
    fam, g = "m", 0.4
    lam = lam_of_fwhm(fam, g, fwhm)
    rule = rule_points(2)
    th = shape_from(fam, g, fwhm, 0.1, 0.05) + [g]
    flux = flux_for_snr(fam, rule, half, th, 20.0)
    rng = seeded("crowd-lin", 0)
    st = make_star(fam, rule, rng, (0, 0), half, [0.3, -0.2, flux, 0.0], th, 1.0, noise=False)
    pat = [50.0 * TAU_W * (radial(fam, g, lam, math.hypot(p[0] - 40.0, p[1] - 9.0)) / radial(fam, g, lam, 30.0)) for p in st.pts]
    _, h, _, _ = blocks(fam, rule, st, st.nu, th, True)
    pred = response(fam, th, h, st, rule, pat)
    st2 = Star(st.pts, [st.x[k] + pat[k] for k in range(len(pat))], st.w, st.nu)
    fit = joint_fit(fam, rule, [st2], th, 1.0, float(half), want_bias=False)
    check(fit.ok, f"fit di controllo della risposta lineare fallito: {fit.reason}")
    if fit.ok:
        cov = inverse(h)
        jac = q_jac(fam, th, 4)
        sh = [[cov[4 + a2][4 + c] for c in range(4)] for a2 in range(4)]
        q0 = q_of(fam, th)
        q1 = q_of(fam, fit.th)
        real = [(q1[k] - q0[k]) / math.sqrt(quad(sh, jac[k], jac[k])) for k in range(4)]
        dev = max(abs(real[k] - pred[k]) for k in range(4))
        print(f"risposta lineare contro il fit (ala 50 volte il limite): prevista {[round(v, 4) for v in pred]}, "
              f"dal fit {[round(v, 4) for v in real]}, scarto massimo {dev:.4f} σ_q")
        check(dev <= 0.02 * max(1.0, max(abs(v) for v in pred)), f"la risposta lineare non descrive il fit: scarto {dev}")


# --- undet: sorgenti non rilevate ------------------------------------------------------------------------------
def undet_case(fam, g, fwhm, half, step=0.5):
    """χ_u = ∫G_q(u)²du / Σ_p g_p,q² per ogni grandezza di forma, e la griglia di G_q(u)/σ_q."""
    h, th, st, rule = star_info(fam, g, fwhm, half, 0.1, 0.05, (0.3, -0.2))
    npar = len(h)
    pf = npar - 4
    cov = inverse(h)
    jac = q_jac(fam, th, pf)
    x0, y0, flux, _ = st.nu
    rows = profile_rows(fam, st.pts, rule, x0, y0, th[0], th[1], th[2], th[3] if fam == "m" else 0.0, False)
    gq = [[0.0] * len(st.pts) for _ in range(pf)]
    for k, r in enumerate(rows):
        j = [flux * r[1], flux * r[2], r[0], 1.0, flux * r[3], flux * r[4], flux * r[5]] + ([flux * r[6]] if npar == 8 else [])
        resp = matvec(cov, j)
        for q in range(pf):
            gq[q][k] = sum(jac[q][a2] * resp[4 + a2] for a2 in range(pf))
    sig = [math.sqrt(sum(v * v for v in gq[q])) for q in range(pf)]
    lam = lam_of_fwhm(fam, g, fwhm)
    margin = int(4 * fwhm)
    lim = half + margin
    nstep = int(round(2 * lim / step)) + 1
    grid = []
    integ = [0.0] * pf
    for jy in range(nstep):
        uy = -lim + jy * step
        row = []
        for jx in range(nstep):
            ux = -lim + jx * step
            vals = [0.0] * pf
            for k, pnt in enumerate(st.pts):
                pv = radial(fam, g, lam, math.hypot(pnt[0] - ux, pnt[1] - uy))
                if pv > 1e-12:
                    for q in range(pf):
                        vals[q] += gq[q][k] * pv
            row.append([vals[q] / sig[q] for q in range(pf)])
            for q in range(pf):
                integ[q] += (vals[q] / sig[q]) ** 2 * step * step
        grid.append(row)
    return integ, grid, lim, step, pf


def undet_mc(job):
    fam, g, fwhm, half, seed, kstars = job
    integ, grid, lim, step, pf = undet_case(fam, g, fwhm, half)
    rng = seeded("undet", seed)
    neq = n_eq_psf(fam, g, fwhm)
    lam_u = 0.01 / neq
    f_nu = NU_REF * math.sqrt(neq)
    area = (2 * lim) ** 2
    mean = [0.0] * pf
    var = [0.0] * pf
    nstep = len(grid)
    for _ in range(kstars):
        # numero di Poisson per inversione
        mu = lam_u * area
        nsrc = 0
        acc = math.exp(-mu)
        cum = acc
        u = rng.random()
        while u > cum:
            nsrc += 1
            acc *= mu / nsrc
            cum += acc
        tot = [0.0] * pf
        for _ in range(nsrc):
            jx = min(nstep - 1, int(rng.random() * nstep))
            jy = min(nstep - 1, int(rng.random() * nstep))
            cell = grid[jy][jx]
            for q in range(pf):
                tot[q] += f_nu * cell[q]
        for q in range(pf):
            mean[q] += tot[q]
            var[q] += tot[q] * tot[q]
    return integ, [m / kstars for m in mean], [v / kstars for v in var]


def sec_undet():
    kstars = 20000
    jobs = [(fam, g, 3.0, 9, 5100 + i, kstars) for i, (fam, g, _) in enumerate(CROWD_PROFILES)]
    res = pmap(undet_mc, jobs)
    worst_chi = 0.0
    worst_sd = 0.0
    worst_mean = 0.0
    worst_abs = 0.0
    for (fam, g, label), (integ, mean, var) in zip(CROWD_PROFILES, res):
        sd = [math.sqrt(v) for v in var]
        se = [s1 / math.sqrt(kstars) for s1 in sd]
        print(f"{label}: χ_u = {[round(v, 3) for v in integ]}; con ε = 0,01 e flussi f_ν (ν = 5): media/σ_q "
              f"{[round(v, 4) for v in mean]} (errore standard {[round(v, 4) for v in se]}), dev. st./σ_q {[round(v, 3) for v in sd]}")
        worst_chi = max(worst_chi, max(integ))
        worst_sd = max(worst_sd, max(sd))
        worst_mean = max(worst_mean, max(abs(mean[q]) / se[q] for q in range(len(mean))))
        worst_abs = max(worst_abs, max(abs(v) for v in mean))
    print(f"massimo di χ_u: {worst_chi:.3f}; massimo della dev. st.: {worst_sd:.3f} σ_q (bound ν·√ε_max = 0,50); "
          f"massimo di |media|: {worst_abs:.4f} σ_q ({worst_mean:.2f} errori standard)")
    check(worst_chi <= 1.0, "χ_u supera 1: la maggiorazione di Young non vale")
    check(worst_sd <= NU_REF * math.sqrt(0.01), "la deviazione delle sorgenti non rilevate supera ν·√ε_max")
    check(worst_abs <= 0.01, "la media dell'effetto delle sorgenti non rilevate supera 0,01 σ")
    ucheck(worst_chi, "0,23", "Fatto (V, `undet`)")
    ucheck(worst_sd, "0,24", "Fatto (V, `undet`)")


# --- field: variabilità sul campo ------------------------------------------------------------------------------
DELTA_TOL = (0.05, 0.05, 0.05, 0.10)      # tolleranze δ_q su (ln FWHM_eq, e₁, e₂, γ)


def basis(xi, eta):
    return [1.0, xi, eta, xi * xi + eta * eta, xi * xi - eta * eta, 2.0 * xi * eta]


def field_wald(cov_c, coef, positions, zv, pf):
    """Test dei termini non costanti (C-04 §6.7) dal fit del modello di campo in q = (ln FWHM_eq, e₁, e₂[, γ]):
    per ogni (k, q) escursione stimata Δ = c_k,q·PV_k, σ_Δ, variazione minima rilevabile, esito."""
    phis = [basis(x, y) for x, y in positions]
    out = []
    for k in range(1, 6):
        vals = [phi[k] for phi in phis]
        pv = max(vals) - min(vals)
        for q in range(pf):
            idx = k * pf + q
            sd = math.sqrt(cov_c[idx][idx]) * pv
            delta = coef[idx] * pv
            out.append((k, q, delta, sd, DELTA_TOL[q] + (zv + Z_B) * sd, abs(delta) - DELTA_TOL[q] > zv * sd))
    return out


def field_info(fam, ths, s_list, positions, pf):
    """Covarianza attesa dei coefficienti del modello di campo (in q) dall'informazione ridotta di ogni stella in θ,
    alla forma vera `ths[i]` di ciascuna."""
    dim = 6 * pf
    info = [[0.0] * dim for _ in range(dim)]
    for i, (x, y) in enumerate(positions):
        phi = basis(x, y)
        s = s_list[i]
        tj = theta_jac(fam, q_of(fam, ths[i]))
        st = [[sum(s[a][b2] * tj[b2][c] for b2 in range(pf)) for c in range(pf)] for a in range(pf)]
        sq = [[sum(tj[b2][a] * st[b2][c] for b2 in range(pf)) for c in range(pf)] for a in range(pf)]
        for k in range(6):
            for l in range(6):
                w = phi[k] * phi[l]
                for a in range(pf):
                    row = info[k * pf + a]
                    for c in range(pf):
                        row[l * pf + c] += w * sq[a][c]
    return inverse(info)


def geometry_constants(w, h, n=240):
    """a_k = PV_k/√Var(φ_k | costante e altri termini) per stelle uniformi su un frame W×H, coordinate normalizzate
    col semidiagonale."""
    half_diag = 0.5 * math.hypot(w, h)
    xs = [((i + 0.5) / n - 0.5) * w / half_diag for i in range(n)]
    ys = [((j + 0.5) / n - 0.5) * h / half_diag for j in range(n)]
    m = [[0.0] * 6 for _ in range(6)]
    lo = [math.inf] * 6
    hi = [-math.inf] * 6
    for y in ys:
        for x in xs:
            phi = basis(x, y)
            for a in range(6):
                lo[a] = min(lo[a], phi[a])
                hi[a] = max(hi[a], phi[a])
                for c in range(6):
                    m[a][c] += phi[a] * phi[c]
    npt = n * n
    m = [[v / npt for v in row] for row in m]
    prec = inverse(m)
    return [(hi[k] - lo[k]) * math.sqrt(prec[k][k]) for k in range(1, 6)]


def frame_field(job):
    """Un frame con N stelle sul campo (uniformi su un frame 3:2). Forma costante (`kvar` = 0), oppure ln FWHM_eq
    che varia col termine `kvar` con escursione Δ* sulle stelle: Δ* = δ + (z_V + z_β)·σ_Δ(Δ*), con σ_Δ
    dall'informazione di Fisher alla forma vera di ogni stella (punto fisso, 6 iterazioni). Fit congiunto a forma
    comune, poi fit del modello di campo dal punto del primo, e test dei termini non costanti. Con `kvar` < 0 il termine
    è −kvar e l'escursione è la variazione minima rilevabile calcolata a PSF costante (σ_Δ alla forma comune)."""
    fam, g, fwhm, half, snr, n, nrule, seed, kvar = job
    at_const = kvar < 0
    kvar = abs(kvar)
    rule = rule_points(nrule)
    rng = seeded("field", seed)
    w, h = 3.0, 2.0
    half_diag = 0.5 * math.hypot(w, h)
    pos = [((rng.random() - 0.5) * w / half_diag, (rng.random() - 0.5) * h / half_diag) for _ in range(n)]
    th0 = shape_from(fam, g, fwhm) + ([g] if fam == "m" else [])
    flux = flux_for_snr(fam, rule, half, th0, snr)
    centers = [(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)) for _ in range(n)]
    pf = len(th0)
    zv = Z_V[pf]
    pts = stamp_points(0, 0, half)
    ths = [th0] * n
    target = 0.0
    if kvar:
        vals = [basis(x, y)[kvar] for x, y in pos]
        pv = max(vals) - min(vals)
        target = DELTA_TOL[0]
        for _ in range(1 if at_const else 6):
            if not at_const:
                ths = [shape_from(fam, g, fwhm * math.exp(target / pv * vals[i])) + ([g] if fam == "m" else []) for i in range(n)]
            s_list = []
            for i in range(n):
                st = Star(pts, [0.0] * len(pts), [1.0] * len(pts), [centers[i][0], centers[i][1], flux, 0.0])
                _, hh, gg, _ = blocks(fam, rule, st, st.nu, ths[i], True)
                s_list.append(reduce_star(hh, gg, 0.0, [0.0] * 4)[2])
            ref = field_wald(field_info(fam, ths, s_list, pos, pf), [0.0] * (6 * pf), pos, zv, pf)
            target = [r for r in ref if r[0] == kvar and r[1] == 0][0][4]
        ths = [shape_from(fam, g, fwhm * math.exp(target / pv * vals[i])) + ([g] if fam == "m" else []) for i in range(n)]
    stars = [make_star(fam, rule, rng, (0, 0), half, [centers[i][0], centers[i][1], flux, 0.0], ths[i], 1.0, pos=pos[i])
             for i in range(n)]
    res = joint_fit(fam, rule, stars, th0, 1.0, float(half), want_bias=False)
    if not res.ok or (fam == "m" and not res.free_g):
        return None
    st2 = [Star(s.pts, s.x, s.w, res.nus[i]) for i, s in enumerate(stars)]
    fld = joint_fit(fam, rule, st2, res.th, 1.0, float(half), want_bias=False, design=[basis(x, y) for x, y in pos])
    if not fld.ok:
        return None
    test = field_wald(fld.cov, fld.th, pos, zv, pf)
    zs = [(t[2] / t[3]) for t in test]
    hit = any(t[5] for t in test if t[0] == kvar and t[1] == 0) if kvar else any(t[5] for t in test)
    return zs, hit, any(t[5] for t in test), fld.iters, target


def sec_field():
    a11 = geometry_constants(1.0, 1.0)
    a32 = geometry_constants(3.0, 2.0)
    print("costanti geometriche a_k (stelle uniformi): 1:1 " + ", ".join(fmt(v, 2) for v in a11) + "; 3:2 " + ", ".join(fmt(v, 2) for v in a32))
    row = "| 1:1 | " + " | ".join(fmt(v, 2) for v in a11) + " |"
    check(row in base.contract_lines(), f"riga della tabella (V, `field`) assente o diversa: {row}")
    row = "| 3:2 | " + " | ".join(fmt(v, 2) for v in a32) + " |"
    check(row in base.contract_lines(), f"riga della tabella (V, `field`) assente o diversa: {row}")
    # esempio della variazione minima rilevabile: P-GAUSS, 100 stelle a F/σ_F = 20, stampo a ±3 FWHM (c_F di `fisher`)
    h, th, _, _ = star_info("g", 0.0, 3.0, 9)
    sf, sq = sigma_q("g", th, h)
    c_f = sq[0] / sf
    for k, lit in ((0, "0,116"), (2, "0,162")):
        mdv = DELTA_TOL[0] + (Z_V[3] + Z_B) * a32[k] * c_f / (20.0 * math.sqrt(100.0))
        print(f"variazione minima rilevabile di FWHM_eq, termine {k + 1}, 100 stelle a F/σ_F = 20, frame 3:2: {mdv:.3f}")
        vcheck(mdv, lit, "Fatto (V, `field`): esempio")
    # livello: PSF costante
    n, k0 = 40, 300
    jobs = [("g", 0.0, 2.5, 7, 20.0, n, 1, 20000 + i, 0) for i in range(k0)]
    res = [r for r in pmap(frame_field, jobs) if r is not None]
    zs = [z for r in res for z in r[0]]
    sd = math.sqrt(sum(z * z for z in zs) / len(zs))
    tail = sum(1 for z in zs if abs(z) > 2.5758) / len(zs)
    nvar = sum(1 for r in res if r[2])
    print(f"PSF costante, {len(res)} frame di {n} stelle: {len(zs)} statistiche Δ/σ_Δ, rms {sd:.3f}, frazione con |z| > 2,5758 "
          f"{tail:.4f} (attesa 0,0100), frame dichiarati variabili {nvar}")
    check(len(res) == k0, "fit falliti nel controllo di livello")
    check(nvar == 0, "falsi `psf_variable` con PSF costante")
    check(len(zs) == 15 * k0, "numero di statistiche diverso da 15 per frame")
    steps = sum(r[3] for r in res) / len(res)
    print(f"passi medi del fit del modello di campo: {steps:.2f}")
    vcheck(steps, "7,8", "Costo di G-PSF")
    vcheck(sd, "0,99", "Fatto (V, `field`): livello")
    vcheck(tail, "0,0098", "Fatto (V, `field`): livello")


def field_power(kvar, label, name, lit, lit_e, at_const=False):
    """Potenza del test: ln FWHM_eq che varia col termine `kvar`, con escursione Δ* al punto fisso della variazione
    minima rilevabile (potenza 0,90 al primo ordine), oppure (`at_const`) pari alla variazione minima rilevabile
    calcolata a PSF costante, che non garantisce 0,90; 200 frame di 40 stelle."""
    n, k1 = 40, 200
    kj = -kvar if at_const else kvar
    seed0 = 60000 if at_const else 30000
    jobs = [("g", 0.0, 2.5, 7, 20.0, n, 1, seed0 + 1000 * kvar + i, kj) for i in range(k1)]
    res = [r for r in pmap(frame_field, jobs) if r is not None]
    frac = sum(1 for r in res if r[1]) / len(res)
    exc = sum(r[4] for r in res) / len(res)
    print(f"variazione {label} di FWHM_eq con escursione media {exc:.3f}{' (Δ^min a PSF costante)' if at_const else ''}: "
          f"rilevata in {frac:.3f} dei {len(res)} frame (errore standard {math.sqrt(0.09 / len(res)):.3f})")
    check(len(res) == k1, f"fit falliti nel controllo di potenza ({label})")
    if at_const:
        check(frac < 0.9 - 3.5 * math.sqrt(0.09 / len(res)), f"potenza ({label}) a Δ^min costante non sotto 0,90: {frac}")
        anchor = f"Fatto (V, `{name}`): garanzia"
    else:
        check(abs(frac - 0.9) <= 3.5 * math.sqrt(0.09 / len(res)), f"potenza ({label}) incompatibile con 0,90: {frac}")
        anchor = f"Fatto (V, `{name}`): {'variazione radiale' if kvar == 3 else 'gradiente'}"
    vcheck(frac, lit, anchor)
    vcheck(exc, lit_e, anchor)


def sec_fieldrad():
    field_power(3, "radiale", "fieldrad", "0,905", "0,22")
    field_power(3, "radiale", "fieldrad", "0,765", "0,21", at_const=True)


def sec_fieldlin():
    field_power(1, "lineare", "fieldlin", "0,905", "0,15")


# --- psf01: K dalle binomiali esatte ---------------------------------------------------------------------------
def binom_cdf_table(k, p):
    """CDF di Bin(k, p) per x = 0…k, in doppia precisione (pmf dal logaritmo)."""
    logp = math.log(p)
    logq = math.log1p(-p)
    out = []
    acc = 0.0
    for x in range(k + 1):
        acc += math.exp(math.lgamma(k + 1) - math.lgamma(x + 1) - math.lgamma(k - x + 1) + x * logp + (k - x) * logq)
        out.append(min(1.0, acc))
    return out


def power_upper(k, pi0, p1, alpha):
    """Criterio «FAIL se l'estremo superiore Clopper–Pearson unilaterale a livello alpha è < pi0»: FAIL ⇔ X ≤ x_c con
    x_c = max{x: P(Bin(k, pi0) ≤ x) < alpha}. Restituisce P(non FAIL | p1) e P(FAIL | pi0)."""
    c0 = binom_cdf_table(k, pi0)
    xc = -1
    for x in range(k + 1):
        if c0[x] < alpha:
            xc = x
        else:
            break
    if xc < 0:
        return 1.0, 0.0
    c1 = binom_cdf_table(k, p1)
    return 1.0 - c1[xc], c0[xc]


def k_min(pi0, p1, alpha, beta, start, step):
    k = start
    while True:
        miss, _ = power_upper(k, pi0, p1, alpha)
        if miss <= beta:
            return k
        k += step
        if k > 200000:
            raise ValueError("K oltre 200 000")


def power_lower(k, pi0, p1, alpha):
    """Criterio «FAIL se l'estremo inferiore Clopper–Pearson unilaterale a livello alpha è > pi0»: FAIL ⇔ X ≥ x_c con
    x_c = min{x: P(Bin(k, pi0) ≥ x) < alpha}. Restituisce P(non FAIL | p1)."""
    c0 = binom_cdf_table(k, pi0)
    xc = None
    for x in range(1, k + 1):
        if 1.0 - c0[x - 1] < alpha:
            xc = x
            break
    if xc is None:
        return 1.0
    c1 = binom_cdf_table(k, p1)
    return c1[xc - 1]


def sec_psf01():
    thr = Z975 * (1.0 + M_P_PSF)
    p_eff = 2.0 * norm_cdf(thr) - 1.0
    p_alt = 2.0 * norm_cdf(thr / math.sqrt(1.5)) - 1.0
    p_bnd = 2.0 * norm_cdf(Z975) - 1.0
    print(f"PSF-01: soglia {thr:.4f}·σ_CR; proporzione attesa: efficiente {p_eff:.4f}, σ = (1 + m_P)σ_CR {p_bnd:.4f}, "
          f"varianza 1,5 volte {p_alt:.4f}")
    vcheck(p_eff, "0,9689", "| PSF-01 |")
    vcheck(p_alt, "0,9216", "| PSF-01 |")
    for m, lit in ((1, "2840"), (32, "3700"), (256, "4190")):
        k = k_min(0.95, p_alt, 1e-3 / m, 1e-3, 1000, 10)
        miss, _ = power_upper(k, 0.95, p_alt, 1e-3 / m)
        false_fail = 1.0 - power_upper(k, 0.95, p_eff, 1e-3 / m)[0]
        print(f"   m = {m}: K = {k}; P(non FAIL | varianza 1,5) = {miss:.2e}; P(FAIL | efficiente) = {false_fail:.1e}")
        vcheck(float(k), lit, "Fatto (V, `psf01`)")
        check(false_fail <= 1e-6, f"falso FAIL dello stimatore efficiente troppo alto a m = {m}: {false_fail}")
    old = 2.0 * norm_cdf(Z975 * 1.25 / math.sqrt(1.5)) - 1.0
    print(f"con m_P = 0,25 la proporzione dell'alternativa sarebbe {old:.4f} > 0,95")
    vcheck(old, "0,9545", "Fatto (V, `psf01`)")
    # PSF-03: copertura del bound di affollamento, π₀ = 0,99 contro 0,95
    k3 = k_min(0.99, 0.95, 1e-3, 1e-3, 100, 10)
    print(f"PSF-03: K = {k3} (copertura 0,99 contro 0,95, α = β = 10⁻³)")
    vcheck(float(k3), "620", "| PSF-03 |")
    check(any("copertura per frame `0,95` invece di `0,99` dà FAIL con probabilità `≥ 1 − 10⁻³`" in seg
              for seg in base.segments("| PSF-03 |")), "PSF-03 (a): ipotesi del conto di K non scritte")
    # PSF-05: griglia di §9.3, 15 configurazioni di livello e 11 di potenza, Bonferroni su m = 26
    m5 = 15 + 11
    # (a) falsi `psf_variable`, livello 10⁻³ contro 10⁻²
    k5a = 100
    while power_lower(k5a, 1e-3, 1e-2, 1e-3 / m5) > 1e-3:
        k5a += 10
    print(f"PSF-05 (a): K = {k5a} (falsi 10⁻³ contro 10⁻², m = {m5})")
    vcheck(float(k5a), "2560", "| PSF-05 |")
    # PSF-05 (b): escursione con potenza 0,95 al primo ordine; il criterio chiede 0,90 e rifiuta 0,80
    z95 = norm_ppf(0.95)
    vcheck(z95, "1.6449", "| PSF-05 |")
    k5b = k_min(0.90, 0.80, 1e-3 / m5, 1e-3, 100, 10)
    print(f"PSF-05 (b): K = {k5b} (rilevazione 0,90 contro 0,80, m = {m5})")
    vcheck(float(k5b), "620", "| PSF-05 |")


# --- margin: varianti al margine di PSF-01, dominio della griglia di PSF-05 --------------------------------------
def star_unc(fam, g, fwhm, half, e1=0.0, e2=0.0):
    """σ di ln FWHM_eq, σ_e (radice del maggiore autovalore della covarianza di (e₁, e₂)) e σ_γ di una stella, per unità
    di F/σ_F (forma, centro, flusso e fondo liberi; γ libera per P-MOFFAT): le grandezze di r_i del margine (§6.7)."""
    h, th, _, _ = star_info(fam, g, fwhm, half, e1, e2)
    cov = inverse(h)
    pf = len(h) - 4
    jac = q_jac(fam, th, pf)
    sh = [[cov[4 + a][4 + c] for c in range(pf)] for a in range(pf)]
    qc = [[quad(sh, jac[k], jac[l]) for l in range(pf)] for k in range(pf)]
    sf = math.sqrt(cov[2][2])
    a, b, c = qc[1][1], qc[1][2], qc[2][2]
    se = math.sqrt(0.5 * (a + c) + math.sqrt(0.25 * (a - c) ** 2 + b * b))
    return math.sqrt(qc[0][0]) / sf, se / sf, (math.sqrt(qc[3][3]) / sf if pf == 4 else 0.0)


A_K_32 = {1: 3.45, 3: 5.92, 4: 5.92, 5: 5.95}       # a_k del frame 3:2 (tabella di §6.7, V `field`)


def psf05_margin(fam, g, fwhm, n, s, var, power):
    """Margine residuo (ln FWHM, γ) della configurazione di PSF-05: stella all'estremo dell'escursione centrata,
    con z_c·r (e z_c·σ_γ) della stella più z_c deviazioni standard di θ⁰ (1/√N_fit volte quelle della stella)."""
    half, f_lo = 12, 1.0
    f_max = float(half)
    zv = Z_V[4 if fam == "m" else 3]
    cl, ce, cg = star_unc(fam, g, fwhm, half)
    dq = {"ln": 0.0, "e": 0.0, "g": 0.0}
    if var:
        k, qn = var
        delta = 0.10 if qn == "g" else 0.05
        cq = {"ln": cl, "e": ce, "g": cg}[qn]
        dq[qn] = delta + ((zv + norm_ppf(0.95)) * A_K_32[k] * cq / (s * math.sqrt(n)) if power else 0.0)
    infl = Z_C * (1.0 + 1.0 / math.sqrt(n)) / s
    m_ln = m_g = 9.0
    for sgn in (-1.0, 1.0):
        f_ext = fwhm * math.exp(sgn * dq["ln"] / 2.0)
        e_ext = dq["e"] / 2.0
        g_ext = max(0.0, g + sgn * dq["g"] / 2.0)
        ul, ue, ug = star_unc(fam, g_ext, f_ext, half, e_ext, 0.0)
        axis = 0.25 * math.log((1.0 + e_ext) / (1.0 - e_ext))      # ln FWHM_maj − ln FWHM_eq
        r = (ul + ue) * infl
        m_ln = min(m_ln, math.log(f_max) - (math.log(f_ext) + axis + r), math.log(f_ext) - axis - r - math.log(f_lo))
        if fam == "m":
            m_g = min(m_g, 2.0 / 3.0 - (g_ext + ug * infl))
    return m_ln, m_g


PSF05_GRID = (
    # (a) livello: (fam, γ, FWHM, N_fit, F/σ_F, (termine, grandezza) o None)
    ("g", 0.0, 3.0, 40, 20, None), ("g", 0.0, 3.0, 6, 20, None), ("g", 0.0, 3.0, 10, 20, None),
    ("g", 0.0, 1.5, 40, 40, None), ("g", 0.0, 6.0, 40, 20, None), ("g", 0.0, 3.0, 40, 100, None),
    ("m", 0.4, 3.0, 40, 20, None), ("m", 0.02, 3.0, 40, 20, None),
    ("g", 0.0, 3.0, 40, 20, (3, "ln")), ("g", 0.0, 3.0, 40, 20, (1, "ln")), ("g", 0.0, 3.0, 40, 20, (4, "ln")),
    ("g", 0.0, 3.0, 40, 20, (3, "e")), ("g", 0.0, 3.0, 40, 20, (5, "e")), ("m", 0.4, 3.0, 40, 20, (3, "g")),
    ("g", 0.0, 3.0, 6, 20, (3, "ln")),
    # (b) potenza
    ("g", 0.0, 3.0, 40, 20, (3, "ln")), ("g", 0.0, 3.0, 40, 20, (1, "ln")), ("g", 0.0, 3.0, 40, 20, (4, "ln")),
    ("g", 0.0, 3.0, 40, 20, (5, "ln")), ("g", 0.0, 3.0, 40, 20, (3, "e")), ("g", 0.0, 3.0, 40, 20, (5, "e")),
    ("g", 0.0, 3.0, 10, 20, (3, "ln")), ("g", 0.0, 1.5, 40, 40, (3, "ln")), ("g", 0.0, 6.0, 40, 20, (3, "ln")),
    ("m", 0.4, 3.0, 40, 20, (3, "ln")), ("m", 0.4, 3.0, 40, 40, (3, "g")),
)


def sec_margin():
    if Z_C is None:
        sec_const()
    for anchor, frags in (("| PSF-01 |", ("(`min_fwhm_px = 1,5`, `m = 15`)", "`k ∈ {2; 2,5}`", "`F/σ_F = 20`",
                                          "centro a `(0,3; −0,2)` px", "`F/σ_F` vero uniforme in `[20; 40]`",
                                          "`0,455` (`k = 2`) e `0,764` (`k = 2,5`)")),
                          ("| PSF-05 |", ("FWHM 3 px, `m = 25` (`F_max = 12` px), `min_fwhm_px = 1`, `N_fit = 40`, `F/σ_F` vero 20",
                                          "nelle configurazioni a FWHM 1,5 px e in quella di potenza del termine `k = 3` di `γ`, `F/σ_F` vero 40",
                                          "a FWHM 1,5 px con `F/σ_F` vero 20 il margine sarebbe")),
                          ("| T-M3E-PSF-05 |", ("FWHM 1,5-6 px con `m = 25` e `min_fwhm_px = 1`",
                                                "`F/σ_F` 40 a FWHM 1,5 px e per la potenza di `γ`"))):
        for frag in frags:
            check(any(frag in seg for seg in base.segments(anchor)), f"ingresso del conto (V, `margin`) non scritto dopo {anchor}: {frag}")
    # PSF-01, varianti al margine: F_v = F_lo·exp(k·r_20(F_v)); r_i ∝ 1/(F/σ_F), ammessa se F/σ_F ≥ 20·z_c/k
    for k, lit_f, lit_a in ((2.0, "1,89", "0,455"), (2.5, "2,00", "0,764")):
        f_v = 1.5
        for _ in range(40):
            ul, ue, _ = star_unc("g", 0.0, f_v, 7)
            f_new = 1.5 * math.exp(k * (ul + ue) / 20.0)
            done = abs(f_new - f_v) < 1e-9 * f_v
            f_v = f_new
            if done:
                break
        check(done, f"punto fisso di F_v non raggiunto (k = {k})")
        ul, ue, _ = star_unc("g", 0.0, f_v, 7)
        r20 = (ul + ue) / 20.0
        s_star = 20.0 * Z_C / k
        check(abs(f_v * math.exp(-Z_C * r20 * 20.0 / s_star) - 1.5) < 1e-6, "soglia d'ammissione incoerente con F_v")
        adm = (40.0 - s_star) / 20.0
        print(f"PSF-01 al margine, k = {k}: F_v = {f_v:.4f} px (r_20 = {r20:.4f}), ammessa con F/σ_F ≥ {s_star:.3f}: "
              f"proporzione {adm:.4f}")
        check(0.1 < adm < 0.9, f"proporzione ammessa banale a k = {k}: {adm}")
        vcheck(f_v, lit_f, "(V, `margin`, margine)")
        vcheck(adm, lit_a, "(V, `margin`, margine)")
    # PSF-05: dominio di ogni configurazione della griglia, m = 25, min_fwhm_px = 1
    rows = pmap(_psf05_job, [(i, c) for i, c in enumerate(PSF05_GRID)])
    m_ln = min(r[1] for r in rows)
    m_g = min(r[2] for r in rows)
    for i, ml, mg in rows:
        print(f"   PSF-05 configurazione {i + 1}: margine ln FWHM {ml:.4f}" + (f", γ {mg:.4f}" if mg < 9.0 else ""))
    i_ln = min(rows, key=lambda r: r[1])[0]
    i_g = min(rows, key=lambda r: r[2])[0]
    print(f"PSF-05: margine minimo {m_ln:.4f} in ln FWHM (configurazione {i_ln + 1}), {m_g:.4f} in γ (configurazione {i_g + 1})")
    check(len(rows) == 26, "la griglia di PSF-05 non ha 26 configurazioni")
    check(i_ln == 22 and i_g == 13, f"configurazioni del margine minimo diverse da quelle scritte: {i_ln + 1}, {i_g + 1}")
    vcheck(m_ln, "0,070", "(V, `margin`, dominio)")
    vcheck(m_g, "0,046", "(V, `margin`, dominio)")
    low, _ = psf05_margin("g", 0.0, 1.5, 40, 20, None, False)
    print(f"PSF-05 a FWHM 1,5 px con F/σ_F 20: margine {low:.4f}")
    vcheck(low, "−0,066", "(V, `margin`, dominio)")


def _psf05_job(job):
    i, (fam, g, fwhm, n, s, var) = job
    ml, mg = psf05_margin(fam, g, fwhm, n, s, var, i >= 15)
    return i, ml, mg


SECTIONS = dict(const=sec_const, fisher=sec_fisher, nuisance=sec_nuisance, joint=sec_joint, jointm=sec_jointm, perstar=sec_perstar, crowd=sec_crowd, undet=sec_undet, field=sec_field, fieldrad=sec_fieldrad, fieldlin=sec_fieldlin, psf01=sec_psf01, margin=sec_margin)


def main(argv):
    names = argv[1:] or list(SECTIONS)
    for name in names:
        if name not in SECTIONS:
            sys.exit(f"c04_psf: sezione sconosciuta {name!r}; sezioni: {', '.join(SECTIONS)}")
    if "const" not in names:
        global Z_C, Z_B
        Z_C = norm_ppf(1.0 - 1e-3)
        Z_B = norm_ppf(1.0 - BETA_V)
        for ps in (3, 4):
            Z_V[ps] = norm_ppf(1.0 - ALPHA_V / (2.0 * N_TERMS * ps))
    for name in names:
        print(f"== {name}")
        SECTIONS[name]()
    if base.FAILS:
        sys.exit("c04_psf: controlli falliti:\n" + "\n".join(base.FAILS))
    print("c04_psf: tutti i controlli superati")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"c04_psf: errore inatteso: {type(e).__name__}: {e}")
