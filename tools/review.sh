#!/usr/bin/env bash
# Review indipendente. Uso: tools/review.sh [--worktree <percorso>] <slug> <file-fatti.md>
# Revisore (AGENTS.md, "Delega e review"): il solo Gemini 4 Neon (High) via `agy` in modalità plan e sandbox.
# Ordine: argomenti e slug (2), tetto dei giri (3), istantanea/delta e file del prompt (tmp/review-<slug>.prompt), poi il
# controllo di Neon. Se Neon non è utilizzabile (`agy` assente dal PATH, `agy models` fallito o senza Neon, `agy -p`
# uscito con errore, uscita che non è una review valida) lo strumento esce con 4 senza ripiegare su nulla, stampando il
# file del prompt e il percorso .omc/artifacts/ask/review-<slug>-claude-<AAAAMMGG>.md in cui il coordinatore salva
# l'artefatto dell'agente.
# Un artefatto esiste con questo schema di nomi solo se è una review valida: l'uscita di Neon va prima in
# tmp/review-<slug>-neon.partial.md e passa al nome definitivo solo se supera il giudizio; altrimenti resta lì.
# Se un file di destinazione dello schema esiste già lo strumento esce con 2: nessuna sovrascrittura.
# Il giro 2 richiede l'istantanea e un artefatto valido del giro 1 (qualunque revisore: -neon-, -claude- e i -argon- storici).
# Il file di fatti, se relativo, è relativo alla cartella da cui si lancia lo strumento.
# Il prompt è il template fisso più il file di fatti dell'unità (ID, contratto, log): niente giudizi dell'autore.
# Il log del revisore va in tmp/review-<slug>-neon.log; a video solo il percorso dell'artefatto e il verdetto.
# Il revisore legge e basta: se durante la review cambia lo stato di git (file tracciati o nuovi), uscita 2.
# Verdetto: l'ultima riga non vuota dell'artefatto inizia con "Verdetto: PASS|FAIL"; tutte le occorrenze di
# "Verdetto: PASS|FAIL" nell'artefatto (anche a metà riga, per le code ripetute dal revisore) devono concordare.
# Un PASS con rilievi [BLOCCANTE] o [MED] è incoerente (uscita 2).
# `--worktree <percorso>` (assoluto, radice di un worktree git di questo repository, altrimenti uscita 2): stato di git,
# elenco dei file, istantanea e delta si calcolano nel worktree e il revisore parte con cwd lì; artefatti, log e
# istantanee restano nel checkout dello script (le istantanee in tmp/review-snap/<unità>-<tipo><giro>, che porta lo slug).
# Senza l'opzione tutto riguarda il checkout dello script, e se la cartella di partenza sta in un altro worktree dello
# stesso repository lo strumento esce con 2 chiedendo `--worktree`. Con l'opzione lo stato di git è controllato anche
# nel checkout dello script. Le istantanee stanno nel checkout dello script invocato: i due giri vanno lanciati dallo
# stesso script (quello del checkout principale). Non verificato: la lettura del delta da parte di agy in sandbox con
# cwd nel worktree (il percorso del delta è assoluto).
# Uso: tools/review.sh --selftest   prova il giudizio su artefatti sintetici e sulla fixture tests/fixtures/review/.
# Criterio: FAIL se c'è almeno un rilievo BLOCCANTE o MED, PASS solo con LOW o senza rilievi; un verdetto che
# contraddice i rilievi (PASS con BLOCCANTE/MED, FAIL con soli LOW) è incoerente (uscita 2).
# Uscita: 0 PASS, 1 FAIL, 2 errore del revisore, artefatto incoerente o argomenti non validi, 3 limite di giri raggiunto,
# 4 Neon non utilizzabile (la review passa al coordinatore, vedi il messaggio di uscita). `--reviewer` non esiste: uscita 2.
set -euo pipefail

start_pwd="$PWD"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
rootp="$(pwd -P)"

