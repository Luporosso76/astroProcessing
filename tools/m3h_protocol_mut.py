"""Prova di mutazione di tools/check_m3h_protocol.py sul protocollo docs/evidence/M3h-protocollo.md.

Uso: python3 -S tools/m3h_protocol_mut.py            tutte le mutazioni
     python3 -S tools/m3h_protocol_mut.py M1 C2      solo quelle indicate (primo campo del nome)

Copia i file del worktree (tracciati e non ignorati, `git ls-files -co --exclude-standard`) in tmp/m3h_protocol_mut/copy,
lancia lo script sulla copia intatta (deve uscire 0), poi cambia un numero o una formula del protocollo alla volta, riscrive
nel record della copia lo SHA-256 del protocollo cambiato, così che l'unico errore possibile sia quello sulla mutazione,
e lancia lo script: la mutazione è rilevata se l'uscita è 1 e la diagnosi non riguarda lo SHA-256. Alla fine cancella la
copia e verifica che protocollo e record del worktree non siano cambiati.
Uscita 0 se ogni mutazione è rilevata; altrimenti sys.exit con l'elenco delle mutazioni non rilevate.
"""

import hashlib
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tmp", "m3h_protocol_mut")
COPY = os.path.join(WORK, "copy")
PROTO = "docs/evidence/M3h-protocollo.md"
RECORD = "docs/evidence/M3h-H1.md"
CHECK = "tools/check_m3h_protocol.py"
SHA_ERR = "SHA-256 del protocollo"

