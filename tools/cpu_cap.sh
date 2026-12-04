# shellcheck shell=bash
# Da includere con `source`: il PC è condiviso, build e test usano al massimo il 70% delle CPU.
# Esporta CMAKE_BUILD_PARALLEL_LEVEL (default: il tetto) e rifiuta con uscita 2 un valore non valido
# di CMAKE_BUILD_PARALLEL_LEVEL o CTEST_PARALLEL_LEVEL. ctest senza CTEST_PARALLEL_LEVEL resta seriale.
# Dentro tools/heavy.sh (ASTRO_HEAVY_SLOTS=K) lo scope ha CPUQuota = K × 100% e nproc vede la quota: il tetto è K,
# purché non superi né nproc né il 70% delle CPU installate.
if [ -n "${ASTRO_HEAVY_SLOTS+set}" ]; then
  cap=$(( $(nproc --all) * 7 / 10 ))
  cap=$(( cap > 0 ? cap : 1 ))
  cap=$(( $(nproc) < cap ? $(nproc) : cap ))
  if ! [[ "$ASTRO_HEAVY_SLOTS" =~ ^[1-9][0-9]{0,3}$ ]] || [ "$ASTRO_HEAVY_SLOTS" -gt "$cap" ]; then
    echo "ASTRO_HEAVY_SLOTS=$ASTRO_HEAVY_SLOTS non valido: intero fra 1 e $cap (min fra nproc e 70% delle CPU)" >&2
    exit 2
  fi
  cap="$ASTRO_HEAVY_SLOTS"
  cap_why="slot di tools/heavy.sh"
else
  cap=$(( $(nproc) * 7 / 10 ))
  cap=$(( cap > 0 ? cap : 1 ))
  cap_why="70% di $(nproc) CPU"
fi
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-$cap}"
for var in CMAKE_BUILD_PARALLEL_LEVEL CTEST_PARALLEL_LEVEL; do
  [ -z "${!var+set}" ] && continue
  # Al massimo 4 cifre: un numero oltre gli interi di Bash farebbe fallire il confronto numerico in silenzio.
  if ! [[ "${!var}" =~ ^[1-9][0-9]{0,3}$ ]] || [ "${!var}" -gt "$cap" ]; then
    echo "$var=${!var} non valido: intero fra 1 e $cap ($cap_why)" >&2
    exit 2
  fi
done