# is_repo_worktree <radice>: vero se è una radice elencata da `git worktree list` di questo repository.
is_repo_worktree() {
  local wl
  wl="$(git -C "$root" worktree list --porcelain)" || { echo "git worktree list fallito in $root" >&2; exit 2; }
  case $'\n'"$wl"$'\n' in *$'\n'"worktree $1"$'\n'*) return 0 ;; esac
  return 1
}

# check_start_dir <cartella>: ritorna 2 se la cartella sta in un worktree di questo repository diverso dal checkout dello script.
check_start_dir() {
  local top err
  if top="$(LC_ALL=C git -C "$1" rev-parse --show-toplevel 2>/dev/null)"; then
    if [ "$top" != "$rootp" ] && is_repo_worktree "$top"; then
      echo "lanciato dal worktree $top ma lo script è di $rootp: senza --worktree la review riguarderebbe il checkout dello script; usare --worktree $top" >&2
      return 2
    fi
  else
    err="$(LC_ALL=C git -C "$1" rev-parse --show-toplevel 2>&1 >/dev/null)" && err=""
    case "$err" in
      *"not a git repository"*) ;;
      *) echo "git rev-parse fallito in $1: $err" >&2; return 2 ;;
    esac
  fi
}

# resolve_worktree <percorso>: stampa la radice del worktree git (di questo repository) o ritorna 2 con diagnosi.
resolve_worktree() {
  local p="$1" top real err
  case "$p" in /*) ;; *) echo "--worktree richiede un percorso assoluto: '$p'" >&2; return 2 ;; esac
  [ -d "$p" ] || { echo "--worktree: cartella assente: $p" >&2; return 2; }
  if ! top="$(LC_ALL=C git -C "$p" rev-parse --show-toplevel 2>/dev/null)"; then
    err="$(LC_ALL=C git -C "$p" rev-parse --show-toplevel 2>&1 >/dev/null)" && err=""
    case "$err" in
      *"not a git repository"*) echo "--worktree: non è un repository git: $p" >&2 ;;
      *) echo "--worktree: git rev-parse fallito in $p: $err" >&2 ;;
    esac
    return 2
  fi
  real="$(cd "$p" && pwd -P)"
  [ "$top" = "$real" ] || { echo "--worktree: non è la radice di un worktree ($top): $p" >&2; return 2; }
  is_repo_worktree "$top" || { echo "--worktree: non è un worktree di questo repository: $p" >&2; return 2; }
  printf '%s\n' "$top"
}

# list_files <worktree>: file modificati e nuovi del worktree (relativi alla sua radice, separati da NUL), escluso il
# collegamento `data` e tmp/.
list_files() {
  local f
  ( cd "$1" && { git diff --name-only -z HEAD; git ls-files -z -o --exclude-standard; } | sort -z -u ) | while IFS= read -r -d '' f; do
    case "$f" in data|tmp/*) ;; *) printf '%s\0' "$f" ;; esac
  done
}

# snapshot <worktree> <destinazione assoluta>: copia i file modificati e nuovi esistenti del worktree (i cancellati si saltano).
snapshot() {
  local w="$1" dest="$2" lst f
  mkdir -p "$dest"
  lst="$dest.files"
  list_files "$w" > "$lst"
  while IFS= read -r -d '' f; do
    if [ -f "$w/$f" ]; then (cd "$w" && cp --parents -- "$f" "$dest/"); fi
  done < "$lst"
  rm -f -- "$lst"
}

# git_state <cartella>...: impronta dello stato di git (file tracciati e nuovi) di ogni cartella.
git_state() {
  local d
  for d in "$@"; do
    git -C "$d" status --porcelain=v1 --untracked-files=all
    git -C "$d" diff HEAD
  done | sha256sum
}

count_lines() {
  local n rc=0
  n="$(grep -cE -- "$2" "$1")" || rc=$?
  if [ "$rc" -ge 2 ]; then echo "grep fallito su $1 (uscita $rc)" >&2; exit 2; fi
  printf '%s\n' "$n"
}

# judge <artefatto>: stampa PASS o FAIL e ritorna 0; ritorna 2 con diagnosi se l'artefatto è incoerente.
judge() {
  local f="$1" last values blocking rc=0
  last="$(awk 'NF {l=$0} END {print l}' "$f")"
  if ! grep -qE '^Verdetto: (PASS|FAIL)' <<< "$last"; then
    echo "l'ultima riga non vuota deve iniziare con 'Verdetto: PASS|FAIL': $f" >&2
    return 2
  fi
  values="$(grep -oE 'Verdetto: (PASS|FAIL)' "$f" | sort -u)" || rc=$?
  if [ "$rc" -ge 2 ]; then echo "grep fallito su $f (uscita $rc)" >&2; return 2; fi
  if [ "$(printf '%s\n' "$values" | wc -l)" -ne 1 ]; then
    echo "verdetti discordanti nell'artefatto $f: $(printf '%s' "$values" | tr '\n' ' ')" >&2
    return 2
  fi
  blocking="$(count_lines "$f" '^\[(BLOCCANTE|MED)\]')"
  if [ "$values" = "Verdetto: PASS" ] && [ "$blocking" -ne 0 ]; then
    echo "PASS incoerente: $blocking rilievi BLOCCANTE/MED presenti nell'artefatto $f" >&2
    return 2
  fi
  if [ "$values" = "Verdetto: FAIL" ] && [ "$blocking" -eq 0 ]; then
    echo "FAIL incoerente: nessun rilievo BLOCCANTE/MED nell'artefatto $f" >&2
    return 2
  fi
  printf '%s\n' "${values#Verdetto: }"
}

verdict_exit() {
  local v rc=0
  v="$(judge "$1")" || rc=$?
  [ "$rc" -eq 0 ] || return 2
  echo "Verdetto: $v"
  [ "$v" = "PASS" ]
}

if [ "${1:-}" = "--selftest" ]; then
  mkdir -p "$root/tmp"
  d="$(mktemp -d "$root/tmp/review-selftest.XXXXXX")"
  trap 'rm -rf -- "$d"' EXIT
  expect() { # etichetta uscita-attesa file
    local rc=0
    verdict_exit "$3" >/dev/null 2>&1 || rc=$?
    [ "$rc" -eq "$2" ] || { echo "review selftest fallito: $1 (uscita $rc, attesa $2)" >&2; exit 1; }
  }
  printf '[LOW] a — b — c\nVerdetto: PASS\n' > "$d/pass.md";                 expect "PASS con soli LOW" 0 "$d/pass.md"
  printf '[MED] a — b — c\nVerdetto: PASS\n' > "$d/passmed.md";               expect "PASS con MED" 2 "$d/passmed.md"
  printf '[BLOCCANTE] a — b — c\nVerdetto: FAIL\n' > "$d/fail.md";            expect "FAIL" 1 "$d/fail.md"
  printf '[MED] a — b — c\nVerdetto: FAIL\n' > "$d/failmed.md";               expect "FAIL con MED" 1 "$d/failmed.md"
  printf '[LOW] a — b — c\nVerdetto: FAIL\n' > "$d/faillow.md";               expect "FAIL con soli LOW" 2 "$d/faillow.md"
  printf '[MED] x — y — z\nVerdetto: FAIL\n[LOW] x — y — z Verdetto: FAIL\nVerdetto: FAIL\n' > "$d/dup.md"; expect "coda ripetuta concorde" 1 "$d/dup.md"
  printf 'Verdetto: PASS\nVerdetto: FAIL\n' > "$d/discord.md";                expect "verdetti discordanti" 2 "$d/discord.md"
  printf 'Verdetto: FAIL\naltro\n' > "$d/notlast.md";                         expect "verdetto non in coda" 2 "$d/notlast.md"
  printf '[LOW] a — b — c\n' > "$d/none.md";                                  expect "nessun verdetto" 2 "$d/none.md"
  real="$root/tests/fixtures/review/codex-r0-review3.md"
  [ -f "$real" ] || { echo "artefatto reale assente: $real" >&2; exit 2; }
  cp -- "$real" "$d/real.md";                                                   expect "artefatto reale di una review" 1 "$d/real.md"
  # --worktree: due worktree temporanei (a, b) e un repository estraneo, tutti sotto tmp/ del checkout dello script
  fail() { echo "review selftest fallito: $1" >&2; exit 1; }
  in_list() { grep -xF -- "$2" <<< "$1" > /dev/null; }
  d="$(cd "$d" && pwd -P)"
  wa="$d/wa"; wb="$d/wb"; foreign="$d/foreign"; plain="$d/plain"
  ba="review-selftest-wt-$$-a"; bb="review-selftest-wt-$$-b"
  leftover="$(git -C "$root" for-each-ref --format='%(refname:short)' 'refs/heads/review-selftest-wt-*')"
  [ -z "$leftover" ] || echo "attenzione: rami di selftest rimasti da corse precedenti: $(tr '\n' ' ' <<< "$leftover")" >&2
  cleanup_wt() {
    local bad=0 w b brc
    for w in "$wa" "$wb"; do
      if [ -d "$w" ]; then git -C "$root" worktree remove --force "$w" || bad=1; fi
    done
    for b in "$ba" "$bb"; do
      brc=0; git -C "$root" rev-parse -q --verify "refs/heads/$b" > /dev/null || brc=$?
      if [ "$brc" -eq 0 ]; then git -C "$root" branch -q -D "$b" || bad=1
      elif [ "$brc" -ne 1 ]; then echo "git rev-parse fallito su refs/heads/$b (uscita $brc)" >&2; bad=1; fi
    done
    [ "$bad" -eq 0 ] || echo "pulizia del selftest incompleta: controllare 'git worktree list' e i rami review-selftest-wt-*" >&2
    return "$bad"
  }
  ask="$root/.omc/artifacts/ask"; sk="selftest-fake$$"
  clean_fake() {
    rm -rf -- "$root/tmp/review-snap/$sk-round1" "$root/tmp/review-snap/$sk-round2" "$root"/tmp/review-"$sk"-round* "$root/tmp/review-delta-$sk-round2.diff"
    rm -f -- "$ask"/review-"$sk"-round*
  }
  trap 'cleanup_wt; clean_fake; rm -rf -- "$d"' EXIT
  git -C "$root" worktree add -q -b "$ba" "$wa" HEAD
  git -C "$root" worktree add -q -b "$bb" "$wb" HEAD
  git init -q "$foreign"
  mkdir -p "$plain"
  wt_expect() { # etichetta uscita-attesa diagnosi-attesa percorso
    local rc=0 out
    out="$(GIT_CEILING_DIRECTORIES="$rootp/tmp" resolve_worktree "$4" 2>&1)" || rc=$?
    [ "$rc" -eq "$2" ] || fail "$1 (uscita $rc, attesa $2): $out"
    case "$out" in *"$3"*) ;; *) fail "$1: diagnosi inattesa: $out" ;; esac
  }
  rc=0; out="$(cd "$plain" && bash "$root/tools/review.sh" selftest-round1 nonesiste.md 2>&1)" || rc=$?
  [ "$rc" -eq 2 ] && case "$out" in *"file extra assente: $plain/nonesiste.md"*) true ;; *) false ;; esac \
    || fail "file di fatti relativo non risolto rispetto alla cartella di lancio (uscita $rc): $out"
  wt_expect "percorso relativo" 2 "percorso assoluto" "tmp/x"
  wt_expect "percorso inesistente" 2 "cartella assente" "$d/inesistente"
  wt_expect "cartella non repository" 2 "non è un repository git" "$plain"
  wt_expect "radice di repository estraneo" 2 "non è un worktree di questo repository" "$foreign"
  wt_expect "sottocartella di worktree" 2 "non è la radice" "$wa/tools"
  wt_expect "worktree valido" 0 "$wa" "$wa"
  printf 'x\n' > "$wa/only-a.txt"; printf 'x\n' > "$wa/è a.txt"; rm -- "$wa/tools/review-template.md"
  printf 'x\n' > "$wb/only-b.txt"
  la="$(list_files "$wa" | tr '\0' '\n')"; lb="$(list_files "$wb" | tr '\0' '\n')"
  in_list "$la" "only-a.txt" || fail "file solo in A assente dall'elenco di A"
  in_list "$la" "è a.txt" || fail "nome non ASCII assente dall'elenco di A"
  in_list "$la" "tools/review-template.md" || fail "file cancellato in A assente dall'elenco di A"
  if in_list "$la" "only-b.txt"; then fail "file solo in B nell'elenco di A"; fi
  in_list "$lb" "only-b.txt" || fail "file solo in B assente dall'elenco di B"
  if in_list "$lb" "only-a.txt"; then fail "file solo in A nell'elenco di B"; fi
  snapshot "$wa" "$d/snap-a"; snapshot "$wb" "$d/snap-b"
  [ -f "$d/snap-a/only-a.txt" ] && [ -f "$d/snap-a/è a.txt" ] || fail "istantanea di A senza i suoi file"
  [ ! -e "$d/snap-a/only-b.txt" ] && [ ! -e "$d/snap-a/tools/review-template.md" ] || fail "istantanea di A con file non suoi o cancellati"
  [ -f "$d/snap-b/only-b.txt" ] && [ ! -e "$d/snap-b/only-a.txt" ] || fail "istantanea di B errata"
  s0="$(git_state "$wa")"
  printf 'x\n' > "$wb/b2.txt"
  [ "$(git_state "$wa")" = "$s0" ] || fail "git_state di A cambiato da una modifica in B"
  printf 'x\n' > "$wa/a2.txt"
  [ "$(git_state "$wa")" != "$s0" ] || fail "git_state di A invariato dopo una modifica in A"
  printf 'x\n' >> "$wa/tools/review.sh"; s3="$(git_state "$wa")"
  printf 'y\n' >> "$wa/tools/review.sh"
  [ "$(git_state "$wa")" != "$s3" ] || fail "git_state di A insensibile al contenuto di un file tracciato modificato"
  rc=0; (cd "$wa" && check_start_dir "$wa") > /dev/null 2>&1 || rc=$?
  [ "$rc" -eq 2 ] || fail "partenza da un altro worktree (uscita $rc, attesa 2)"
  check_start_dir "$root" || fail "partenza dal checkout dello script rifiutata"
  mkdir -p "$d/badgit"; printf 'garbage\n' > "$d/badgit/.git"
  rc=0; check_start_dir "$d/badgit" > /dev/null 2>&1 || rc=$?
  [ "$rc" -eq 2 ] || fail "errore di git diverso da 'non è un repository' ignorato (uscita $rc, attesa 2)"
  wt_expect "errore di git diverso da 'non è un repository' in --worktree" 2 "rev-parse fallito" "$d/badgit"
  GIT_CEILING_DIRECTORIES="$rootp/tmp" check_start_dir "$plain" || fail "cartella fuori da ogni repository rifiutata"
  # Neon non utilizzabile: `agy` finto in testa al PATH, due varianti.
  mkdir -p "$d/bin"
  mkdir -p "$ask"
  no_neon() { # etichetta corpo-di-agy
    local rc=0 out
    printf '#!/usr/bin/env bash\n%s\n' "$2" > "$d/bin/agy"; chmod +x "$d/bin/agy"
    out="$(PATH="$d/bin:$PATH" bash "$root/tools/review.sh" "$sk-round1" "$root/tools/review-template.md" 2>&1)" || rc=$?
    [ "$rc" -eq 4 ] || fail "$1: uscita $rc, attesa 4: $out"
    case "$out" in *"Neon non utilizzabile"*"tmp/review-$sk-round1.prompt"*"review-$sk-round1-claude-"*"AGENTS.md"*) ;; *) fail "$1: messaggio inatteso: $out" ;; esac
    [ -d "$root/tmp/review-snap/$sk-round1" ] || fail "$1: istantanea non creata"
    [ -s "$root/tmp/review-$sk-round1.prompt" ] || fail "$1: file del prompt non creato"
    if compgen -G "$ask/review-$sk-round1-*" > /dev/null; then fail "$1: artefatto di review creato"; fi
    [ "${3:-}" = keep ] || clean_fake
  }
  no_neon "Neon non elencato" 'echo "altro-modello  x"'
  no_neon "agy models fallisce" 'echo "login scaduto" >&2; exit 1'
  # `agy -p` fallisce dopo l'avvio: uscita 4, nessun artefatto nello schema, parziale in tmp/.
  printf '#!/usr/bin/env bash\nif [ "$1" = models ]; then echo "gemini-4-neon-high x"; else echo boom >&2; exit 3; fi\n' > "$d/bin/agy"
  rc=0; out="$(PATH="$d/bin:$PATH" bash "$root/tools/review.sh" "$sk-round1" "$root/tools/review-template.md" 2>&1)" || rc=$?
  [ "$rc" -eq 4 ] || fail "agy -p fallito: uscita $rc, attesa 4: $out"
  if compgen -G "$ask/review-$sk-round1-*" > /dev/null; then fail "agy -p fallito: artefatto nello schema creato"; fi
  [ -e "$root/tmp/review-$sk-round1-neon.partial.md" ] || fail "agy -p fallito: parziale assente da tmp/"
  clean_fake
  # giro 2: serve un artefatto valido del giro 1.
  no_neon "giro 1 per il giro 2" 'echo "altro-modello  x"' keep
  r2() { local rc=0; PATH="$d/bin:$PATH" bash "$root/tools/review.sh" "$sk-round2" "$root/tools/review-template.md" > /dev/null 2>&1 || rc=$?; printf '%s' "$rc"; }
  [ "$(r2)" -eq 2 ] || fail "giro 2 senza artefatto del giro 1: uscita attesa 2"
  printf 'rumore senza verdetto\n' > "$ask/review-$sk-round1-claude-19990101.md"
  [ "$(r2)" -eq 2 ] || fail "giro 2 con artefatto non valido: uscita attesa 2"
  printf '[LOW] a — b — c\nVerdetto: PASS\n' > "$ask/review-$sk-round1-claude-19990101.md"
  [ "$(r2)" -eq 4 ] || fail "giro 2 con artefatto valido: uscita attesa 4"
  [ -f "$root/tmp/review-delta-$sk-round2.diff" ] || fail "giro 2: delta non creato"
  rm -f -- "$ask/review-$sk-round1-claude-19990101.md"
  printf '[LOW] a — b — c\nVerdetto: PASS\n' > "$ask/review-$sk-round1-neon-19990101.md"
  [ "$(r2)" -eq 4 ] || fail "giro 2 con artefatto -neon- valido: uscita attesa 4"
  rm -f -- "$ask/review-$sk-round1-neon-19990101.md"
  printf '[LOW] a — b — c\nVerdetto: PASS\n' > "$ask/review-$sk-round1-argon-19990101.md"
  [ "$(r2)" -eq 4 ] || fail "giro 2 con artefatto storico -argon- valido: uscita attesa 4"
  clean_fake
  rc=0; PATH="$d/bin:$PATH" bash "$root/tools/review.sh" "$sk-round3" "$root/tools/review-template.md" > /dev/null 2>&1 || rc=$?
  [ "$rc" -eq 3 ] || fail "round3 senza Neon: uscita $rc, attesa 3"
  rc=0; PATH="$d/bin:$PATH" bash "$root/tools/review.sh" "$sk" "$root/tools/review-template.md" > /dev/null 2>&1 || rc=$?
  [ "$rc" -eq 2 ] || fail "slug senza giro senza Neon: uscita $rc, attesa 2"
  rc=0; out="$(bash "$root/tools/review.sh" --reviewer claude selftest-round1 "$root/tools/review-template.md" 2>&1)" || rc=$?
  [ "$rc" -eq 2 ] && case "$out" in *"--reviewer non ammesso"*) true ;; *) false ;; esac \
    || fail "--reviewer claude non rifiutato con uscita 2 (uscita $rc): $out"
  cleanup_wt; trap - EXIT
  rm -rf -- "$d"
  echo "review selftest: ok"
  exit 0
fi

usage="uso: tools/review.sh [--worktree <percorso>] <slug> <file-fatti.md>"
wt="$rootp"
dprefix=""
worktree_opt=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --reviewer) echo "--reviewer non ammesso: il solo revisore dello strumento è Neon; senza Neon vale AGENTS.md, «Delega e review»" >&2; exit 2 ;;
    --worktree) [ "$#" -ge 2 ] || { echo "$usage" >&2; exit 2; }; wt="$(resolve_worktree "$2")" || exit 2; dprefix="$root/"; worktree_opt=1; shift 2 ;;
    *) break ;;
  esac
done
if [ "$#" -ne 2 ]; then
  echo "$usage" >&2
  exit 2
fi
slug="$1"
extra="$2"
case "$extra" in /*) ;; *) extra="$start_pwd/$extra" ;; esac
if ! [[ "$slug" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "slug non valido: '$slug' (ammessi lettere, cifre, . _ -)" >&2
  exit 2
fi
[ -f "$extra" ] || { echo "file extra assente: $extra" >&2; exit 2; }
if [ "$worktree_opt" -eq 0 ]; then check_start_dir "$start_pwd" || exit 2; fi
[ -f tools/review-template.md ] || { echo "template assente: tools/review-template.md" >&2; exit 2; }

mkdir -p .omc/artifacts/ask tmp
# Tetto dei giri (AGENTS.md, ciclo di un'unità): 2 giri in tutto per unità, slug ...-roundN (o -reviewN, -contractN),
# con qualunque revisore; oltre il secondo giro la review non parte e la decisione passa al coordinatore (arbitraggio).
if ! [[ "$slug" =~ -(round|review|contract)([0-9]+)$ ]]; then
  echo "slug senza numero di giro: '$slug' (atteso ...-roundN)" >&2
  exit 2
fi
rtype="${BASH_REMATCH[1]}"
round="${BASH_REMATCH[2]}"
if [ "${#round}" -gt 2 ] || [ "$round" -gt 2 ]; then
  echo "limite di 2 giri raggiunto per '$slug': fermati e consegna al coordinatore l'ultimo artefatto con i rilievi aperti (arbitraggio)" >&2
  exit 3
fi
unit="${slug%-*}"
today="$(date +%Y%m%d)"
log="tmp/review-${slug}-neon.log"
out=".omc/artifacts/ask/review-${slug}-neon-${today}.md"
agent_out=".omc/artifacts/ask/review-${slug}-claude-${today}.md"
partial="tmp/review-${slug}-neon.partial.md"
for f in "$out" "$agent_out"; do
  [ ! -e "$f" ] || { echo "artefatto già presente: $f (nessuna sovrascrittura)" >&2; exit 2; }
done
pf="tmp/review-${slug}.prompt"
prompt="$(cat tools/review-template.md "$extra")"

# Istantanea del lavoro non committato a ogni giro (file modificati e nuovi, escluso il collegamento `data`): il delta
# del giro 2 lo calcola lo strumento, non l'autore. Il giro 2 richiede l'istantanea e un artefatto del giro 1.
snap="tmp/review-snap/${unit}-${rtype}${round}"
if [ "$round" = 2 ]; then
  prev="tmp/review-snap/${unit}-${rtype}1"
  [ -d "$prev" ] || { echo "manca l'istantanea del giro 1 ($prev): il giro 1 non è passato da questo strumento" >&2; exit 2; }
  r1ok=0
  for f in .omc/artifacts/ask/review-"${unit}"-"${rtype}"1-*.md; do
    if [ -f "$f" ] && judge "$f" > /dev/null 2>&1; then r1ok=1; fi
  done
  [ "$r1ok" -eq 1 ] || { echo "manca un artefatto valido del giro 1 (.omc/artifacts/ask/review-${unit}-${rtype}1-*.md con verdetto coerente): il giro 1 non risulta fatto" >&2; exit 2; }
fi
rm -rf "$snap"
mkdir -p "$snap"
snapshot "$wt" "$root/$snap"
if [ "$round" = 2 ]; then
  delta="tmp/review-delta-${unit}-round2.diff"
  rc=0
  diff -ruN "$prev" "$snap" > "$delta" || rc=$?
  [ "$rc" -le 1 ] || { echo "diff delle istantanee fallito (uscita $rc)" >&2; exit 2; }
  prompt="${prompt}

Delta del giro 2 rispetto al giro 1, calcolato dallo strumento: \`${dprefix}${delta}\`."
fi
prompt="${prompt}

Sei in sola lettura: leggi file ed esegui solo comandi che non modificano nulla (git diff, git log, cat, grep). Scrivi la
review come risposta finale, senza creare file."
printf '%s\n' "$prompt" > "$pf"

neon_model="gemini-4-neon-high"
# neon_unavailable <riga>: uscita 4 dopo la preparazione. Nessun ripiego: la review passa al coordinatore.
neon_unavailable() {
  echo "Neon non utilizzabile: $1" >&2
  echo "prompt pronto: $pf" >&2
  echo "artefatto da salvare: $agent_out" >&2
  echo "regola: AGENTS.md, «Delega e review»" >&2
  exit 4
}
command -v agy >/dev/null || neon_unavailable "agy non trovato nel PATH"
mrc=0
models_out="$(timeout 120 agy models < /dev/null 2>&1)" || mrc=$?
if [ "$mrc" -ne 0 ]; then
  neon_unavailable "'agy models' uscita $mrc$([ "$mrc" -ne 124 ] || echo " (timeout)"): $(awk 'NF {l=$0} END {print l}' <<< "$models_out")"
fi
if ! grep -q "^${neon_model}[[:space:]]" <<< "$models_out"; then
  neon_unavailable "$neon_model assente da 'agy models'"
fi

watch=("$wt")
[ "$wt" = "$rootp" ] || watch+=("$rootp")
before=(); for w in "${watch[@]}"; do st="$(git_state "$w")" || { echo "stato di git non leggibile in $w" >&2; exit 2; }; before+=("$st"); done
rc=0
( cd "$wt" && TMPDIR="$root/tmp" timeout 3600 agy -p "$prompt" --model "$neon_model" --mode plan --sandbox --print-timeout 3500s \
  --log-file "$root/$log" < /dev/null > "$root/$partial" 2>> "$root/$log" ) || rc=$?
for i in "${!watch[@]}"; do
  after="$(git_state "${watch[$i]}")" || { echo "stato di git non leggibile in ${watch[$i]}" >&2; exit 2; }
  [ "$after" = "${before[$i]}" ] || {
    echo "lo stato di git di ${watch[$i]} è cambiato durante la review (log: $log): il revisore non è in sola lettura, oppure qualcun altro ha modificato quella cartella nel frattempo" >&2
    exit 2
  }
done
if [ "$rc" -ne 0 ]; then
  neon_unavailable "agy uscita $rc$([ "$rc" -ne 124 ] || echo " (timeout)"), parziale: $partial, log: $log; ultima riga: $(awk 'NF {l=$0} END {print l}' "$root/$log" 2>/dev/null)"
fi
vrc=0
judge "$partial" > /dev/null || vrc=$?
if [ "$vrc" -ne 0 ]; then
  neon_unavailable "uscita di Neon non valida come review (parziale: $partial, log: $log)"
fi
mv -- "$partial" "$out"
echo "artefatto: $out"
verdict_exit "$out"
