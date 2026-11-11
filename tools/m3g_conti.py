"""Conti di M3.g: piano di memoria del job warp.resample, limiti di max_file_bytes, tabelle e mappe, controllati nel loro posto.

Uso: python3 -S tools/m3g_conti.py            controlla ogni numero scritto nei documenti e stampa i conti
     python3 -S tools/m3g_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore atteso coincide con il calcolato e ogni documento citato contiene i valori nel posto che li
dichiara (riga, cella di tabella); altrimenti la diagnosi su stderr e uscita non nulla.

Documenti che citano i numeri: docs/contracts/ADR-06-budget-scheduler.md (Estensione M3.g), docs/contracts/ADR-03-pixel-maschere.md
(b.8, b.14), docs/contracts/ADR-09-algoritmi.md (riga C-06), docs/decisions/M3g-lacune.md (decisioni, tabelle degli stop e delle
costanti), plans/M3g.md (tabelle dei test), docs/test-matrix.md (sezione M3.g), tests/trace/M3g.tsv, tools/check.sh. Ogni costante
del modello di memoria è un limite, non una misura: la conferma l'unità che la usa, la verifica T-M3G-MEM-01.
"""

import importlib.util
import math
import os
import re
import sys

sys.dont_write_bytecode = True

# Costanti del modello di memoria (ADR-06, Estensione M3.g): limiti dichiarati, non misure.
Q_R = 192         # byte di una voce di riga: sample_ref, chiave del nodo sull'heap e peso f64 (tetto)
Q_CELL = 64       # byte di una cella dell'impronta: indice, area f64, validità
TAB = 2**20       # tabelle dei kernel e tabella di Lanczos
F_T = 2**14       # accumulatori e scalari di un task
MARGIN = 2**20    # margine M come in R3.1
D_BUF = 2**20     # buffer di lettura dello staging nel finalize
MAX_HEADER_CARDS = 10000
HDUS = 5          # primario, INVALID, COVERAGE, VARIANCE, CHANCOV
HB = HDUS * (MAX_HEADER_CARDS * 80 + 2 * 2880)
H_R = 2 * 8 * MAX_HEADER_CARDS * 80   # header del frame di riferimento: letto (max_hdus) più card analizzate
WORKERS_CPU = 4   # C della tabella di riferimento
BUDGET_WIDE = 536870912


def plan(wo, ho, npl, var, k, q, ru, up, nf, rr, rw, peak_in, e):
    so = wo * ho
    per_sample = npl * (2 * e + 2 + e * var) + 3 * e * k
    a_out = so * per_sample
    enc = a_out + HB
    r_in = 160 * (rr + rw)
    q_eff = q * (2 * ru + 1) ** 2
    per_task_w = npl * q_eff * Q_R + nf * Q_CELL + F_T
    shared_w = peak_in + up + r_in + H_R + TAB + a_out + enc + MARGIN
    w_min = shared_w + per_task_w
    t = min(64, max(1, math.ceil(ho / 16)))
    tt = math.ceil(ho / t)
    out_band = t * wo * per_sample
    per_task_b = out_band + per_task_w
    tpl = 2**20 + 2880 + 2 * (HB + HDUS * 2880 * math.ceil(8 * npl * wo / 2880)) + 34 * npl * wo
    g_o = 3 + var + k
    shared_b = peak_in + up + r_in + H_R + TAB + tpl + 32 * tt * g_o + MARGIN + D_BUF
    b_min = shared_b + per_task_b
    return {"per_sample": per_sample, "a_out": a_out, "enc": enc, "r_in": r_in, "q_eff": q_eff,
            "per_task_w": per_task_w, "shared_w": shared_w, "w_min": w_min, "t": t, "T": tt,
            "out_band": out_band, "per_task_b": per_task_b, "tpl": tpl, "g_o": g_o, "shared_b": shared_b,
            "b_min": b_min, "z": a_out}


BASE = dict(wo=1000, ho=1000, npl=3, var=1, k=1, q=16, ru=2, up=8_000_000, nf=16, rr=65536, rw=65536,
            peak_in=84_000_000, e=4)
MONO = dict(wo=1000, ho=1000, npl=1, var=1, k=0, q=36, ru=0, up=0, nf=16, rr=65536, rw=0, peak_in=20_000_000, e=4)

MULTI = dict(wo=1000, ho=1000, npl=3, var=1, k=0, q=4, ru=0, up=0, nf=16, rr=65536, rw=0, peak_in=60_000_000, e=4)


