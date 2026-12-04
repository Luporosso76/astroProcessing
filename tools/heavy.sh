#!/usr/bin/env bash
# Comandi e wrapper passati fra apici singoli si espandono nella shell figlia, non qui.
# shellcheck disable=SC2016
# Controllo d'ammissione globale per il lavoro pesante (build, suite, mutazioni) di tutti i worktree del progetto.
# Uso: tools/heavy.sh [-k K] [--wait SECONDI] -- <comando…>
#      tools/heavy.sh --status | --limit N|auto | --reserve-gb G | --selftest
# Il pool sta nel checkout principale (<principale>/tmp/heavy-slots/, dal git common dir): N slot, N = tetto di
# tools/cpu_cap.sh. Un comando parte quando, insieme: il tetto corrente (file `limit`, `--limit`) non è in pausa e
# slot occupati + K <= tetto corrente; MemAvailable >= riserva (file `reserve-gb`, default 6 GiB) + K × 2,5 GiB;
# carico a 1 minuto < nproc. Gli slot sono flock su file del pool tenuti aperti dal wrapper e dal comando: alla morte
# del processo li rilascia il kernel. Le decisioni d'ammissione passano dal lock `admit.lock`, così il conteggio degli
# occupati e la presa degli slot non si intrecciano fra richiedenti.
# Il comando gira in uno scope systemd utente con MemoryMax = K × 2,5 GiB + 1 GiB, MemorySwapMax=0 (oltre il budget
# l'OOM uccide invece di far swappare il PC) e CPUQuota = K × 100%; CMAKE_BUILD_PARALLEL_LEVEL e CTEST_PARALLEL_LEVEL
# valgono K salvo un valore minore del chiamante; ASTRO_HEAVY_SLOTS=K marca l'annidamento: dentro, esecuzione diretta.
# Uscita: quella del comando; 2 uso errato o ambiente non conforme; 75 attesa scaduta (--wait, default 480 s).
# Variabili HEAVY_TEST_* (pool, N, memoria, carico, polling, MemoryMax): solo per --selftest, accettate solo con
# HEAVY_TEST_POOL dentro tmp/heavy-selftest.* di questo checkout.
set -euo pipefail

# Percorsi fisici: il pool di prova passa da realpath e va confrontato con la stessa forma.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(cd "$here/.." && pwd -P)"
self="$here/heavy.sh"
slot_kib=$((2560 * 1024))
margin_mib=1024

die() { echo "heavy: $1" >&2; exit 2; }

