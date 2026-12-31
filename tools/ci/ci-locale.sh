#!/usr/bin/env bash
# Reproduces locally the `checks` job of .github/workflows/ci.yml on a clean clone.
#
# Why: with GitHub Actions blocked, the PR CI does not run. This script runs the same
# steps, in the same order, on a clean clone of the commit to deliver (not on the
# worktree: gitignored files and local preconditions would make pass what CI would
# fail). It also runs the two browser tests that CI excludes (axe and mascot) in strict mode.
#
# Usage:  tools/ci/ci-locale.sh [<rev>]        (default: HEAD of the repo you launch it from)
# Env:  PY=<interpreter>  (default: the first python3.12..3.15 found; CI uses 3.12. Needs >=3.10:
#       the MCP bridge requires mcp>=1.28, which cannot be installed on 3.9)
#       CI_LOCALE_SENZA_BROWSER=1  skips the two browser tests (diagnosis only, not for delivering)
#
# Outcome: exit 0 only if all the steps are green and the browser tests have 0 skips.
# Known divergences from CI: Python version (reported in the summary), local gitleaks instead
# of the linux binary with checksum, no `--config-diff` step (it runs on PRs only).
set -euo pipefail

source_repo="$(git rev-parse --show-toplevel)"
rev="$(git -C "$source_repo" rev-parse "${1:-HEAD}")"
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

passo() {  # passo <name> <command...>
  local name="$1"; shift
  local t0=$SECONDS
  printf '\n=== %s\n' "$name"
  nota=""
  if "$@"; then esiti+=("PASS  $name ($((SECONDS - t0)) s)$nota")
  else esiti+=("FAIL  $name ($((SECONDS - t0)) s)$nota"); failed=1; fi
}

# From the pytest output, derive the skipped visual tests (line "tests/visual: N test saltati ..."):
# print N, or 0 if the line is absent.
saltati_visivi() {  # saltati_visivi <file with the pytest output>
  local n; n="$(sed -n 's|.*tests/visual: \([0-9][0-9]*\) test saltati.*|\1|p' "$1" | head -1)"
  echo "${n:-0}"
}

# Non-strict pytest suite: with visual tests skipped the summary says so, a bare PASS is not enough.
# One capability per process, ${CI_LOCALE_JOBS:-4} in parallel (tests/capabilities.yaml): each test file
# runs exactly once; the full output of all the processes goes to $out.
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
failed=0

git clone -q --no-local "$source_repo" "$clone"
git -C "$clone" checkout -q --detach "$rev"
git -C "$clone" config user.name "github-actions[bot]"
git -C "$clone" config user.email "github-actions[bot]@users.noreply.github.com"

"$PY" -m venv "$base/venv"
# shellcheck disable=SC1091
. "$base/venv/bin/activate"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet pyyaml pytest numpy
# pillow: imported by test_mascot_and_parity (image comparison); without it, two tests are skipped
python -m pip install --quiet pillow

cd "$clone"
command -v gitleaks >/dev/null || { echo "gitleaks non trovato: 4bj non verificherebbe nulla" >&2; exit 2; }

passo "Stato degli adapter coerente con i manifest" python tools/docs/gen-status.py --check
passo "Check deterministici bloccanti" python tools/lint/run-deterministic.py --strict \
  --solo 4au,4am,4ar,4aq,4ax,4bb,4bc,4bd,4be,4bj,4bk,4bl,4g,4ai,4aj,4bm,4c,4d,4e,4q,4at,4ak,4ah,4ap,4n,4o,4p,4ac,4y,4z,4m,4ad,4ae,4ab-bis,4aa,4u,4s.1,4f,2,4w,4x,4al
passo "Check deterministici con debito noto (sola lettura)" python tools/lint/run-deterministic.py --solo 1,3
# Advisory step: Italian identifiers and prose on the changed lines (severity from factory.config.yaml; warning = exit 0).
passo "Codice in inglese sulle righe cambiate (avviso)" python tools/lint/check_english_code.py --changed
passo "Ogni file di test ha una capability" python tools/tests/suite.py --orfani
passo "Suite pytest per capability" suite_pytest
passo "Suite del bridge MCP" bash -c 'python -m pip install --quiet -r adapters/mcp/requirements.txt \
  -r adapters/mcp/dev-requirements.txt && python -m pytest -q -p no:cacheprovider adapters/mcp/tests'

if [ "${CI_LOCALE_SENZA_BROWSER:-}" != 1 ]; then
  # node_modules is not versioned: the one of the source repo (or of the main checkout) is linked.
  nm="$source_repo/node_modules"
  [ -d "$nm" ] || nm="$(git -C "$source_repo" worktree list --porcelain | awk '/^worktree /{print $2; exit}')/node_modules"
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
  # `plancia-bundle` job of CI: needs Node 22 and the network (npm ci); without them, the outcome is "not observable" = FAIL.
  passo "Bundle della plancia = sorgente (Node 22)" python tools/lint/check-plancia-bundle.py --twice
fi

printf '\n=== RIEPILOGO rev %s  python %s  load %s\n' "${rev:0:8}" \
  "$(python -c 'import platform;print(platform.python_version())')" "$(uptime | sed 's/.*load averages*: //')"
printf '%s\n' "${esiti[@]}"
rm -rf "$base"
exit "$failed"
