"""Target di build dei test selezionati da tools/mutate.sh.

Uso: python3 -S tools/mutate_targets.py <ctest-json> <ninja-targets> <build-dir>
  <ctest-json>     output di `ctest -N -R <regex> --show-only=json-v1`
  <ninja-targets>  output di `ninja -C <build-dir> -t targets all`
Stampa, uno per riga e ordinati, gli output ninja (percorsi relativi a <build-dir>) che compaiono negli argomenti dei
comandi dei test: eseguibili, librerie e oggetti prodotti da regole di compilazione o di link. Altri output (build.ninja,
comandi custom, phony) non contano.
Uscita: 0 ogni test ha almeno un target; 2 errore: JSON illeggibile, nessun test, o test senza target risolvibile
(elencati tutti, col comando).
"""
import json
import os
import re
import sys

BUILD_RULE = re.compile(r"^(C|CXX)_(COMPILER|EXECUTABLE_LINKER|STATIC_LIBRARY_LINKER|SHARED_LIBRARY_LINKER|MODULE_LIBRARY_LINKER)__")


def fail(msg):
    print(f"mutate_targets: {msg}", file=sys.stderr)
    sys.exit(2)


def build_outputs(listing):
    outputs = set()
    for line in listing.splitlines():
        path, sep, rule = line.rpartition(": ")
        if not sep:
            fail(f"riga di `ninja -t targets all` non riconosciuta: {line!r}")
        if BUILD_RULE.match(rule):
            outputs.add(path)
    return outputs


def main(argv):
    if len(argv) != 4:
        fail("uso: python3 -S tools/mutate_targets.py <ctest-json> <ninja-targets> <build-dir>")
    json_path, targets_path, build_dir = argv[1], argv[2], os.path.realpath(argv[3])
    try:
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)
        with open(targets_path, encoding="utf-8") as f:
            outputs = build_outputs(f.read())
    except (OSError, ValueError) as e:
        fail(f"lettura fallita: {e}")
    if not outputs:
        fail(f"nessun output di compilazione o link in {targets_path}")
    tests = data.get("tests")
    if not isinstance(tests, list) or not tests:
        fail("nessun test nella selezione")
    found = set()
    unresolved = []
    for test in tests:
        name = test.get("name", "?")
        command = test.get("command")
        if not isinstance(command, list) or not command:
            unresolved.append(f"{name}: comando assente")
            continue
        mine = set()
        for arg in command:
            path = os.path.realpath(arg) if os.path.isabs(arg) else None
            if path is None:
                continue
            rel = os.path.relpath(path, build_dir) if path.startswith(build_dir + os.sep) else path
            if rel in outputs:
                mine.add(rel)
        if not mine:
            unresolved.append(f"{name}: {' '.join(command)}")
        found |= mine
    if unresolved:
        print("mutate_targets: test senza target di build risolvibile (la mutazione non saprebbe cosa ricompilare):",
              file=sys.stderr)
        for line in unresolved:
            print(f"  {line}", file=sys.stderr)
        return 2
    for target in sorted(found):
        print(target)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as e:
        print(f"mutate_targets: errore inatteso: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
