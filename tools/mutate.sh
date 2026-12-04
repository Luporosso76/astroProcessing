#!/usr/bin/env bash
# Prova di mutazione: applica una patch, ricompila nel preset release SOLO i target dei test selezionati (gli output
# ninja che compaiono nei comandi dei test, da `ctest -N --show-only=json-v1`, tools/mutate_targets.py; un test senza
# target è errore), esegue i test indicati e si aspetta FALLIMENTO. Gli altri eseguibili non sono ricollegati, quindi
# non contengono mai codice mutato. Il file è sempre ripristinato e verificato con cmp; dopo il ripristino il file ha un
# timestamp nuovo, gli stessi target sono ricompilati e una seconda build non deve compilare né collegare nulla.
# RILEVATA solo se il junit di ctest mostra almeno un test eseguito e fallito; test non eseguiti o junit assente = errore.
# Uso: tools/mutate.sh [--project <dir>] <file> <patch> <ctest-regex> <log>   |   tools/mutate.sh --selftest
# --project: progetto con preset release Ninja e build in <dir>/build/release (default: questo repository; lo usa il
# selftest); i percorsi relativi si intendono dalla radice del progetto.
# Il junit è classificato da tools/mutate_classify.py; un output troncato da ctest è errore, mai rilevamento.
# Uscita: 0 mutazione rilevata (test falliti), 1 mutazione sopravvissuta (test passati),
#         2 errore dello strumento (patch non applicabile, compilazione fallita, nessun test, ripristino).
# --selftest: 0 ok; 2 prova fallita (come ogni errore dello strumento: 1 qui non esiste), cartella di lavoro
#         conservata in tmp/ per diagnosi. Richiamato da tools/check.sh --selftest.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
export TMPDIR="$root/tmp"
mkdir -p "$TMPDIR"
# Limiti d'output per test nel junit. Default di ctest: 307200 byte (falliti), 1024 (passati); oltre, ctest scarta la
# coda dell'output e il marcatore gtest finale sparisce. 64 MiB: ben oltre qualunque output di un test del progetto;
# se è superato lo stesso, mutate_classify.py riconosce il troncamento e dà errore.
ctest_limit_args=(--test-output-size-failed 67108864 --test-output-size-passed 67108864)

# classify <junit> <attesi> <script>: stampa l'esito del classificatore e ne ritorna l'uscita. Le uscite 0 e 1 valgono solo
# se l'output contiene la riga «junit:» che il classificatore stampa dopo l'avvio: un avvio fallito (import, interprete) esce
# con 1 senza quella riga e non deve diventare «mutazione sopravvissuta».
classify() {
  local out crc=0
  out="$(python3 -S "$3" "$1" "$2" 2>&1)" || crc=$?
  printf '%s\n' "$out"
  if [ "$crc" -le 1 ] && ! grep -q '^junit: ' <<< "$out"; then
    echo "INFRASTRUTTURA: il classificatore è uscito con $crc senza la riga 'junit:' (avvio fallito)"
    return 2
  fi
  return "$crc"
}

if [ "${1:-}" = "--selftest" ]; then
  [ "$#" -eq 1 ] || { echo "uso: tools/mutate.sh --selftest (senza altri argomenti)" >&2; exit 2; }
  d="$(mktemp -d "$root/tmp/mutate-selftest.XXXXXX")"
  ok=0
  trap 'if [ "$ok" -eq 1 ]; then rm -rf -- "$d" || { echo "rimozione della cartella del selftest fallita: $d" >&2; exit 2; }; else echo "cartella del selftest conservata per diagnosi: $d" >&2; fi' EXIT
  mkdir -p "$d/proj"
  cat > "$d/proj/CMakeLists.txt" <<'EOF'