# (nome, testo del protocollo, testo mutato): il testo originale deve comparire una sola volta.
MUTS = [
    ("M1 §9.4 δb 1.30→1.31", "= 1.30·10⁻²·σ", "= 1.31·10⁻²·σ"),
    ("M2 §6 κ=3→2.5", "`sigma_clip` con `κ = 3` (`N = 11`", "`sigma_clip` con `κ = 2.5` (`N = 11`"),
    ("M3 §8(a) 0.09→0.19", "dà circa 0.09", "dà circa 0.19"),
    ("M4 §13 2048000→2048001", "| T-M3H-C07-05 | 2048000 |", "| T-M3H-C07-05 | 2048001 |"),
    ("M5 §9.3 2(2N+8)u→2(2N+9)u", "+ 2(2N + 8)u`", "+ 2(2N + 9)u`"),
    ("M6 §3.2 0.25→0.35", "`|V_0/V − 1| ≥ 0.25`", "`|V_0/V − 1| ≥ 0.35`"),
    ("M7 §9.5 read_noise_adu 4→5", "`read_noise_adu = 4`", "`read_noise_adu = 5`"),
    ("M8 §3.2 τ_max 2⁻⁴⁴→2⁻⁴⁰", "2⁻⁴⁴·|C*|", "2⁻⁴⁰·|C*|"),
    ("M9 §9.5 threshold_sigma 5→4", "`threshold_sigma = 5`", "`threshold_sigma = 4`"),
    ("M10 §1 12.0073→12.0074", "12.0073", "12.0074"),
    ("M11 §9.6 MSE +1 %→+2 %", "+1 %", "+2 %"),
    ("M12 §8(c) K=48→47", "cioè `K = 48` con", "cioè `K = 47` con"),
    ("N1 §3.2 R6 1083/2048→1084/2048", "1083/2048", "1084/2048"),
    ("N2 §3.2 R6 3.21·10⁻¹⁰→3.22", "3.21·10⁻¹⁰", "3.22·10⁻¹⁰"),
    ("N3 §3.2 R6 −651.9→−652.9", "−651.9", "−652.9"),
    ("N4 §3.1 R6 17→18 pixel", "| 17 |", "| 18 |"),
    ("N5 §3.2 6N+7→6N+8", "6N + 7", "6N + 8"),
    ("N6 §3.2 cancellazione 1.25→1.3", "≤ 1.25", "≤ 1.3"),
    ("N7 §5 Δ_max 9.64→9.65", "9.64·10⁻¹¹", "9.65·10⁻¹¹"),
    ("N8 §9.6 ŝ_b 0.0136→0.0137", "= 0.0136`", "= 0.0137`"),
    ("N9 §9.6 soglia 0.194→0.195", "0.194", "0.195"),
    ("N10 §9.6 b_max 0.1→0.2", "b_max = 0.1", "b_max = 0.2"),
    ("N11 §9.6 R̄/k 0.0412→0.0413", "0.0412", "0.0413"),
    ("N12 §9.6 ordine 9 e 13→9 e 12", "statistiche d'ordine 9 e 13", "statistiche d'ordine 9 e 12"),
    ("N13 §9.6 K 1495→1494", "cioè `K = 1495`", "cioè `K = 1494`"),
    ("N14 §9.4 tetto 3·10⁻³→4·10⁻³", "Tetto: `3·10⁻³`", "Tetto: `4·10⁻³`"),
    ("N15 §9.4 somma 3.00→3.01", "(`3.00·10⁻³`)", "(`3.01·10⁻³`)"),
    ("N16 §9.8 3.2905→3.2906", "`b̂ ± 3.2905·ŝ_b`", "`b̂ ± 3.2906·ŝ_b`"),
    ("N17 §9.3 900 pixel→901", "900 pixel per frame", "901 pixel per frame"),
    ("N18 §13 794574560→794574561", "794574560", "794574561"),
    ("N19 §13 23920→23921", "23920", "23921"),
    ("N20 §13 VAR-08 304000→304001", "304000", "304001"),
    ("N21 §13 costo 688896000000→688896000001", "688896000000", "688896000001"),
    ("N22 §13 ore 1.9→2.0", "da 1.9 a", "da 2.0 a"),
    ("N23 §1 N_NOISE_MIN 80000→60000", "N_NOISE_MIN = 80000", "N_NOISE_MIN = 60000"),
    ("N24 fonti SHA C-06", "6a5e5d19695d", "6a5e5d19695e"),
    ("N25 fonti commit C-06", "6747b6a", "6747b6b"),
    ("N26 §2 (b) K=1495→1500", "(b) `K = 1495`", "(b) `K = 1500`"),
    # Costanti 0, 1, 2 delle formule, che il censimento non conta.
    ("C1 §9.4 ŝ_H K(K − 1)→K(K − 2)", "(K(K − 1)·d̄²)", "(K(K − 2)·d̄²)"),
    ("C2 §3.2 t_lo − 2Δ_max→− 1Δ_max", "− 2Δ_max)²/V`", "− 1Δ_max)²/V`"),
    ("C3 §3.2 t_hi + 2Δ_max→+ 3Δ_max", "+ 2Δ_max)²/V`", "+ 3Δ_max)²/V`"),
    ("C4 §3.2 Δ_max sqrt(K/(K − 1))→(K − 2)", "Δ_max = sqrt(K/(K − 1))", "Δ_max = sqrt(K/(K − 2))"),
    ("C5 §3.2 sd_K sqrt(K/(K − 1))→(K − 2)", "sd_K(y) ≤ sqrt(K/(K − 1))", "sd_K(y) ≤ sqrt(K/(K − 2))"),
    ("C6 §9.3 fatto 2 (n + 1)/2→(n + 2)/2", "(n + 1)/2", "(n + 2)/2"),
    # Maggiorante R'_k nel criterio e nel valore atteso.
    ("R1 §9.3 criterio R'_k→R_k", "+ Σ_k (R'_k + τ_k)", "+ Σ_k (R_k + τ_k)"),
    ("R2 §9.6 R̄/k al più 0.0413→0.0414", "al più `0.0413`", "al più `0.0414`"),
]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"m3h_protocol_mut: impossibile leggere {path}: {exc}")


def write(path, text):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError as exc:
        sys.exit(f"m3h_protocol_mut: impossibile scrivere {path}: {exc}")