def workers_whole(p, b):
    return min(WORKERS_CPU, p["T"], (b - p["shared_w"]) // p["per_task_w"])


def workers_blocks(p, b):
    return min(WORKERS_CPU, p["T"], (b - p["shared_b"]) // p["per_task_b"])


def fmt(x):
    return f"{x:,}".replace(",", " ")


def mib(per_sample):
    """max_file_bytes in MiB per un dato numero di byte per campione: 2^28 campioni più 16 MiB."""
    total = 2**28 * per_sample + 16 * 2**20
    if total % 2**20:
        sys.exit("m3g_conti: max_file_bytes non è un multiplo intero di MiB")
    return total // 2**20


def model():
    return {"base": plan(**BASE), "mono": plan(**MONO), "multi": plan(**MULTI)}


def expected_cases(m):
    """Righe ga..gx: nome -> (B atteso, sottostringhe attese nella colonna Atteso, sottostringa attesa nella colonna Variante)."""
    b, o, mp = m["base"], m["mono"], m["multi"]
    invalid = "stop `invalid_input`, `resources.planner_input`"

    def whole(p, w, peak):
        return ["`whole`", f"workers {w}", f"`peak` {fmt(peak)}"]

    def blocks(p, w, peak):
        return ["`blocks`", f"workers {w}", f"`peak` {fmt(peak)}"]

    def stop(minimum):
        return [f"`minimum_feasible_bytes` {fmt(minimum)}"]

    cases = {
        "ga": (b["w_min"], whole(b, workers_whole(b, b["w_min"]), b["shared_w"] + workers_whole(b, b["w_min"]) * b["per_task_w"]), ""),
        "gb": (b["w_min"] - 1, blocks(b, workers_blocks(b, b["w_min"] - 1),
                                      b["shared_b"] + workers_blocks(b, b["w_min"] - 1) * b["per_task_b"])
               + [f"`t` {b['t']}", f"`T` {b['T']}"], ""),
        "gc": (b["b_min"], blocks(b, workers_blocks(b, b["b_min"]), b["b_min"]), ""),
        "gd": (b["b_min"] - 1, stop(b["b_min"]), ""),
        "ge": (b["w_min"] - 1, stop(b["w_min"]) + ["«scratch non dichiarato»"], "senza `scratch`"),
        "gf": (b["b_min"], ["`spill.quota_exceeded`"], f"quota {fmt(b['z'] - 1)}"),
        "gg": (b["w_min"], blocks(b, workers_blocks(b, b["w_min"]),
                                  b["shared_b"] + workers_blocks(b, b["w_min"]) * b["per_task_b"]), "`checkpoint` dichiarato"),
        "gh": (b["w_min"], ["stop `invalid_input`, `resample.checkpoint_scratch`"], "`checkpoint` senza `scratch`"),
        "gi": (b["b_min"], [f"`peak` {fmt(b['shared_b'] + 2 * b['per_task_b'])}", "stop"], "workers 2 espliciti"),
        "gj": (BUDGET_WIDE, whole(b, workers_whole(b, BUDGET_WIDE),
                                   b["shared_w"] + workers_whole(b, BUDGET_WIDE) * b["per_task_w"]), ""),
        "gk": (o["w_min"], whole(o, workers_whole(o, o["w_min"]), o["w_min"]), "mono"),
        "gl": (o["w_min"] - 1, blocks(o, workers_blocks(o, o["w_min"] - 1),
                                      o["shared_b"] + workers_blocks(o, o["w_min"] - 1) * o["per_task_b"]), "mono"),
        "gm": (o["b_min"], blocks(o, workers_blocks(o, o["b_min"]), o["b_min"]), "mono"),
        "gn": (o["b_min"] - 1, stop(o["b_min"]), "mono"),
        "go": (BUDGET_WIDE, [invalid], "`registration_k` = 3"),
        "gp": (BUDGET_WIDE, [invalid], "`frame_count` 1"),
        "gq": (BUDGET_WIDE, [invalid], "`resample_planes` = 17"),
        "gr": (BUDGET_WIDE, [invalid], "`resample_taps` = 9"),
        "gs": (BUDGET_WIDE, [invalid], "`resample_footprint_cells` = 0"),
        "gt": (BUDGET_WIDE, [invalid], "`resample_upstream_radius` = 2, `resample_upstream_bytes` = 0"),
        "gu": (BUDGET_WIDE, [invalid], "`resample_registration_bytes` = 0"),
        "gv": (BUDGET_WIDE, [invalid], "`out_sample_bytes` = 16"),
        "gw": (BUDGET_WIDE, [invalid], "`resample_variance` = 2"),
        "gx": (BUDGET_WIDE, [invalid], "`resample_out_width` = 0 e `resample_taps` = 16"),
        "gy": (mp["w_min"], whole(mp, workers_whole(mp, mp["w_min"]), mp["w_min"]), "`multi_plane`, 3 piani, `resample_channel_block` = 0"),
        "gz": (b["w_min"] - 1, ["stop `invalid_input`, `resample.checkpoint_scratch`"], "`checkpoint` senza `scratch`"),
        "gba": (BUDGET_WIDE, [invalid], "`resample_channel_block` = 1 e `resample_planes` = 1"),
        "gbb": (BUDGET_WIDE, [invalid], "`resample_channel_block` = 1 e `resample_variance` = 0"),
    }
    # Controlli interni del modello: i valori usati per decidere il ramo.
    if workers_whole(b, b["w_min"]) != 1 or b["w_min"] - 1 >= b["shared_w"] + b["per_task_w"]:
        sys.exit("m3g_conti: il caso ga non è al confine di W_min")
    if o["b_min"] >= o["w_min"] or b["b_min"] >= b["w_min"]:
        sys.exit("m3g_conti: B_min deve essere sotto W_min nei casi di riferimento")
    return cases


def report(m):
    lines = []
    for name, v in m.items():
        lines.append(f"{name}: " + ", ".join(f"{key}={fmt(val)}" for key, val in v.items()))
    for name, p in m.items():
        for lab, b in (("w_min", p["w_min"]), ("w_min-1", p["w_min"] - 1), ("b_min", p["b_min"]),
                       ("b_min-1", p["b_min"] - 1), ("wide", BUDGET_WIDE)):
            ww = workers_whole(p, b) if b >= p["shared_w"] else None
            wb = workers_blocks(p, b) if b >= p["shared_b"] else None
            lines.append(f"{name} B={lab}={fmt(b)} workers whole={ww} blocks={wb}")
        lines.append(f"{name} peak 2 worker blocks={fmt(p['shared_b'] + 2 * p['per_task_b'])}")
    lines.append(f"H_g={fmt(HB)}")
    lines.append(f"max_file_bytes 26 byte/campione={fmt(mib(26))} MiB; 34 byte/campione={fmt(mib(34))} MiB")
    return lines


# --- lettura dei documenti -------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADR06 = "docs/contracts/ADR-06-budget-scheduler.md"
ADR03 = "docs/contracts/ADR-03-pixel-maschere.md"
ADR09 = "docs/contracts/ADR-09-algoritmi.md"
LACUNE = "docs/decisions/M3g-lacune.md"
PLAN = "plans/M3g.md"
MATRIX = "docs/test-matrix.md"
TSV = "tests/trace/M3g.tsv"
CHECK_SH = "tools/check.sh"
M3A = "plans/M3a.md"
SECTION = "## Estensione M3.g: piano del job del resampling"


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"m3g_conti: impossibile leggere {rel}: {exc}")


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


def cite(v):
    return fmt(v) if v >= 10000 else str(v)


def term_regex(label, value):
    return rf"`{re.escape(label)}` = (?:[^;`]*?= )?{re.escape(cite(value))}(?!\d)(?! \d{{3}})"


def check_terms(errors, rel, line, terms, who):
    for label, value in terms:
        if not re.search(term_regex(label, value), line):
            errors.append(f"{rel}: «{label}» di {who} non vale {cite(value)} nella riga «{line[:50]}»")


def table_rows(text, first_cell_re):
    rows = {}
    for ln in text.splitlines():
        m = re.match(rf"^\| ({first_cell_re}) \| (.*) \|$", ln)
        if m:
            rows[m.group(1)] = [c.strip() for c in m.group(2).split(" | ")]
    return rows


# --- controlli -------------------------------------------------------------------------------------

def check_adr06(errors, m):
    text = read(ADR06)
    sec = section(text, SECTION, ADR06, errors)
    if sec is None:
        return
    b, o, mp = m["base"], m["mono"], m["multi"]
    simboli = unique_line(errors, ADR06, sec, "Simboli:")
    if simboli:
        for needle in (f"`Q_r = {Q_R}`", f"`Q_c = {Q_CELL}`", "`T_tab = 2^20`", "`F_t = 2^14`", f"= {fmt(HB)}`",
                       "`D = 2^20`", "`H_g = 5·(max_header_cards·80 + 2·2880)",
                       f"`H_r = 2·max_hdus·max_header_cards·80 = {fmt(H_R)}`"):
            if simboli.count(needle) != 1:
                errors.append(f"{ADR06}: «{needle}» compare {simboli.count(needle)} volte nella riga dei simboli")
        if (TAB, F_T, D_BUF) != (2**20, 2**14, 2**20):
            errors.append("costanti dello script cambiate rispetto al testo")
    formulas = {
        "per_sample = ": "n_p·(2E + 2 + E·V) + 3·E·K",
        "R_in       = ": "160·(R_r + R_w)",
        "per_task_w = ": "n_p·q_eff·Q_r + n_f·Q_c + F_t",
        "shared_w   = ": "P + U + R_in + H_r + T_tab + A_out + enc + M",
        "TPL        = ": "2^20 + 2880 + 2·(H_g + 5·2880·ceil(8·n_p·W_o / 2880)) + 34·n_p·W_o",
        "G_o        = ": "3 + V + K",
        "shared_b   = ": "P + U + R_in + H_r + T_tab + TPL + 32·T·G_o + M + D",
        "q_eff      = ": "q·(2·r_u + 1)²",
        "out_band   = ": "t·W_o·per_sample",
    }
    for prefix, formula in formulas.items():
        ln = unique_line(errors, ADR06, sec, prefix)
        if ln is not None and formula not in ln:
            errors.append(f"{ADR06}: la formula «{prefix.strip()}» non è «{formula}»")
    ln = unique_line(errors, ADR06, sec, "- Whole, caso base:")
    if ln:
        check_terms(errors, ADR06, ln, [("per_sample", b["per_sample"]), ("A_out", b["a_out"]), ("enc", b["enc"]),
                                        ("R_in", b["r_in"]), ("q_eff", b["q_eff"]), ("per_task_w", b["per_task_w"]),
                                        ("shared_w", b["shared_w"]), ("W_min", b["w_min"])], "base")
    ln = unique_line(errors, ADR06, sec, "- Blocks, caso base:")
    if ln:
        check_terms(errors, ADR06, ln, [("T", b["T"]), ("out_band", b["out_band"]), ("per_task_b", b["per_task_b"]),
                                        ("TPL", b["tpl"]), ("G_o", b["g_o"]), ("shared_b", b["shared_b"]),
                                        ("B_min", b["b_min"]), ("Z", b["z"])], "base")
        if "`t` = min(64, max(1, ceil(1000 / 16))) = %d" % b["t"] not in ln:
            errors.append(f"{ADR06}: «t» del caso base non vale {b['t']}")
    ln = unique_line(errors, ADR06, sec, "- Mono `independent`")
    if ln:
        check_terms(errors, ADR06, ln, [("per_sample", o["per_sample"]), ("A_out", o["a_out"]), ("enc", o["enc"]),
                                        ("R_in", o["r_in"]), ("per_task_w", o["per_task_w"]),
                                        ("shared_w", o["shared_w"]), ("W_min", o["w_min"]), ("out_band", o["out_band"]),
                                        ("per_task_b", o["per_task_b"]), ("TPL", o["tpl"]), ("G_o", o["g_o"]),
                                        ("shared_b", o["shared_b"]), ("B_min", o["b_min"]), ("Z", o["z"])], "mono")
    ln = unique_line(errors, ADR06, sec, "- Multi_plane")
    if ln:
        check_terms(errors, ADR06, ln, [("per_sample", mp["per_sample"]), ("A_out", mp["a_out"]), ("per_task_w", mp["per_task_w"]),
                                        ("shared_w", mp["shared_w"]), ("W_min", mp["w_min"]), ("G_o", mp["g_o"]),
                                        ("shared_b", mp["shared_b"]), ("B_min", mp["b_min"])], "multi")
    rows = {}
    for name, cells in table_rows(sec, r"g[a-z]{1,2}").items():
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
        if not want_var and got_var != "—" and name in ("ga", "gb", "gc", "gd", "gj"):
            errors.append(f"{ADR06}: riga {name}, Variante «{got_var}» invece di «—»")
        for sub in want_att:
            if sub not in got_att:
                errors.append(f"{ADR06}: riga {name}, Atteso senza «{sub}»")
    if len(rows) != len(want):
        errors.append(f"{ADR06}: righe ga..gbb trovate {len(rows)} invece di {len(want)}")
    mem = [ln for ln in sec.splitlines() if ln.startswith("| T-M3G-MEM-01 |")]
    if len(mem) != 1:
        errors.append(f"{ADR06}: la clausola di T-M3G-MEM-01 compare {len(mem)} volte")
    else:
        for code in ("resample.checkpoint_scratch", "resample.param.footprint_cells", "resample.footprint_over_cap",
                     "ga-gbb"):
            if code not in mem[0]:
                errors.append(f"{ADR06}: T-M3G-MEM-01 senza «{code}»")


def check_adr03(errors):
    text = read(ADR03)
    ln = unique_line(errors, ADR03, text, "- Limiti: `max_file_bytes` copre campioni, `INVALID`, `VARIANCE`, `CHANCOV`")
    if ln:
        for needle in ("34 byte per campione (8 + 2 + 8 + 8 + 8:", f"`2^28 · 34 + 16 MiB = {fmt(mib(34))} MiB`",
                       f"`2^28 · 26 + 16 MiB = {fmt(mib(26))} MiB`", "26 byte", "34 byte"):
            if needle not in ln:
                errors.append(f"{ADR03}: §b.8, «{needle}» assente nella riga dei limiti")
        if 8 + 2 + 8 + 8 + 8 != 34 or 8 + 2 + 8 + 8 != 26:
            errors.append("somme dei byte per campione non coerenti")
    ln = unique_line(errors, ADR03, text, "| T-M3A-TYP-11 |")
    if ln and f"{fmt(mib(34))} MiB" not in ln:
        errors.append(f"{ADR03}: T-M3A-TYP-11 senza {fmt(mib(34))} MiB")
    expected = {
        "calibrate_light": ["light", "`raw`", "`linear`"],
        "calibrate_master_raw": ["bias, `D`, `DF`, flat `raw`", "`raw`", "`linear`"],
        "calibrate_master_prepared": ["`D'`, `DF'`, flat `corrected_unnormalized`, flat `calibrated`", "`raw`, `calibrated`", "`linear`"],
        "demosaic": ["immagine `cfa` calibrata: uscita di un nodo di calibrazione del progetto, oppure FITS con fase `calibrated` dichiarata", "`calibrated`", "`linear`"],
        "resample": ["immagine calibrata: uscita di un nodo di calibrazione o di debayer del progetto, oppure FITS con fase `calibrated` dichiarata", "`calibrated`", "`linear`"],
    }
    rows = table_rows(text, r"`(?:calibrate_light|calibrate_master_raw|calibrate_master_prepared|demosaic|resample)`")
    got = {k.strip("`"): v for k, v in rows.items()}
    for name, cells in expected.items():
        if name not in got:
            errors.append(f"{ADR03}: §b.14, manca la riga `{name}`")
        elif got[name] != cells:
            errors.append(f"{ADR03}: §b.14, riga `{name}`: {got[name]} invece di {cells}")
    if len(got) != len(expected):
        errors.append(f"{ADR03}: §b.14, righe della tabella {len(got)} invece di {len(expected)}")
    # La riga `stack` (M3.h, H0, decisione L9 A) porta la tabella a sei righe; le cinque di M3.g restano controllate sopra.
    if "`prestacked` non è ammessa in nessuna delle sei righe." not in text:
        errors.append(f"{ADR03}: §b.14, manca «prestacked non è ammessa in nessuna delle sei righe»")
    if "`resample.input_coverage`" not in text or "sulla presenza del campo `coverage`" not in text:
        errors.append(f"{ADR03}: §b.14, regola dell'ingresso con coverage presente assente")
    for needle in ("`op.phase_blocked`", "`op.linearity_blocked`", "### b.20 Grandezza conservata", "`ASTRCONS`", "`ASTRWCSS`",
                   "`ASTRWCSR`", "`fits.conserved_quantity`", "`fits.wcs_status`", "`fits.wcs_status_reason`"):
        if needle not in text:
            errors.append(f"{ADR03}: manca «{needle}»")
    ln = unique_line(errors, ADR03, text, "- Keyword interpretate in più:")
    if ln:
        for kw in ("ASTRCONS", "ASTRWCSS", "ASTRWCSR"):
            if ln.count(f"`{kw}`") != 1:
                errors.append(f"{ADR03}: §b.8, `{kw}` assente dalle keyword interpretate")
    ln = unique_line(errors, ADR03, text, "| `ASTRCONS` con un valore non riconosciuto")
    if ln:
        for code in ("fits.conserved_quantity", "fits.wcs_status", "fits.wcs_status_reason"):
            if code not in ln:
                errors.append(f"{ADR03}: §b.9, riga dei nuovi codici senza {code}")


def check_adr09(errors):
    text = read(ADR09)
    ln = unique_line(errors, ADR09, text, "| C-06 | Segnale, flusso e brillanza D più E")
    if ln:
        for needle in ("Coverage: valore E", "proprietà B", "Bordi B", "WCS non rappresentabile B",
                       "composizione del WCS E", "PUB-REG-01: R senza verità"):
            if needle not in ln:
                errors.append(f"{ADR09}: riga C-06 senza «{needle}»")
    ln = unique_line(errors, ADR09, text, "| g | Resampling |")
    if ln:
        for needle in ("`a = −1/2`", "Lanczos-3", "Drizzle è P1", "`T∘F`"):
            if needle not in ln:
                errors.append(f"{ADR09}: riga g senza «{needle}»")


DECISIONS = {
    1: ("A", ["punto 76", "tabella", "Keys", "`a = −1/2`", "somma 1", "`tools/`", "K2a"]),
    2: ("A", ["punto 76", "`ASTRCONS`", "`BUNIT` resta `pixel_unit`", "stato dichiarato"]),
    3: ("A", ["punto 76", "`resample.row_invalid_sample`", "tap esclusi"]),
    4: ("A", ["punto 76", "intera sequenza", "classe E"]),
    5: ("A ristretta ai modelli della decisione 5", ["punti 4, 5, 14 e 26", "punto 88", "`T∘F`", "`F = diag(1, −1)`", "`resample.parity`"]),
    6: ("A + D + E", ["punto 76", "WCSLIB", "oracolo", "`CDELT`", "`RADECSYS`", "M3a.md"]),
    7: ("A ristretta", ["punti 5 e 6"]),
    8: ("A", ["punto 76", "`RADESYS`", "`LONPOLE`", "`HIERARCH ESO DET", "ADR-03.b §b.20"]),
    9: ("A", ["punto 3"]),
    10: ("A", ["punto 76", "`variance.scope_unknown`", "`prestacked`"]),
    11: ("A", ["punto 76", "ADR-06", "checkpoint", "`python3 -S tools/m3g_conti.py`"]),
    12: ("C", ["punto 76", "`simd`", "ADR-07 resta intatto"]),
    13: ("A", ["punto 76", "`saturation_adu` = 65535", "«saturazione valutata»"]),
    14: ("A", ["punto 76", "J0"]),
    15: ("A", ["punto 76", "ADR-03.b §b.14", "`op.phase_blocked`", "`op.linearity_blocked`"]),
    16: ("A", ["revisione di G0a", "`resample.input_coverage`", "presenza", "T-M3G-STOP-01"]),
}


def check_lacune(errors):
    text = read(LACUNE)
    parts = re.split(r"(?m)^## ", text)
    sections = {}
    for part in parts:
        mm = re.match(r"L(\d+)\. ", part)
        if mm:
            sections[int(mm.group(1))] = part
    for n, (opt, needles) in DECISIONS.items():
        sec = sections.get(n)
        if sec is None:
            errors.append(f"{LACUNE}: manca la sezione L{n}")
            continue
        hits = [ln for ln in sec.splitlines() if ln.startswith("**DECISA: ")]
        if len(hits) != 1:
            errors.append(f"{LACUNE}: L{n} ha {len(hits)} righe «DECISA» invece di 1")
            continue
        ln = hits[0]
        if not ln.startswith(f"**DECISA: {opt}, coordinatore"):
            errors.append(f"{LACUNE}: L{n}, la riga DECISA non inizia con «**DECISA: {opt}, coordinatore»")
        for needle in needles:
            if needle and needle not in ln:
                errors.append(f"{LACUNE}: L{n}, la riga DECISA senza «{needle}»")
    # Tabella delle costanti.
    consts = {"Q_r": (Q_R, "G4, G7"), "Q_c": (Q_CELL, "G5"), "T_tab": (TAB, "G4"), "F_t": (F_T, "G6"),
              "D": (D_BUF, "G11"), "H_r": (H_R, "G11")}
    rows = table_rows(text, r"`(?:Q_r|Q_c|T_tab|F_t|D|H_r|TPL|max_file_bytes)`")
    got = {k.strip("`"): v for k, v in rows.items()}
    for name, (value, unit) in consts.items():
        cells = got.get(name)
        if cells is None:
            errors.append(f"{LACUNE}: manca la riga della costante {name}")
            continue
        if cells[0] != fmt(value) if value >= 10000 else cells[0] != str(value):
            errors.append(f"{LACUNE}: {name} = «{cells[0]}» invece di {cite(value)}")
        if cells[2] != unit:
            errors.append(f"{LACUNE}: {name}, unità «{cells[2]}» invece di «{unit}»")
        if cells[3] != "T-M3G-MEM-01":
            errors.append(f"{LACUNE}: {name}, test «{cells[3]}» invece di T-M3G-MEM-01")
    cells = got.get("TPL")
    if cells is None or cells[0] != "formula di ADR-06 «Estensione M3.g»" or cells[2] != "G11" or cells[3] != "T-M3G-MEM-01":
        errors.append(f"{LACUNE}: riga TPL assente o non coerente (formula nel testo di ADR-06, unità G11, T-M3G-MEM-01)")
    cells = got.get("max_file_bytes")
    if cells is None or cells[0] != "34 byte per campione" or f"{fmt(mib(34))} MiB" not in cells[1] or cells[3] != "T-M3A-TYP-11":
        errors.append(f"{LACUNE}: riga max_file_bytes non coerente con 34 byte e {fmt(mib(34))} MiB")
    return text


STOPS = {
    "resample.parity": "T-M3G-STOP-01",
    "resample.row_invalid_sample": "T-M3G-STOP-01",
    "resample.param.footprint_cells": "T-M3G-MEM-01",
    "resample.footprint_over_cap": "T-M3G-MEM-01",
    "resample.checkpoint_scratch": "T-M3G-MEM-01",
    "fits.conserved_quantity": "T-M3G-META-01",
    "fits.wcs_status": "T-M3G-WCS-01",
    "fits.wcs_status_reason": "T-M3G-WCS-01",
    "image.coverage": "T-M3A-TYP-07",
    "variance.scope_unknown": "T-M3G-STOP-01",
    "resample.cfa_input": "T-M3G-STOP-01",
    "resample.input_coverage": "T-M3G-STOP-01",
}


def plan_test_rows(text):
    """Prima tabella di §7: ID -> (verifica, unità). Le celle possono contenere barre verticali nel codice."""
    start = text.index("| ID | Verifica | Unità |")
    end = text.index("- **Fixture**")
    rows = {}
    for ln in text[start:end].splitlines():
        mm = re.match(r"^\| (T-M3G-[A-Z0-9-]+) \| (.*) \| ([^|]+) \|$", ln)
        if mm:
            rows[mm.group(1)] = (mm.group(2), mm.group(3).strip())
    return rows


def expand_ids(cell):
    """Elenco di ID di una cella della mappa del piano: «KER-01, SIG-01», «T-M3C-VAR-06, 07», «T-M3G-WCS-01…04»."""
    ids = []
    prev_prefix = ""
    for tok in re.split(r"[,;]\s*", cell):
        tok = tok.strip()
        tok = re.sub(r"\s*\(.*?\)", "", tok)
        mm = re.match(r"^(T-M3G-[A-Z0-9]+)-(\d+)…(\d+)$", tok)
        if mm:
            for k in range(int(mm.group(2)), int(mm.group(3)) + 1):
                ids.append(f"{mm.group(1)}-{k:02d}")
            continue
        if re.match(r"^\d+$", tok) and prev_prefix:
            ids.append(f"{prev_prefix}-{tok}")
            continue
        if re.match(r"^[A-Z]+-\d+$", tok):
            tok = "T-M3G-" + tok
        mm = re.match(r"^(T-[A-Z0-9]+(?:-[A-Z0-9]+)*)-(\d+)$", tok)
        if mm:
            prev_prefix = mm.group(1)
            ids.append(tok)
    return ids


def check_plan_matrix_tsv(errors, lacune_text):
    plan_text = read(PLAN)
    tests = plan_test_rows(plan_text)
    matrix = read(MATRIX)
    msec = section(matrix, "## M3.g: ID di lavoro di C-06 e ADR-10", MATRIX, errors)
    if msec is None:
        return
    mrows = {}
    for ln in msec.splitlines():
        mm = re.match(r"^\| (T-M3G-[A-Z0-9-]+) \| (.*) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", ln)
        if mm:
            mrows[mm.group(1)] = (mm.group(2), mm.group(3).strip(), mm.group(4).strip(), mm.group(5).strip())
    if set(mrows) != set(tests):
        errors.append(f"{MATRIX}: ID della sezione M3.g diversi da quelli di {PLAN} §7: "
                      f"{sorted(set(mrows) ^ set(tests))}")
    for tid, (ver, unit) in tests.items():
        row = mrows.get(tid)
        if row is None:
            continue
        units = ", ".join(u.strip() for u in unit.split(","))
        if row[2] != f"M3.g ({units})":
            errors.append(f"{MATRIX}: {tid}, unità «{row[2]}» invece di «M3.g ({units})»")
        if ver not in row[0]:
            errors.append(f"{MATRIX}: {tid}, la verifica non coincide con quella di {PLAN} §7")
        if row[3] != "PIANIFICATO — non eseguito":
            errors.append(f"{MATRIX}: {tid}, stato «{row[3]}»")
    if matrix.count("| T-FBK-01 (parte M3.g) |") != 1 or "riga «T-FBK-01 (parte M3.g)»" not in matrix:
        errors.append(f"{MATRIX}: riga «T-FBK-01 (parte M3.g)» assente o duplicata")
    # Ogni stop nuovo ha un test con ID che lo nomina.
    adr06 = read(ADR06)
    adr03 = read(ADR03)
    for code, tid in STOPS.items():
        texts = []
        if tid in tests:
            texts.append(tests[tid][0])
            texts.append(mrows.get(tid, ("",))[0])
        if tid == "T-M3G-MEM-01":
            texts += [ln for ln in adr06.splitlines() if ln.startswith("| T-M3G-MEM-01 |")]
        if tid == "T-M3A-TYP-07":
            texts += [ln for ln in adr03.splitlines() if ln.startswith("| T-M3A-TYP-07 |")]
        if tid == "T-M3G-STOP-01" and code == "variance.scope_unknown" and tid not in tests:
            texts.append("")
        if not any(code in t for t in texts):
            errors.append(f"stop {code}: il test {tid} non lo nomina (piano §7, matrice, ADR-06 o ADR-03.b)")
        if code not in lacune_text:
            errors.append(f"{LACUNE}: lo stop {code} manca dalla tabella degli stop")
    ln = [x for x in lacune_text.splitlines() if x.startswith(f"| `resample.parity`")]
    if len(ln) != 1 or "T-M3G-STOP-01" not in ln[0]:
        errors.append(f"{LACUNE}: riga di resample.parity senza T-M3G-STOP-01")
    # Parità del punto 88 nei posti dove deve stare.
    for tid in ("T-M3G-SIG-02", "T-M3G-STOP-01"):
        if tid in tests and "parity" not in tests[tid][0] and "parità" not in tests[tid][0]:
            errors.append(f"{PLAN}: {tid} senza il caso della parità")
    if "`ASTRCONS` (l'unità resta in `BUNIT`, punto 76)" not in plan_text:
        errors.append(f"{PLAN}: la tabella dei rinvii non dice «grandezza conservata in `ASTRCONS`, unità in `BUNIT`»")
    if "grandezza conservata in `BUNIT`" in plan_text:
        errors.append(f"{PLAN}: resta «grandezza conservata in `BUNIT`»")
    # Mappa del piano (§7) contro il TSV.
    spec = importlib.util.spec_from_file_location("astro_trace", os.path.join(ROOT, "tools", "trace.py"))
    trace = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trace)
    tmap = trace.read_map(os.path.join(ROOT, TSV))
    nodes, order, edges = trace.parse_registry(trace.read_text(trace.PLAN))
    for i in tmap:
        if i not in nodes:
            errors.append(f"{TSV}: ID sconosciuto al registro: {i}")
    map_start = plan_text.index("| ID | Test (questa slice) | Unità |")
    map_end = plan_text.index("## 8. Lacune dei contratti")
    plan_map = {}
    for ln in plan_text[map_start:map_end].splitlines():
        mm = re.match(r"^\| (.+?) \| (.+) \| ([^|]+) \|$", ln)
        if mm and mm.group(1) not in ("ID", "---"):
            plan_map[mm.group(1)] = mm.group(2)
    for rowid in ("F-REG-03", "G-WCS", "C-06", "ADR-10"):
        if rowid not in plan_map or rowid not in tmap:
            errors.append(f"{rowid}: riga assente dal piano §7 o dal TSV")
            continue
        want_ids = expand_ids(plan_map[rowid])
        have = set(tmap[rowid][0])
        missing = [t for t in want_ids if t not in have]
        if missing:
            errors.append(f"{TSV}: la riga {rowid} non contiene {missing}")
    if "M3.g" not in tmap or tmap["M3.g"][0]:
        errors.append(f"{TSV}: la riga M3.g deve esistere senza test (aggregato)")
    all_tokens = {t for v in tmap.values() for t in v[0]}
    for tid in tests:
        if tid not in all_tokens:
            errors.append(f"{TSV}: l'ID {tid} non compare in nessuna riga")
    pm = trace.prereq_map(edges)
    universe = set(trace.stage_ids(nodes, order, "M3"))
    need = set()
    for i in trace.stage_ids(nodes, order, "M3.g"):
        need |= (trace.closure(pm, i) & universe) | {i}
    for i in sorted(need):
        if i not in tmap and nodes[i]["classe"] not in trace.AGGREGATE_CLASSES:
            errors.append(f"{TSV}: manca la riga del prerequisito {i}")
    # Tabella delle classi: ogni T-M3G dello stadio compare in §7 "Classi delle soglie".
    classes_start = plan_text.index("- **Classi delle soglie**")
    classes_line = plan_text[classes_start:plan_text.index("\n", classes_start)]
    for short in ("KER-01", "SIG-01", "SIG-02", "FLUX-01", "SB-01", "RING-01", "COV-01", "EDGE-01", "MASK-01", "META-01",
                  "STOP-01", "WCS-01", "WCS-02", "WCS-03", "DET-01", "MEM-01", "JOB-01"):
        if short not in classes_line:
            errors.append(f"{PLAN}: «Classi delle soglie» non nomina {short}")