cmake_minimum_required(VERSION 3.20)
project(mutate_selftest NONE)
enable_testing()
add_test(NAME long_fail COMMAND sh -c "i=0; while [ $i -lt 20000 ]; do echo riga-di-riempimento-$i; i=$((i+1)); done; echo '[  FAILED  ] Suite.Caso'; exit 1")
add_test(NAME early_fail COMMAND sh -c "echo '[  FAILED  ] Suite.Caso'; i=0; while [ $i -lt 20000 ]; do echo riga-di-riempimento-$i; i=$((i+1)); done; exit 1")
add_test(NAME plain_fail COMMAND sh -c "echo 'timeout simulato senza marcatore'; exit 1")
add_test(NAME pass COMMAND sh -c "echo ok")
add_test(NAME tool_error COMMAND sh -c "echo 'CHECK-RESULT: tool-error'; exit 1")
add_test(NAME defect COMMAND sh -c "echo 'CHECK-RESULT: defect'; exit 1")
EOF
  st_fail() { echo "mutate selftest fallito: $1" >&2; [ ! -f "$d/out.txt" ] || cat "$d/out.txt" >&2; exit 2; }
  (cd "$d/proj" && cmake -S . -B ../b >/dev/null) || st_fail "configurazione del progetto di prova"
  run() { # <regex> <n> <default|limit> [script]: ctest nel progetto di prova e classificazione del junit
    rm -f -- "$d/j.xml" "$d/out.txt"
    local cr=0
    if [ "$3" = default ]; then
      (cd "$d/b" && ctest -R "$1" --output-junit "$d/j.xml" >/dev/null 2>&1) || cr=$?
    else
      (cd "$d/b" && ctest -R "$1" --output-junit "$d/j.xml" "${ctest_limit_args[@]}" >/dev/null 2>&1) || cr=$?
    fi
    [ -s "$d/j.xml" ] || st_fail "junit assente per '$1' (ctest uscita $cr)"
    rc=0; classify "$d/j.xml" "$2" "${4:-$root/tools/mutate_classify.py}" >"$d/out.txt" 2>&1 || rc=$?
  }
  expect() { # <uscita> <descrizione> [testo atteso nella diagnosi]
    [ "$rc" -eq "$1" ] || st_fail "$2 (uscita $rc, atteso $1)"
    [ -z "${3:-}" ] || grep -q -- "$3" "$d/out.txt" || st_fail "$2 (diagnosi senza «$3»)"
  }
  run '^long_fail$' 1 default;   expect 2 "output troncato (marcatore in coda) col default di ctest" "troncato"
  run '^early_fail$' 1 default;  expect 2 "output troncato (marcatore in testa, quindi sopravvive) col default di ctest" "troncato"
  run '^long_fail$' 1 limit;     expect 0 "fallimento gtest con output lungo deve essere rilevato"
  run '^early_fail$' 1 limit;    expect 0 "fallimento gtest con marcatore in testa deve essere rilevato"
  run '^plain_fail$' 1 limit;    expect 2 "fallimento senza marcatore resta errore d'infrastruttura" "senza marcatore"
  run '^pass$' 1 limit;          expect 1 "test passato resta non rilevato"
  run '^(pass|long_fail)$' 2 limit; expect 0 "un solo fallito su due basta a rilevare"
  run '^(pass|plain_fail)$' 2 limit; expect 2 "nessun marcatore su un fallito su due resta errore" "senza marcatore"
  run '^(long_fail|plain_fail)$' 2 limit; expect 2 "un fallito marcato e uno senza marcatore resta errore" "senza marcatore"
  run '^tool_error$' 1 limit;    expect 2 "tool-error è errore dello strumento" "tool-error"
  run '^defect$' 1 limit;        expect 0 "CHECK-RESULT: defect è rilevato"
  printf 'import modulo_inesistente_per_il_selftest\n' > "$d/stub.py"
  run '^pass$' 1 limit "$d/stub.py"; expect 2 "avvio fallito del classificatore non è sopravvivenza" "avvio fallito"
  # Selezione dei target, end-to-end su un progetto C minimo: due eseguibili sulla stessa libreria, uno solo selezionato.
  p="$d/cproj"
  mkdir -p "$p"
  cat > "$p/CMakeLists.txt" <<'EOF'
