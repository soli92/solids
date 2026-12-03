#!/bin/bash
# F4 — rigenera i raster di p7-esposizione/ e anteriorita-img/ dai master di B (non li modifica).
# Uso: bash design/logo/tests/f4/_build_p7.sh   (dalla radice del repo)
# Richiede: chrome-headless-shell di Playwright (CH), python3 (solo struct, per l'ICO), sips (macOS, solo controllo).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
M="$ROOT/design/logo/master/B-d1-04/rifinito"
O="$ROOT/design/logo/tests/f4/p7-esposizione"
CH="${CH:-$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell}"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT

d() { grep -o ' d="[^"]*"' "$M/$1" | head -1 | sed 's/^ d="//;s/"$//'; }
mk() { # nome W H sfondo viewBox d
  echo "<!doctype html><style>html,body{margin:0;width:$2px;height:$3px;overflow:hidden;background:$4}svg{display:block}</style><svg xmlns='http://www.w3.org/2000/svg' width='$2' height='$3' viewBox='$5'><path fill='#000' d='$6'/></svg>" > "$T/$1.html"
  extra=""; [ "$4" = "transparent" ] && extra="--default-background-color=00000000"
  "$CH" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=1 $extra --window-size="$2,$3" --screenshot="$T/$1.png" "file://$T/$1.html" 2>/dev/null
}
mk fav16 16 16 transparent "0 0 16 16" "$(d mark-small-16.svg)"
mk fav32 32 32 transparent "0 0 32 32" "$(d mark-small-32.svg)"
mk apple 180 180 '#fff' "0 0 1024 1024" "$(d appicon-1024.svg)"
mk icon192 192 192 '#fff' "0 0 1024 1024" "$(d appicon-1024.svg)"
mk icon512 512 512 '#fff' "0 0 1024 1024" "$(d appicon-1024.svg)"
# avatar: segno (scatola 246..714 x 73..836) centrato in 1600 unità -> alto circa 190 px su 400, dentro il cerchio
mk avatar 400 400 '#fff' "-320 -345.5 1600 1600" "$(d mark.svg)"
# sfondo: lockup alto 220 px al centro di 2560 x 1600
VB=$(python3 -c "s=220/1526;W=2560/s;H=1600/s;print(f'{-(W-2451)/2:.0f} {-(H-1526)/2:.0f} {W:.0f} {H:.0f}')")
mk sfondo 2560 1600 '#fff' "$VB" "$(d lockup.svg)"

python3 - "$T" "$O" <<'EOF'
import struct, sys
t, o = sys.argv[1], sys.argv[2]
imgs = [open(f"{t}/fav16.png", "rb").read(), open(f"{t}/fav32.png", "rb").read()]
off = 6 + 16 * len(imgs); ent = b""
for sz, data in zip((16, 32), imgs):
    ent += struct.pack("<BBBBHHII", sz, sz, 0, 0, 1, 32, len(data), off); off += len(data)
open(f"{o}/favicon.ico", "wb").write(struct.pack("<HHH", 0, 1, len(imgs)) + ent + b"".join(imgs))
EOF
cp "$T/apple.png" "$O/apple-touch-icon.png"; cp "$T/icon192.png" "$O/icon-192.png"; cp "$T/icon512.png" "$O/icon-512.png"
cp "$T/avatar.png" "$O/avatar-400.png"; cp "$T/sfondo.png" "$O/sfondo-2560x1600.png"
cat > "$O/favicon.svg" <<EOF
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
<!-- F4/P7: favicon di prova, tracciato di master/B-d1-04/rifinito/mark-small-16.svg. Nero su tab chiara, bianco su tab scura. -->
<style>path{fill:#000}@media (prefers-color-scheme:dark){path{fill:#fff}}</style>
<path d="$(d mark-small-16.svg)"/>
</svg>
EOF
# immagini per la ricerca di anteriorità (anteriorita-segno.md): nero su bianco, con margine
A="$ROOT/design/logo/tests/f4/anteriorita-img"; mkdir -p "$A"
mk monogramma 800 800 '#fff' "126 -47 708 1003" "$(d mark.svg)";   cp "$T/monogramma.png" "$A/"
mk wordmark 1200 600 '#fff' "-120 -60 1555 743" "$(d wordmark.svg)"; cp "$T/wordmark.png" "$A/"
mk lockup 1200 800 '#fff' "-150 -100 2751 1726" "$(d lockup.svg)";   cp "$T/lockup.png" "$A/"
echo "ok: $O, $A"