def check_misc(errors):
    sh = read(CHECK_SH)
    if '"M3.g:tests/trace/M3g.tsv:trace-check-m3g.txt"' not in sh:
        errors.append(f"{CHECK_SH}: manca la voce M3.g nel ciclo delle mappe")
    m3a = read(M3A)
    if "Superata dal punto 76" not in m3a or "WCSLIB corrente nel prodotto (M3.g, M3.p)" not in m3a:
        errors.append(f"{M3A}: la riga di WCSLIB non è annotata come superata dal punto 76")
    base = read("docs/contracts/BASE-confini.md")
    if "**Confini toccati da M3.g**" not in base:
        errors.append("docs/contracts/BASE-confini.md: manca la dichiarazione dei confini toccati da M3.g")


def check_all(m):
    errors = []
    check_adr06(errors, m)
    check_adr03(errors)
    check_adr09(errors)
    lacune_text = check_lacune(errors)
    check_plan_matrix_tsv(errors, lacune_text)
    check_misc(errors)
    return errors


def main(argv):
    m = model()
    for line in report(m):
        print(line)
    if "--print" in argv:
        return
    errors = check_all(m)
    if errors:
        sys.exit("m3g_conti:\n" + "\n".join(errors))
    print("m3g_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"m3g_conti: errore inatteso: {type(e).__name__}: {e}")