cmake_minimum_required(VERSION 3.20)
project(mutate_targets_selftest C)
enable_testing()
add_library(core STATIC core.c)
add_executable(t_add t_add.c)
target_link_libraries(t_add core)
add_executable(t_other t_other.c)
target_link_libraries(t_other core)
add_test(NAME add COMMAND t_add)
add_test(NAME other COMMAND t_other)
add_test(NAME wrapped COMMAND sh -c "exec \"$0\"" $<TARGET_FILE:t_add>)
add_test(NAME script COMMAND sh -c "echo ok")
EOF
  cat > "$p/CMakePresets.json" <<'EOF'
{"version": 6,
 "configurePresets": [{"name": "release", "generator": "Ninja", "binaryDir": "${sourceDir}/build/release",
                       "cacheVariables": {"CMAKE_BUILD_TYPE": "Release"}}],
 "buildPresets": [{"name": "release", "configurePreset": "release"}],
 "testPresets": [{"name": "release", "configurePreset": "release"}]}
EOF
  printf 'int add(int a, int b) { return a + b; }\n' > "$p/core.c"
  printf '#include <stdio.h>\nint add(int, int);\nint main(void) { if (add(2, 3) != 5) { puts("[  FAILED  ] Add.Somma"); return 1; } return 0; }\n' > "$p/t_add.c"
  cp -- "$p/t_add.c" "$p/t_other.c"
  cp -- "$p/core.c" "$d/core.orig"
  mkpatch() { # <testo mutato> <patch>
    printf '%s\n' "$1" > "$d/core.mut"
    if diff -u "$p/core.c" "$d/core.mut" > "$2"; then st_fail "patch vuota per «$1»"; fi
    [ -s "$2" ] || st_fail "diff fallito per «$1»"
  }
  mkpatch 'int add(int a, int b) { return a - b; }' "$d/kill.patch"
  mkpatch 'int add(int a, int b) { return b + a; }' "$d/survive.patch"
  mkpatch 'int add(int a, int b) { return a +; }' "$d/broken.patch"
  (cd "$p" && cmake --preset release >/dev/null && cmake --build --preset release >/dev/null) || st_fail "build del progetto C di prova"
  other_mtime="$(stat -c '%y %i' "$p/build/release/t_other")"
  mut() { # <patch> <regex> <log>
    rc=0; "$0" --project "$p" "$p/core.c" "$1" "$2" "$3" > "$d/out.txt" 2>&1 || rc=$?
    cmp -s -- "$d/core.orig" "$p/core.c" || st_fail "core.c non ripristinato dopo $1 ($2)"
  }
  mut "$d/kill.patch" '^(add|wrapped)$' "$d/m-kill.log"; expect 0 "mutazione rilevata sul solo target selezionato" "RILEVATA"
  grep -q '^target selezionati (1): t_add$' "$d/m-kill.log" || st_fail "attesi i soli target t_add (log $d/m-kill.log)"
  grep -q 'ricompilazione dopo il ripristino riuscita e verificata' "$d/m-kill.log" || st_fail "ricompilazione dopo il ripristino non verificata"
  [ "$(stat -c '%y %i' "$p/build/release/t_other")" = "$other_mtime" ] || st_fail "t_other ricollegato: la build non è limitata ai test selezionati"
  (cd "$p/build/release" && ninja -n t_add | grep -q '^ninja: no work to do\.$') || st_fail "t_add non aggiornato dopo il ripristino"
  "$p/build/release/t_add" || st_fail "t_add contiene ancora il codice mutato"
  mut "$d/survive.patch" '^add$' "$d/m-survive.log"; expect 1 "mutazione equivalente sopravvive" "SOPRAVVISSUTA"
  mut "$d/kill.patch" '^(add|script)$' "$d/m-script.log"; expect 2 "test senza target risolvibile è errore" "senza target"
  grep -q '^  script: .*sh -c echo ok$' "$d/out.txt" || st_fail "il test senza target non è elencato"
  grep -q 'file mai modificato' "$d/m-script.log" || st_fail "file toccato prima della risoluzione dei target"
  mut "$d/broken.patch" '^add$' "$d/m-broken.log"; expect 2 "mutazione che non compila è errore" "non compila"
  grep -q 'ricompilazione dopo il ripristino riuscita e verificata' "$d/m-broken.log" || st_fail "ripristino dopo una mutazione che non compila non verificato"
  mut "$d/kill.patch" '^nessuno$' "$d/m-none.log"; expect 2 "regex senza test è errore" "senza target"
  mut "$d/kill.patch" '^(add|other)$' "$d/m-multi.log"; expect 0 "selezione con due target" "RILEVATA"
  grep -q '^target selezionati (2): t_add t_other$' "$d/m-multi.log" || st_fail "attesi i target t_add e t_other (log $d/m-multi.log)"
  grep -q 'verificata (nulla da ricompilare) su 2 target' "$d/m-multi.log" || st_fail "ripristino non verificato sui due target"
  # Deriva: una mutazione di CMakeLists.txt che sposta il test su un altro eseguibile cambia i target ed è errore.
  cp -- "$p/CMakeLists.txt" "$d/cmake.orig"
  sed 's/^add_test(NAME add COMMAND t_add)$/add_test(NAME add COMMAND t_other)/' "$p/CMakeLists.txt" > "$d/cmake.mut"
  if diff -u "$p/CMakeLists.txt" "$d/cmake.mut" > "$d/drift.patch"; then st_fail "patch di deriva vuota"; fi
  rc=0; "$0" --project "$p" "$p/CMakeLists.txt" "$d/drift.patch" '^add$' "$d/m-drift.log" > "$d/out.txt" 2>&1 || rc=$?
  expect 2 "deriva dei target dopo la mutazione è errore" "target diversi"
  cmp -s -- "$d/cmake.orig" "$p/CMakeLists.txt" || st_fail "CMakeLists.txt non ripristinato dopo la deriva"
  grep -q 'ricompilazione dopo il ripristino riuscita e verificata' "$d/m-drift.log" || st_fail "ripristino dopo la deriva non verificato"
  ok=1
  echo "mutate selftest: ok"
  exit 0
