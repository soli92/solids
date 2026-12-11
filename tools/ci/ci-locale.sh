#!/usr/bin/env bash
# Riproduce in locale il job `checks` di .github/workflows/ci.yml su un clone pulito.
#
# Perche': con GitHub Actions bloccata, la CI della PR non gira. Questo script esegue gli
# stessi passi, nello stesso ordine, su un clone pulito del commit da consegnare (non sul
# worktree: i file gitignorati e le precondizioni locali farebbero passare quello che in CI
# fallirebbe). In piu' esegue i due test browser che la CI esclude (axe e mascotte) in strict.
#
# Uso:  tools/ci/ci-locale.sh [<rev>]        (default: HEAD del repo da cui lo lanci)
# Env:  PY=<interprete>  (default: il primo python3.12..3.15 trovato; la CI usa 3.12. Serve >=3.10:
#       il bridge MCP richiede mcp>=1.28, che su 3.9 non si installa)
#       CI_LOCALE_SENZA_BROWSER=1  salta i due test browser (solo per diagnosi, non per consegnare)
#
# Esito: exit 0 solo se tutti i passi sono verdi e i test browser hanno 0 skip.
# Divergenze note dalla CI: versione di Python (riportata nel riepilogo), gitleaks locale invece
# del binario linux con checksum, nessun passo `--config-diff` (gira solo su PR).
set -euo pipefail

sorgente="$(git rev-parse --show-toplevel)"
rev="$(git -C "$sorgente" rev-parse "${1:-HEAD}")"
if [ -z "${PY:-}" ]; then
  for v in 3.12 3.13 3.14 3.15; do
    for c in "python$v" "/opt/homebrew/opt/python@$v/bin/python$v"; do
      command -v "$c" >/dev/null && { PY="$c"; break 2; }
    done
  done
fi
[ -n "${PY:-}" ] || { echo "nessun Python >=3.12 trovato: imposta PY=<interprete>" >&2; exit 2; }
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "$PY e' < 3.10: il bridge MCP non si installa" >&2; exit 2; }
base="$(mktemp -d "${TMPDIR:-/tmp}/ci-locale.XXXXXX")"
clone="$base/repo"
esiti=()

passo() {  # passo <nome> <comando...>
  local nome="$1"; shift
  local t0=$SECONDS
  printf '\n=== %s\n' "$nome"
  nota=""
  if "$@"; then esiti+=("PASS  $nome ($((SECONDS - t0)) s)$nota")
  else esiti+=("FAIL  $nome ($((SECONDS - t0)) s)$nota"); fallito=1; fi
}

# Dall'output di pytest ricava i test visivi saltati (riga «tests/visual: N test saltati ...»):
# stampa N, o 0 se la riga non c'e'.
saltati_visivi() {  # saltati_visivi <file con l'output di pytest>
  local n; n="$(sed -n 's|.*tests/visual: \([0-9][0-9]*\) test saltati.*|\1|p' "$1" | head -1)"
  echo "${n:-0}"
}

# Suite pytest non strict: con test visivi saltati il riepilogo lo dichiara, un PASS nudo non basta.
# Una capability per processo, ${CI_LOCALE_JOBS:-4} in parallelo (tests/capabilities.yaml, EP-125): ogni file
# di test gira una volta sola; l'output completo di tutti i processi va in $out.
suite_pytest() {
  local out="$base/pytest.out" rc n
  set +e
  python tools/tests/suite.py --tutte --jobs "${CI_LOCALE_JOBS:-4}" --log "$out" -- \
    --ignore=tests/visual/test_accessibility.py --ignore=tests/visual/test_mascot_and_parity.py
  rc=$?
  set -e
  n="$(saltati_visivi "$out")"
  if [ "$n" -gt 0 ]; then nota=" - tests/visual: $n saltati, copertura visiva solo dai test browser in strict"; fi
  return "$rc"
}
fallito=0

git clone -q --no-local "$sorgente" "$clone"
git -C "$clone" checkout -q --detach "$rev"
git -C "$clone" config user.name "github-actions[bot]"
git -C "$clone" config user.email "github-actions[bot]@users.noreply.github.com"

"$PY" -m venv "$base/venv"
# shellcheck disable=SC1091
. "$base/venv/bin/activate"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet pyyaml pytest numpy
# pillow: lo importa test_mascot_and_parity (confronto delle immagini); senza, due test si saltano
python -m pip install --quiet pillow

cd "$clone"
command -v gitleaks >/dev/null || { echo "gitleaks non trovato: 4bj non verificherebbe nulla" >&2; exit 2; }

passo "Stato degli adapter coerente con i manifest" python tools/docs/gen-status.py --check
passo "Check deterministici bloccanti" python tools/lint/run-deterministic.py --strict \
  --solo 4au,4am,4ar,4aq,4ax,4bb,4bc,4bd,4be,4bj,4bk,4bl,4g,4ai,4aj,4bm,4c,4d,4e,4q,4at,4ak,4ah,4ap,4n,4o,4p,4ac,4y,4z,4m,4ad,4ae,4ab-bis,4aa,4u,4s.1,4f,2,4w,4x,4al
passo "Check deterministici con debito noto (sola lettura)" python tools/lint/run-deterministic.py --solo 1,3
passo "Ogni file di test ha una capability" python tools/tests/suite.py --orfani
passo "Suite pytest per capability" suite_pytest
passo "Suite del bridge MCP" bash -c 'python -m pip install --quiet -r adapters/mcp/requirements.txt \
  -r adapters/mcp/dev-requirements.txt && python -m pytest -q -p no:cacheprovider adapters/mcp/tests'

if [ "${CI_LOCALE_SENZA_BROWSER:-}" != 1 ]; then
  # node_modules non e' versionato: si collega quello del repo sorgente (o del checkout principale).
  nm="$sorgente/node_modules"
  [ -d "$nm" ] || nm="$(git -C "$sorgente" worktree list --porcelain | awk '/^worktree /{print $2; exit}')/node_modules"
  [ -d "$nm" ] && ln -s "$nm" "$clone/node_modules"
  browser() {
    local out; out="$(FACTORY_STRICT_VISUAL=1 python -m pytest -q -p no:cacheprovider -rs \
      tests/visual/test_accessibility.py tests/visual/test_mascot_and_parity.py 2>&1)"; local rc=$?
    if [ $rc -eq 0 ]; then echo "$out" | tail -5; else echo "$out"; fi
    [ $rc -eq 0 ] && ! echo "$out" | grep -qE '[0-9]+ skipped'
  }
  passo "Test browser in strict (axe, mascotte), 0 skip" browser
fi

if [ "${CI_LOCALE_SENZA_BROWSER:-}" != 1 ]; then
  # Job `plancia-bundle` della CI: serve Node 22 e la rete (npm ci); senza, l'esito e' "non osservabile" = FAIL.
  passo "Bundle della plancia = sorgente (Node 22)" python tools/lint/check-plancia-bundle.py --twice
fi

printf '\n=== RIEPILOGO rev %s  python %s  load %s\n' "${rev:0:8}" \
  "$(python -c 'import platform;print(platform.python_version())')" "$(uptime | sed 's/.*load averages*: //')"
printf '%s\n' "${esiti[@]}"
rm -rf "$base"
exit "$fallito"