def make_copy():
    if os.path.exists(WORK):
        sys.exit(f"m3h_protocol_mut: {WORK} esiste già (run precedente interrotto?): cancellarlo a mano e rilanciare")
    try:
        r = subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard", "-z"],
                           capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"m3h_protocol_mut: git ls-files non eseguibile: {exc}")
    if r.returncode != 0:
        sys.exit(f"m3h_protocol_mut: git ls-files uscita {r.returncode}: {r.stderr.decode('utf-8', 'replace').strip()}")
    files = [p for p in r.stdout.decode("utf-8").split("\0") if p]
    try:
        for rel in files:
            src = os.path.join(ROOT, rel)
            if not os.path.lexists(src):
                continue  # tracciato e cancellato nel worktree: non fa parte del contenuto da provare
            dst = os.path.join(COPY, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst, follow_symlinks=False)
    except OSError as exc:
        sys.exit(f"m3h_protocol_mut: copia del worktree fallita: {exc}")
    return len(files)


def run_check():
    try:
        r = subprocess.run([sys.executable, "-S", os.path.join(COPY, CHECK)], capture_output=True, text=True,
                           timeout=600, cwd=COPY)
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"m3h_protocol_mut: {CHECK} non eseguibile sulla copia: {exc}")
    return r.returncode, [ln for ln in r.stderr.strip().splitlines() if ln.startswith("- ")]


def mutate(sel):
    proto_p, rec_p = os.path.join(COPY, PROTO), os.path.join(COPY, RECORD)
    orig, rec0 = read(proto_p), read(rec_p)
    d0 = sha(orig)
    if rec0.count(d0) != 1:
        sys.exit("m3h_protocol_mut: lo SHA-256 del protocollo non compare una volta nel record della copia")
    code, diag = run_check()
    if code != 0:
        sys.exit(f"m3h_protocol_mut: sulla copia intatta {CHECK} esce {code}: {diag[:3]}")
    print("copia intatta: uscita 0", flush=True)
    muts = [m for m in MUTS if not sel or m[0].split()[0] in sel]
    if sel and len(muts) != len(sel):
        sys.exit(f"m3h_protocol_mut: mutazioni sconosciute fra {sel}")
    missed = []
    for name, a, b in muts:
        n = orig.count(a)
        if n != 1:
            sys.exit(f"m3h_protocol_mut: {name}: «{a}» compare {n} volte nel protocollo invece di 1")
        t = orig.replace(a, b)
        write(proto_p, t)
        write(rec_p, rec0.replace(d0, sha(t)))
        code, diag = run_check()
        ok = code == 1 and diag and not any(SHA_ERR in x for x in diag)
        if not ok:
            missed.append(name)
        shown = " // ".join(x[2:142] for x in diag[:2]) if diag else "(nessuna diagnosi)"
        print(f"{name} | uscita {code} | {shown if ok else 'NON RILEVATA: ' + shown}", flush=True)
    write(proto_p, orig)
    write(rec_p, rec0)
    return len(muts), missed


def main(argv):
    before = (sha(read(os.path.join(ROOT, PROTO))), sha(read(os.path.join(ROOT, RECORD))))
    try:
        nfiles = make_copy()
        print(f"copia di {nfiles} file in {os.path.relpath(COPY, ROOT)}", flush=True)
        tot, missed = mutate(argv)
    finally:
        if os.path.exists(WORK):
            shutil.rmtree(WORK)
    after = (sha(read(os.path.join(ROOT, PROTO))), sha(read(os.path.join(ROOT, RECORD))))
    if after != before:
        sys.exit("m3h_protocol_mut: protocollo o record del worktree cambiati durante la prova")
    print(f"rilevate {tot - len(missed)}/{tot}; copia cancellata; protocollo del worktree {after[0][:16]}… invariato", flush=True)
    if missed:
        sys.exit(f"m3h_protocol_mut: mutazioni non rilevate: {missed}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit("m3h_protocol_mut: interrotto")
    except Exception as exc:
        sys.exit(f"m3h_protocol_mut: errore inatteso: {exc!r}")