fi
proj="$root"
if [ "${1:-}" = "--project" ]; then
  [ "$#" -ge 2 ] || { echo "uso: tools/mutate.sh [--project <dir>] <file> <patch> <ctest-regex> <log>" >&2; exit 2; }
  proj="$(cd "$2" && pwd)" || { echo "progetto assente: $2" >&2; exit 2; }
  shift 2
fi
if [ "$#" -ne 4 ]; then
  echo "uso: tools/mutate.sh [--project <dir>] <file> <patch> <ctest-regex> <log>" >&2
  exit 2
fi
cd "$proj"
file="$1"; patch_file="$2"; regex="$3"; log="$4"
[ -f "$file" ] || { echo "file assente: $file" >&2; exit 2; }
[ -f "$patch_file" ] || { echo "patch assente: $patch_file" >&2; exit 2; }
command -v patch >/dev/null || { echo "patch non trovato nel PATH" >&2; exit 2; }

export CCACHE_DIR="$root/tmp/cache/ccache"
mkdir -p "$TMPDIR" "$CCACHE_DIR" "$(dirname "$log")"
source "$root/tools/cpu_cap.sh"
bdir="$proj/build/release"

backup="$(mktemp "$root/tmp/mutate-backup.XXXXXX")"
work="$(mktemp -d "$root/tmp/mutate-work.XXXXXX")"
cp -- "$file" "$backup"
restored=0
patched=0
targets=()