# Il pool è globale: CPU installate, non la quota CPU dello scope in cui gira il chiamante (nproc la rispetta).
cpus="$(nproc --all)"
max_n=$(( cpus * 7 / 10 ))
max_n=$(( max_n > 0 ? max_n : 1 ))
poll=5
memmax_mib=""
test_mode=0
if [ -n "${HEAVY_TEST_POOL:-}" ]; then
  [ -d "$HEAVY_TEST_POOL" ] || die "HEAVY_TEST_POOL=$HEAVY_TEST_POOL non è una cartella"
  pool="$(realpath -e -- "$HEAVY_TEST_POOL")" || die "realpath di HEAVY_TEST_POOL=$HEAVY_TEST_POOL fallito"
  case "$pool" in
    "$root"/tmp/heavy-selftest.*/*) die "HEAVY_TEST_POOL=$pool: atteso tmp/heavy-selftest.* stesso, non una sottocartella" ;;
    "$root"/tmp/heavy-selftest.*) ;;
    *) die "HEAVY_TEST_POOL=$pool fuori da $root/tmp/heavy-selftest.*: le variabili HEAVY_TEST_* valgono solo per --selftest" ;;
  esac
  test_mode=1
  max_n="${HEAVY_TEST_N:-$max_n}"
  poll="${HEAVY_TEST_POLL:-$poll}"
  memmax_mib="${HEAVY_TEST_MEMMAX_MIB:-}"
  [[ "$poll" =~ ^(0|[1-9][0-9]{0,2})(\.[0-9]{1,3})?$ ]] || die "HEAVY_TEST_POLL=$poll non valido"
  [ -z "$memmax_mib" ] || [[ "$memmax_mib" =~ ^[1-9][0-9]{0,6}$ ]] || die "HEAVY_TEST_MEMMAX_MIB=$memmax_mib non valido"
  [ -z "${HEAVY_TEST_MEM_KIB:-}" ] || [[ "$HEAVY_TEST_MEM_KIB" =~ ^(0|[1-9][0-9]{0,11})$ ]] || die "HEAVY_TEST_MEM_KIB=$HEAVY_TEST_MEM_KIB non valido"
  [ -z "${HEAVY_TEST_LOAD:-}" ] || [[ "$HEAVY_TEST_LOAD" =~ ^[0-9]{1,4}(\.[0-9]{1,2})?$ ]] || die "HEAVY_TEST_LOAD=$HEAVY_TEST_LOAD non valido"
else
  for v in HEAVY_TEST_N HEAVY_TEST_MEM_KIB HEAVY_TEST_LOAD HEAVY_TEST_POLL HEAVY_TEST_MEMMAX_MIB; do
    [ -z "${!v+set}" ] || die "$v impostata senza HEAVY_TEST_POOL: le variabili HEAVY_TEST_* valgono solo per --selftest"
  done
  common="$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)" \
    || die "git rev-parse --git-common-dir fallito in $here: il pool sta nel checkout principale e serve git"
  pool="$(dirname "$common")/tmp/heavy-slots"
fi
[[ "$max_n" =~ ^[1-9][0-9]{0,3}$ ]] || die "numero di slot non valido: $max_n"

mem_available_kib() {
  if [ "$test_mode" -eq 1 ] && [ -n "${HEAVY_TEST_MEM_KIB:-}" ]; then echo "$HEAVY_TEST_MEM_KIB"; return; fi
  local v
  v="$(awk '$1 == "MemAvailable:" {print $2}' /proc/meminfo)"
  [[ "$v" =~ ^[0-9]+$ ]] || die "MemAvailable non leggibile da /proc/meminfo"
  echo "$v"
}
load1() {
  if [ "$test_mode" -eq 1 ] && [ -n "${HEAVY_TEST_LOAD:-}" ]; then echo "$HEAVY_TEST_LOAD"; return; fi
  local v
  v="$(awk '{print $1}' /proc/loadavg)"
  [[ "$v" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die "carico non leggibile da /proc/loadavg"
  echo "$v"
}

mem_total_kib() {
  if [ "$test_mode" -eq 1 ] && [ -n "${HEAVY_TEST_MEM_KIB:-}" ]; then echo "$HEAVY_TEST_MEM_KIB"; return; fi
  local v
  v="$(awk '$1 == "MemTotal:" {print $2}' /proc/meminfo)"
  [[ "$v" =~ ^[0-9]+$ ]] || die "MemTotal non leggibile da /proc/meminfo"
  echo "$v"
}

ensure_pool() {
  mkdir -p "$pool" || die "creazione del pool fallita: $pool"
  local i
  for ((i = 0; i < max_n; i++)); do
    [ -e "$pool/slot.$i" ] || touch -- "$pool/slot.$i"
  done
}

# Tetto corrente: file `limit` (0 = pausa, 1..N); assente = tetto massimo. Un contenuto non valido è errore.
current_limit() {
  if [ ! -e "$pool/limit" ]; then echo "$max_n"; return; fi
  local v
  v="$(cat "$pool/limit")"
  [[ "$v" =~ ^[0-9]{1,4}$ ]] && [ "$v" -le "$max_n" ] || die "$pool/limit contiene «$v»: atteso un intero fra 0 e $max_n (correggere con --limit N|auto)"
  echo "$((10#$v))"
}
reserve_gb() {
  if [ ! -e "$pool/reserve-gb" ]; then echo 6; return; fi
  local v
  v="$(cat "$pool/reserve-gb")"
  [[ "$v" =~ ^[0-9]{1,3}$ ]] || die "$pool/reserve-gb contiene «$v»: atteso un intero di GiB (correggere con --reserve-gb G)"
  echo "$((10#$v))"
}

# Lock d'ammissione: serializza conteggio e presa degli slot (e il sondaggio di --status).
# flock -E 75 separa la contesa (75) da un errore reale di flock (altre uscite): niente errori scambiati per «occupato».
admit_lock() {
  local r=0
  exec {admit_fd}>>"$pool/admit.lock" || die "apertura di $pool/admit.lock fallita"
  flock -w 30 -E 75 "$admit_fd" || r=$?
  [ "$r" -ne 75 ] || die "lock d'ammissione $pool/admit.lock non ottenuto in 30 s"
  [ "$r" -eq 0 ] || die "flock su $pool/admit.lock fallito (uscita $r)"
}
admit_unlock() { exec {admit_fd}>&-; }

# Da chiamare col lock d'ammissione: stampa gli indici degli slot occupati (flock tenuto da un altro descrittore).
# Un errore (apertura, flock) esce senza la riga «end», che read_busy esige.
busy_slots() {
  local i p r
  for ((i = 0; i < max_n; i++)); do
    exec {p}<>"$pool/slot.$i" || { echo "heavy: apertura di $pool/slot.$i fallita" >&2; exit 1; }
    r=0; flock -n -E 75 "$p" || r=$?
    exec {p}>&-
    case "$r" in
      0) ;;
      75) echo "$i" ;;
      *) echo "heavy: flock su $pool/slot.$i fallito (uscita $r)" >&2; exit 1 ;;
    esac
  done
  echo end
}
# read_busy: riempie l'array `busy`; senza la riga finale «end» il sondaggio è fallito e l'ammissione si ferma.
read_busy() {
  mapfile -t busy < <(busy_slots)
  [ "${#busy[@]}" -gt 0 ] && [ "${busy[-1]}" = end ] || die "sondaggio degli slot in $pool fallito"
  unset 'busy[-1]'
}

status() {
  ensure_pool
  admit_lock
  local busy limit reserve i
  read_busy
  limit="$(current_limit)"
  reserve="$(reserve_gb)"
  if [ "$limit" -eq 0 ]; then echo "tetto corrente: 0 (pausa impostata dall'utente), tetto massimo: $max_n"
  else echo "tetto corrente: $limit, tetto massimo: $max_n"; fi
  echo "slot occupati: ${#busy[@]}"
  for i in "${busy[@]}"; do echo "  slot $i: $(cat "$pool/slot.$i")"; done
  admit_unlock
  echo "riserva di memoria: $reserve GiB; MemAvailable: $(( $(mem_available_kib) / 1024 )) MiB; carico a 1 minuto: $(load1) (soglia: < $cpus)"
  echo "pool: $pool"
}

if [ "${1:-}" = "--selftest" ]; then
  [ "$#" -eq 1 ] || die "uso: tools/heavy.sh --selftest (senza altri argomenti)"
  [ "$test_mode" -eq 0 ] || die "--selftest non si annida in un pool di prova"
  mkdir -p "$root/tmp"
  d="$(mktemp -d "$root/tmp/heavy-selftest.XXXXXX")"
  ok=0
  bg=()
  # shellcheck disable=SC2329 # invocata dal trap EXIT
  cleanup() {
    local p rw
    for p in "${bg[@]}"; do
      if kill -KILL -- "-$p" 2>/dev/null; then
        rw=0; wait "$p" 2>/dev/null || rw=$?
        echo "detentore $p ucciso dalla pulizia del selftest (uscita $rw)" >&2
      fi
    done
    if [ "$ok" -eq 1 ]; then rm -rf -- "$d"; else echo "cartella del selftest conservata per diagnosi: $d" >&2; fi
  }
  trap cleanup EXIT
  fail() { echo "heavy selftest fallito: $1" >&2; [ ! -f "$d/out" ] || cat "$d/out" >&2; exit 2; }
  export HEAVY_TEST_POOL="$d" HEAVY_TEST_N=4 HEAVY_TEST_POLL=0.2 HEAVY_TEST_MEM_KIB=$((64 * 1024 * 1024)) HEAVY_TEST_LOAD=0.5
  unset ASTRO_HEAVY_SLOTS CMAKE_BUILD_PARALLEL_LEVEL CTEST_PARALLEL_LEVEL
  h() { rc=0; "$self" "$@" > "$d/out" 2>&1 || rc=$?; }
  expect() { # <uscita> <descrizione> [testo atteso]
    [ "$rc" -eq "$1" ] || fail "$2 (uscita $rc, attesa $1)"
    [ -z "${3:-}" ] || grep -q -- "$3" "$d/out" || fail "$2 (output senza «$3»)"
  }
  # Avvia in un gruppo di processi proprio un detentore di slot e aspetta che li abbia presi.
  hold() { # <k> <secondi> <slot occupati attesi dopo la presa>
    setsid "$self" -k "$1" --wait 30 -- sleep "$2" > "$d/hold.$1.$2" 2>&1 &
    bg+=("$!")
    local t=0
    until [ "$("$self" --status | sed -n 's/^slot occupati: //p')" -ge "$3" ]; do
      t=$((t + 1)); [ "$t" -lt 300 ] || fail "il detentore -k $1 non ha preso gli slot"
      sleep 0.1
    done
  }
  # Errori d'uso.
  for bad in "" "-k" "-k 0 -- true" "-k x -- true" "-k 5 -- true" "--wait x -- true" "-k 2 true" "-k 2 --" \
             "--bogus -- true" "--limit 5" "--limit x" "--limit" "--reserve-gb x" "--status extra" "--limit 2 -- true"; do
    # shellcheck disable=SC2086
    h $bad; expect 2 "«$bad» doveva uscire con 2"
  done
  h -k 5 -- true; expect 2 "K oltre il tetto massimo" "tetto massimo"
  ( unset HEAVY_TEST_POOL; rc=0; "$self" -k 1 -- true > "$d/out" 2>&1 || rc=$?; [ "$rc" -eq 2 ] && grep -q "solo per --selftest" "$d/out" ) \
    || fail "HEAVY_TEST_N senza pool di prova doveva uscire con 2"
  # Esecuzione, ambiente, uscita del comando.
  h -k 2 -- sh -c 'echo "$CMAKE_BUILD_PARALLEL_LEVEL $CTEST_PARALLEL_LEVEL $ASTRO_HEAVY_SLOTS"'
  expect 0 "esecuzione con K=2"; grep -qx '2 2 2' "$d/out" || fail "ambiente atteso «2 2 2»"
  rc=0; CMAKE_BUILD_PARALLEL_LEVEL=1 CTEST_PARALLEL_LEVEL=9 "$self" -k 2 -- sh -c 'echo "$CMAKE_BUILD_PARALLEL_LEVEL $CTEST_PARALLEL_LEVEL"' > "$d/out" 2>&1 || rc=$?
  expect 0 "esecuzione con livelli del chiamante"; grep -qx '1 2' "$d/out" || fail "il livello minore del chiamante resta, il maggiore scende a K"
  h -k 1 -- sh -c 'exit 7'; expect 7 "l'uscita del comando passa invariata"
  h -k 1 --wait 08 -- true; expect 0 "--wait con zero iniziale letto in base 10"
  # tools/cpu_cap.sh: dentro lo scope il tetto è K; fuori, ASTRO_HEAVY_SLOTS oltre min(nproc, 70%) è rifiutato.
  h -k 2 -- bash -c "source '$root/tools/cpu_cap.sh'; echo cap \$CMAKE_BUILD_PARALLEL_LEVEL"
  expect 0 "cpu_cap.sh dentro -k 2"; grep -qx 'cap 2' "$d/out" || fail "cpu_cap.sh dentro -k 2: atteso tetto 2"
  for bad in "ASTRO_HEAVY_SLOTS=99" "ASTRO_HEAVY_SLOTS=x" "ASTRO_HEAVY_SLOTS=0" "ASTRO_HEAVY_SLOTS=2 CMAKE_BUILD_PARALLEL_LEVEL=3"; do
    rc=0
    # shellcheck disable=SC2086
    env $bad bash -c "source '$root/tools/cpu_cap.sh'" > "$d/out" 2>&1 || rc=$?
    expect 2 "cpu_cap.sh con $bad"
  done
  h -k 1 -- sh -c 'cat /sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup)/cpu.max'
  expect 0 "lettura di cpu.max nello scope"; grep -qx '100000 100000' "$d/out" || fail "CPUQuota=100% atteso per K=1"
  # OOM nello scope.
  rc=0; HEAVY_TEST_MEMMAX_MIB=64 "$self" -k 1 -- python3 -S -c 'b = b"x" * (512 * 1024 * 1024)' > "$d/out" 2>&1 || rc=$?
  expect 137 "il comando oltre MemoryMax è ucciso" "ucciso per memoria"
  rc=0; HEAVY_TEST_MEMMAX_MIB=64 "$self" -k 1 -- sh -c 'python3 -S -c "b = b\"x\" * (512 * 1024 * 1024)"; exit 0' > "$d/out" 2>&1 || rc=$?
  expect 137 "OOM assorbito dal comando (uscita 0) resta un errore" "ucciso per memoria"
  # Inoltro di TERM e INT allo scope: il comando (sleep 30) finisce subito e gli slot tornano liberi.
  for sig in TERM INT; do
    env --default-signal=INT setsid "$self" -k 4 --wait 10 -- sleep 30 > "$d/sig.$sig" 2>&1 &
    sp=$!; bg+=("$sp")
    t=0
    until [ "$("$self" --status | sed -n 's/^slot occupati: //p')" -eq 4 ] && grep -q started "$d/run.$sp" 2>/dev/null; do
      t=$((t + 1)); [ "$t" -lt 300 ] || fail "il comando per la prova di $sig non è partito"
      sleep 0.1
    done
    t0=$SECONDS; kill -s "$sig" "$sp"
    rc=0; wait "$sp" || rc=$?
    [ "$rc" -ne 0 ] || fail "$sig: heavy.sh doveva uscire con codice non nullo"
    [ $((SECONDS - t0)) -lt 10 ] || fail "$sig non inoltrato: il comando è arrivato alla fine"
    grep -q "segnale $sig ricevuto" "$d/sig.$sig" || { cat "$d/sig.$sig" >&2; fail "$sig: inoltro non dichiarato"; }
    h -k 4 --wait 5 -- true; expect 0 "slot liberi dopo $sig"
  done
  # Attesa: con 3 slot su 4 occupati, K=2 attende la fine del detentore e poi parte.
  hold 3 3 3
  t0=$SECONDS; h -k 2 --wait 20 -- true; expect 0 "K=2 parte dopo il rilascio"
  [ $((SECONDS - t0)) -ge 1 ] || fail "K=2 non ha atteso il detentore"
  # Timeout 75 sugli slot, con il comando da rilanciare nel messaggio; rilascio dell'acquisizione parziale.
  hold 3 6 3
  h -k 2 --wait 1 -- echo 'a b'; expect 75 "attesa scaduta sugli slot" "slot"
  grep -q "heavy.sh -k 2 --wait 1 -- echo a\\\\ b" "$d/out" || fail "il messaggio di uscita 75 non riporta il comando da rilanciare"
  h -k 1 --wait 0 -- true; expect 0 "lo slot libero resta libero dopo il tentativo fallito di K=2"
  # Rilascio alla morte del processo: SIGKILL a wrapper e comando, gli slot tornano liberi.
  hold 4 60 4
  h --status; expect 0 "--status"
  grep -q '^slot occupati: 4$' "$d/out" || fail "--status: attesi 4 slot occupati"
  grep -q 'pid=.*cmd=sleep 60' "$d/out" || fail "--status: pid e comando assenti"
  grep -q 'carico a 1 minuto' "$d/out" || fail "--status: carico assente"
  kill -KILL -- "-${bg[-1]}"; wait "${bg[-1]}" 2>/dev/null && fail "il detentore ucciso non doveva uscire con 0"
  h -k 4 --wait 5 -- true; expect 0 "slot rilasciati dal kernel dopo SIGKILL"
  # Annidamento: dentro heavy.sh si esegue subito, anche a pool pieno.
  hold 4 5 4
  rc=0; ASTRO_HEAVY_SLOTS=4 "$self" -k 4 --wait 0 -- sh -c 'echo annidato $ASTRO_HEAVY_SLOTS' > "$d/out" 2>&1 || rc=$?
  expect 0 "annidamento eseguito direttamente"; grep -qx 'annidato 4' "$d/out" || fail "annidamento: output inatteso"
  for bad in "ASTRO_HEAVY_SLOTS=0" "ASTRO_HEAVY_SLOTS=x" "ASTRO_HEAVY_SLOTS=5" "ASTRO_HEAVY_SLOTS="; do
    rc=0; env "$bad" "$self" -k 1 --wait 0 -- true > "$d/out" 2>&1 || rc=$?
    expect 2 "annidamento con $bad" "ASTRO_HEAVY_SLOTS"
  done
  rc=0; ASTRO_HEAVY_SLOTS=1 "$self" -k 2 --wait 0 -- true > "$d/out" 2>&1 || rc=$?
  expect 2 "annidamento con K oltre gli slot dello scope esterno" "annidamento non ammesso"
  # Memoria e carico.
  rc=0; HEAVY_TEST_MEM_KIB=$((7 * 1024 * 1024)) "$self" -k 1 --wait 0 -- true > "$d/out" 2>&1 || rc=$?
  expect 75 "memoria sotto riserva + K × 2,5 GiB" "MemAvailable"
  rc=0; HEAVY_TEST_LOAD=99 "$self" -k 1 --wait 0 -- true > "$d/out" 2>&1 || rc=$?
  expect 75 "carico oltre nproc" "carico"
  # Tetto a caldo, pausa, ritorno ad auto, riserva.
  wait "${bg[-1]}"
  h --limit 1; expect 0 "--limit 1"
  h --status; grep -q '^tetto corrente: 1, tetto massimo: 4$' "$d/out" || fail "--status non mostra il tetto ridotto"
  h -k 2 --wait 0 -- true; expect 75 "K oltre il tetto corrente attende ed esce con 75" "tetto corrente"
  hold 1 3 1
  h -k 1 --wait 0 -- true; expect 75 "tetto ridotto pieno" "tetto corrente 1"
  h -k 1 --wait 10 -- true; expect 0 "col tetto ridotto si parte quando il detentore finisce"
  h --limit 0; expect 0 "--limit 0"
  h -k 1 --wait 1 -- true; expect 75 "pausa" "pausa impostata dall'utente"
  h --limit auto; expect 0 "--limit auto"
  [ ! -e "$d/limit" ] || fail "--limit auto deve togliere il file del tetto"
  h -k 4 --wait 0 -- true; expect 0 "dopo --limit auto torna il tetto massimo"
  printf 'x\n' > "$d/limit"; h -k 1 --wait 0 -- true; expect 2 "file del tetto non valido" "atteso un intero"; rm -f -- "$d/limit"
  export HEAVY_TEST_MEM_KIB=$((26 * 1024 * 1024))
  h --reserve-gb 25; expect 0 "--reserve-gb 25"
  h -k 1 --wait 0 -- true; expect 75 "riserva di 25 GiB + 2,5 GiB oltre 26 GiB disponibili" "riserva 25 GiB"
  h --status; grep -q '^riserva di memoria: 25 GiB' "$d/out" || fail "--status non mostra la riserva"
  h --reserve-gb 6; expect 0 "--reserve-gb 6"
  h -k 1 --wait 0 -- true; expect 0 "riserva riportata a 6 GiB"
  ok=1
  echo "heavy selftest: ok"
  exit 0
fi

case "${1:-}" in
  --status)
    [ "$#" -eq 1 ] || die "uso: tools/heavy.sh --status"
    status; exit 0 ;;
  --limit)
    [ "$#" -eq 2 ] || die "uso: tools/heavy.sh --limit N|auto (N fra 0 e $max_n; 0 = pausa)"
    [ "$2" = auto ] || { [[ "$2" =~ ^[0-9]{1,4}$ ]] && [ "$((10#$2))" -le "$max_n" ]; } \
      || die "--limit $2 non valido: intero fra 0 e $max_n, oppure auto"
    ensure_pool
    admit_lock
    if [ "$2" = auto ]; then
      rm -f -- "$pool/limit" || die "rimozione di $pool/limit fallita"
      echo "heavy: tetto corrente = tetto massimo ($max_n)"
    else
      { printf '%s\n' "$((10#$2))" > "$pool/limit.$$" && mv -f -- "$pool/limit.$$" "$pool/limit"; } || die "scrittura di $pool/limit fallita"
      echo "heavy: tetto corrente = $((10#$2)) (massimo $max_n)"
    fi
    admit_unlock
    exit 0 ;;
  --reserve-gb)
    [ "$#" -eq 2 ] || die "uso: tools/heavy.sh --reserve-gb G (intero di GiB)"
    total_kib="$(mem_total_kib)"
    total_gib=$(( total_kib / 1024 / 1024 ))
    [[ "$2" =~ ^[0-9]{1,3}$ ]] && [ "$((10#$2))" -le "$total_gib" ] || die "--reserve-gb $2 non valido: intero fra 0 e $total_gib"
    ensure_pool
    admit_lock
    { printf '%s\n' "$((10#$2))" > "$pool/reserve-gb.$$" && mv -f -- "$pool/reserve-gb.$$" "$pool/reserve-gb"; } \
      || die "scrittura di $pool/reserve-gb fallita"
    admit_unlock
    echo "heavy: riserva di memoria = $((10#$2)) GiB"
    exit 0 ;;
esac

k=2
wait_s=480
while [ "$#" -gt 0 ]; do
  case "$1" in
    -k) [ "$#" -ge 2 ] || die "-k richiede un intero"; k="$2"; shift 2 ;;
    --wait) [ "$#" -ge 2 ] || die "--wait richiede i secondi"; wait_s="$2"; shift 2 ;;
    --) shift; break ;;
    *) die "argomento sconosciuto: $1 (uso: tools/heavy.sh [-k K] [--wait SECONDI] -- <comando…>)" ;;
  esac
done
[ "$#" -gt 0 ] || die "manca il comando dopo -- (uso: tools/heavy.sh [-k K] [--wait SECONDI] -- <comando…>)"
[[ "$k" =~ ^[1-9][0-9]{0,3}$ ]] || die "-k $k non valido: intero fra 1 e $max_n"
[ "$k" -le "$max_n" ] || die "-k $k oltre il tetto massimo di $max_n slot (70% di $cpus CPU)"
[[ "$wait_s" =~ ^[0-9]{1,6}$ ]] || die "--wait $wait_s non valido: secondi interi >= 0"
wait_s=$((10#$wait_s))

# Annidamento: lo scope esterno ha già K slot; dentro si esegue direttamente, ma non si chiede più di quanto preso.
if [ -n "${ASTRO_HEAVY_SLOTS+set}" ]; then
  [[ "$ASTRO_HEAVY_SLOTS" =~ ^[1-9][0-9]{0,3}$ ]] && [ "$ASTRO_HEAVY_SLOTS" -le "$max_n" ] \
    || die "ASTRO_HEAVY_SLOTS=$ASTRO_HEAVY_SLOTS non valido: intero fra 1 e $max_n"
  [ "$k" -le "$ASTRO_HEAVY_SLOTS" ] \
    || die "-k $k oltre gli slot dello scope esterno (ASTRO_HEAVY_SLOTS=$ASTRO_HEAVY_SLOTS): annidamento non ammesso"
  exec "$@"
fi

for var in CMAKE_BUILD_PARALLEL_LEVEL CTEST_PARALLEL_LEVEL; do
  if [ -n "${!var+set}" ]; then
    [[ "${!var}" =~ ^[1-9][0-9]{0,3}$ ]] || die "$var=${!var} non valido: intero >= 1"
    [ "${!var}" -le "$k" ] || export "$var=$k"
  else
    export "$var=$k"
  fi
done
export ASTRO_HEAVY_SLOTS="$k"
command -v systemd-run >/dev/null || die "systemd-run non trovato: lo scope con MemoryMax e CPUQuota è obbligatorio"

ensure_pool
cmd_text="$(printf '%q ' "$@")"
cmd_text="${cmd_text% }"
need_kib=0
held=()
missing=""

release_held() {
  local fd
  for fd in "${held[@]}"; do exec {fd}>&-; done
  held=()
}

# Un tentativo d'ammissione sotto il lock: o prende tutti i K slot e torna 0, o non tiene nulla e descrive in
# `missing` che cosa mancava.
try_admit() {
  local limit reserve busy mem load i fd r info
  missing=""
  admit_lock
  # Chiamata come condizione di `until`: errexit non vale qui, ogni lettura fallita esce in modo esplicito.
  limit="$(current_limit)" || exit 2
  reserve="$(reserve_gb)" || exit 2
  read_busy
  mem="$(mem_available_kib)" || exit 2
  load="$(load1)" || exit 2
  need_kib=$(( reserve * 1024 * 1024 + k * slot_kib ))
  if [ "$limit" -eq 0 ]; then
    missing="pausa impostata dall'utente (tools/heavy.sh --limit 0; riprendere con --limit auto o --limit N)"
  elif [ $(( ${#busy[@]} + k )) -gt "$limit" ]; then
    missing="slot: occupati ${#busy[@]}, richiesti $k, tetto corrente $limit (massimo $max_n)"
    [ "$k" -le "$limit" ] || missing="$missing; K=$k supera il tetto corrente $limit: si attende che l'utente lo alzi (--limit)"
  fi
  if [ "$mem" -lt "$need_kib" ]; then
    missing="${missing:+$missing; }MemAvailable $((mem / 1024)) MiB < riserva $reserve GiB + $k × 2,5 GiB = $((need_kib / 1024)) MiB"
  fi
  r=0; awk -v l="$load" -v c="$cpus" 'BEGIN { exit !(l < c) }' || r=$?
  case "$r" in
    0) ;;
    1) missing="${missing:+$missing; }carico a 1 minuto $load >= $cpus CPU" ;;
    *) die "awk fallito nel confronto del carico (uscita $r)" ;;
  esac
  if [ -z "$missing" ]; then
    for ((i = 0; i < max_n && ${#held[@]} < k; i++)); do
      exec {fd}<>"$pool/slot.$i" || die "apertura di $pool/slot.$i fallita"
      r=0; flock -n -E 75 "$fd" || r=$?
      case "$r" in
        0) held+=("$fd"); held_idx+=("$i") ;;
        75) exec {fd}>&- ;;
        *) die "flock su $pool/slot.$i fallito (uscita $r)" ;;
      esac
    done
    if [ "${#held[@]}" -lt "$k" ]; then
      missing="slot: presi ${#held[@]} su $k nonostante il conteggio, acquisizione parziale rilasciata"
      release_held; held_idx=()
    else
      info="pid=$$ k=$k start=$(date -Iseconds) cwd=$PWD cmd=$cmd_text"
      for i in "${held_idx[@]}"; do printf '%s\n' "$info" > "$pool/slot.$i" || die "scrittura di $pool/slot.$i fallita"; done
    fi
  fi
  admit_unlock
  [ -z "$missing" ]
}

held_idx=()
deadline=$((SECONDS + wait_s))
until try_admit; do
  if [ "$SECONDS" -ge "$deadline" ]; then
    echo "heavy: attesa di $wait_s s scaduta, comando non avviato. Mancava: $missing." >&2
    echo "heavy: stato del pool: $self --status. Per rilanciare lo stesso comando:" >&2
    echo "  $self -k $k --wait $wait_s -- $cmd_text" >&2
    exit 75
  fi
  sleep "$poll"
done

mem_mib=$(( memmax_mib ? memmax_mib : k * slot_kib / 1024 + margin_mib ))
unit="astro-heavy-$$-$RANDOM"
st="$pool/run.$$"
rm -f -- "$st"
# Wrapper nello scope: verifica il controller memory, esegue il comando, registra uscita e oom_kill dello scope.
inner='st=$1; shift
cg=$(sed -n "s/^0:://p" /proc/self/cgroup)
if [ -z "$cg" ]; then echo "noevents cgroup-v2-assente" > "$st"; exit 70; fi
ev=/sys/fs/cgroup$cg/memory.events
if [ ! -r "$ev" ]; then echo "noevents $ev" > "$st"; exit 70; fi
echo started > "$st"
rc=0; "$@" || rc=$?
echo "done $rc $(sed -n "s/^oom_kill //p" "$ev")" >> "$st"
exit $rc'
# Il segnale va allo scope; se systemd non lo conosce ancora (o più), al processo figlio se è vivo.
signaled=""
child=""
# shellcheck disable=SC2329 # invocata dai trap TERM e INT
on_signal() {
  signaled="$1"
  echo "heavy: segnale $1 ricevuto, inoltro a $unit.scope" >&2
  if systemctl --user kill --signal="$1" "$unit.scope"; then return 0; fi
  if [ -n "$child" ] && kill -0 "$child" 2>/dev/null; then
    echo "heavy: $unit.scope non raggiungibile da systemctl: segnale $1 al processo $child" >&2
    if ! kill -s "$1" "$child"; then echo "heavy: invio di $1 al processo $child fallito" >&2; fi
  else
    echo "heavy: il comando è già terminato, nessun segnale da inoltrare" >&2
  fi
}
trap 'on_signal TERM' TERM
trap 'on_signal INT' INT
# Un figlio in background di una shell non interattiva nasce con SIGINT e SIGQUIT ignorati: env li riporta al default
# prima del wrapper, così l'INT inoltrato arriva al comando.
systemd-run --user --scope -q --unit="$unit" -p MemoryMax="${mem_mib}M" -p MemorySwapMax=0 \
  -p CPUQuota="$((k * 100))%" -p OOMPolicy=continue -- env --default-signal=INT,QUIT bash -c "$inner" heavy-scope "$st" "$@" <&0 &
child=$!
rc=0
while :; do
  wait "$child" && { rc=0; break; } || rc=$?
  kill -0 "$child" 2>/dev/null || break
done
trap - TERM INT
release_held
if [ ! -s "$st" ]; then
  echo "heavy: lo scope non è partito (systemd-run uscito con $rc): comando non eseguito" >&2
  exit "$(( rc ? rc : 70 ))"
fi
read -r first ev_path < "$st"
if [ "$first" = noevents ]; then
  rm -f -- "$st"
  echo "heavy: $ev_path assente nello scope: controller memory non attivo, comando non eseguito" >&2
  exit 70
fi
last="$(tail -n 1 "$st")"
rm -f -- "$st"
if [[ "$last" =~ ^done\ ([0-9]+)\ ([0-9]+)$ ]]; then
  if [ "${BASH_REMATCH[2]}" -gt 0 ]; then
    echo "heavy: il comando è stato ucciso per memoria (OOM nello scope: oom_kill=${BASH_REMATCH[2]}, MemoryMax=${mem_mib} MiB per K=$k). Uscita ${BASH_REMATCH[1]}." >&2
    # Un OOM nello scope non diventa mai successo, anche se il comando ha assorbito la morte di un figlio.
    [ "${BASH_REMATCH[1]}" -ne 0 ] || exit 137
  fi
  exit "${BASH_REMATCH[1]}"
fi
if [ -n "$signaled" ]; then
  echo "heavy: comando interrotto dal segnale $signaled inoltrato allo scope (uscita $rc)" >&2
else
  echo "heavy: lo scope non ha registrato l'esito del comando (wrapper terminato, uscita $rc): esito OOM non verificabile" >&2
fi
exit "$(( rc ? rc : 70 ))"
