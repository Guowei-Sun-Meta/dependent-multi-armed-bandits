#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$HERE"

echo "[1/3] Rebuilding vector PDF figures from kdd/submission/data/..."
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 "$ROOT/.venv/bin/python" -I build_figures.py

echo "[2/3] Compiling main.tex via Tectonic..."
TECTONIC_BIN="${TECTONIC:-$HOME/.local/bin/tectonic}"
if ! command -v "$TECTONIC_BIN" >/dev/null 2>&1; then
  TECTONIC_BIN="tectonic"
fi
"$TECTONIC_BIN" -X compile --keep-logs main.tex

echo "[3/3] Auditing main.log for KDD 2027 8-page main-text limit and reference cleanliness..."
grep "MAIN-TEXT-ENDS-ON-PAGE" main.log
if grep -E "LaTeX Warning: (Reference|Citation).*undefined" main.log; then
  echo "ERROR: Undefined references or citations found!" >&2
  exit 1
fi
echo "Overfull hbox count:"
grep -c "Overfull \\\\hbox" main.log || true
"$ROOT/.venv/bin/python" -I -c "import pypdfium2 as p; d = p.PdfDocument('main.pdf'); print(f'Success: main.pdf built cleanly ({len(d)} total pages).')"