{
  echo "== mutazione $(date -Iseconds)"
  echo "progetto: $proj"
  echo "file: $file"
  echo "patch: $patch_file"
  echo "test: $regex"
} > "$log"

fail() { echo "$1" | tee -a "$log" >&2; exit 2; }

# Programma di build del preset (Ninja): serve per elencare gli output e per la verifica «nulla da ricompilare».
make_program() {
  local p
  p="$(sed -n 's/^CMAKE_MAKE_PROGRAM:[A-Z]*=//p' "$bdir/CMakeCache.txt")"
  [ -n "$p" ] || fail "CMAKE_MAKE_PROGRAM assente in $bdir/CMakeCache.txt"
  grep -q '^CMAKE_GENERATOR:INTERNAL=Ninja$' "$bdir/CMakeCache.txt" || fail "il preset release non usa Ninja: la selezione dei target richiede Ninja"
  command -v "$p" || fail "CMAKE_MAKE_PROGRAM=$p non eseguibile"
}

# resolve_targets <out>: target ninja dei test selezionati (tools/mutate_targets.py). Ogni test senza target è errore.
resolve_targets() {
  ctest --preset release -N -R "$regex" --show-only=json-v1 > "$work/sel.json" 2>> "$log" \
    || fail "ctest --show-only=json-v1 fallito: vedi $log"
  "$ninja" -C "$bdir" -t targets all > "$work/ninja-targets.txt" 2>> "$log" || fail "ninja -t targets all fallito: vedi $log"
  local rrc=0
  python3 -S "$root/tools/mutate_targets.py" "$work/sel.json" "$work/ninja-targets.txt" "$bdir" > "$1" 2> "$work/resolve.err" || rrc=$?
  cat "$work/resolve.err" >> "$log"
  if [ "$rrc" -ne 0 ]; then
    cat "$work/resolve.err" >&2
    fail "selezione '$regex' senza target risolvibili (uscita $rrc). I test gtest_discover_tests compaiono solo dopo una prima build del preset release."
  fi
}

build_targets() { cmake --build --preset release --target "${targets[@]}" >> "$log" 2>&1; }

# Verifica che per i target selezionati non resti nulla da ricompilare: una seconda build reale non deve compilare né
# collegare nulla. Non `ninja -n`: i comandi custom sempre eseguiti (source_revision, con restat) lì risultano come
# lavoro residuo anche quando la build reale non tocca alcun oggetto.
# shellcheck disable=SC2329 # chiamata da restore
targets_uptodate() {
  local out
  out="$(NINJA_STATUS='[%f/%t] ' "$ninja" -C "$bdir" -j "$CMAKE_BUILD_PARALLEL_LEVEL" "${targets[@]}" 2>&1)" \
    || { printf '%s\n' "$out" >> "$log"; return 1; }
  printf '%s\n' "$out" >> "$log"
  ! grep -qE '^\[[0-9]+/[0-9]+\] (Building|Linking) ' <<< "$out"
}

# shellcheck disable=SC2329 # invocata dal trap EXIT
restore() {
  [ "$restored" -eq 0 ] || return 0
  restored=1
  if [ "$patched" -eq 0 ]; then
    if cmp -s -- "$backup" "$file"; then
      echo "file mai modificato (patch non applicata), verificato con cmp: nessuna ricompilazione necessaria" | tee -a "$log"
      rm -f -- "$backup"; rm -rf -- "$work"
      return 0
    fi
    echo "RIPRISTINO: $file differisce dalla copia presa prima della patch ($backup), modificato da altri" | tee -a "$log" >&2
    exit 2
  fi
  cp -- "$backup" "$file"
  touch -- "$file"
  if ! cmp -s -- "$backup" "$file"; then
    echo "RIPRISTINO FALLITO: $file differisce dall'originale salvato in $backup" | tee -a "$log" >&2
    exit 2
  fi
  echo "ripristino verificato con cmp: $file" | tee -a "$log"
  rm -f -- "$backup"
  if ! build_targets; then
    echo "RICOMPILAZIONE DOPO IL RIPRISTINO FALLITA: vedi $log" | tee -a "$log" >&2
    exit 2
  fi
  if ! targets_uptodate; then
    echo "RICOMPILAZIONE DOPO IL RIPRISTINO NON VERIFICATA: la seconda build compila o collega ancora (vedi $log)" | tee -a "$log" >&2
    exit 2
  fi
  echo "ricompilazione dopo il ripristino riuscita e verificata (nulla da ricompilare) su ${#targets[@]} target" | tee -a "$log"
  rm -rf -- "$work"
}
trap restore EXIT

# Baseline: la stessa selezione, nello stesso preset e ambiente, sul sorgente originale deve passare tutta.
# Si ricompilano solo i target dei test selezionati; dopo la build la selezione deve risolvere agli stessi target.
cmake --preset release >> "$log" 2>&1 || fail "configurazione release fallita: vedi $log"
ninja="$(make_program)"
resolve_targets "$work/targets.0"
mapfile -t targets < "$work/targets.0"
echo "target selezionati (${#targets[@]}): ${targets[*]}" >> "$log"
build_targets || fail "compilazione del sorgente originale fallita: vedi $log"
resolve_targets "$work/targets.1"
cmp -s -- "$work/targets.0" "$work/targets.1" \
  || fail "la selezione '$regex' è cambiata dopo la compilazione (test scoperti dalla build): rilanciare la mutazione"
count="$(ctest --preset release -N -R "$regex" | sed -n 's/^Total Tests: //p')"
if [ -z "$count" ] || [ "$count" -eq 0 ]; then
  fail "nessun test corrisponde a '$regex'"
fi
if ! ctest --preset release -R "$regex" >> "$log" 2>&1; then
  fail "baseline non verde: i $count test selezionati falliscono già sul sorgente originale (vedi $log)"
fi
echo "baseline verde: $count test" >> "$log"

patched=1
if ! patch --no-backup-if-mismatch "$file" < "$patch_file" >> "$log" 2>&1; then
  fail "patch non applicabile: vedi $log"
fi

cmake --preset release >> "$log" 2>&1 || fail "configurazione release fallita: vedi $log"
build_targets || fail "la mutazione non compila: non è una prova valida (vedi $log)"
resolve_targets "$work/targets.2"
cmp -s -- "$work/targets.0" "$work/targets.2" \
  || fail "con la mutazione la selezione '$regex' risolve a target diversi: la prova non è confrontabile con la baseline"

count="$(ctest --preset release -N -R "$regex" | sed -n 's/^Total Tests: //p')"
if [ -z "$count" ] || [ "$count" -eq 0 ]; then
  fail "nessun test corrisponde a '$regex'"
fi

junit="$work/junit.xml"
rm -f -- "$junit"
status=0
ctest --preset release -R "$regex" --output-junit "$junit" "${ctest_limit_args[@]}" >> "$log" 2>&1 || status=$?
[ -s "$junit" ] || fail "junit di ctest assente: errore dell'infrastruttura (uscita $status)"
verdict=0
classify "$junit" "$count" "$root/tools/mutate_classify.py" >> "$log" || verdict=$?
rm -f -- "$junit"
if [ "$verdict" -eq 0 ]; then
  echo "RILEVATA: la mutazione fa fallire almeno un test fra i $count selezionati (ctest uscita $status)" | tee -a "$log"
  exit 0
elif [ "$verdict" -eq 1 ]; then
  echo "SOPRAVVISSUTA: i $count test selezionati passano con la mutazione" | tee -a "$log" >&2
  exit 1
fi
echo "errore dell'infrastruttura nell'esecuzione dei test: vedi $log" | tee -a "$log" >&2
exit 2
