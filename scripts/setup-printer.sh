#!/usr/bin/env bash
# Opsional: daftarkan ulang antrean printer Canon G1010 di CUPS.
# Jalankan sebagai user biasa (script memanggil sudo): ./scripts/setup-printer.sh
# Driver: gutenprint (G1000 series). Serial USB diambil otomatis bila printer terdeteksi.

set -euo pipefail

PRINTER="${PRINTER:-G1010}"
MODEL="${MODEL:-gutenprint.5.3://bjc-G1000-series/expert}"
FALLBACK_URI="usb://Canon/G1010%20series?serial=7D794A"

if ! command -v lpadmin >/dev/null 2>&1; then
    echo "lpadmin/cups belum terpasang. Jalankan ./install.sh dulu." >&2
    exit 1
fi

URI=""
if command -v lpinfo >/dev/null 2>&1; then
    URI="$(lpinfo -v 2>/dev/null | awk '/^direct usb:/ && /Canon.*G10/ {sub(/^direct /,""); print; exit}')"
fi
if [[ -z "$URI" ]]; then
    URI="$FALLBACK_URI"
    echo "Printer tidak terdeteksi via USB; memakai URI tersimpan: $URI"
fi

echo "Daftarkan printer '$PRINTER' ($URI)..."
sudo lpadmin -p "$PRINTER" -E -v "$URI" -m "$MODEL" -D "$PRINTER" -o printer-is-shared=false
sudo cupsenable "$PRINTER" || true
sudo lpadmin -d "$PRINTER"
echo "Selesai. Cek dengan: lpstat -p $PRINTER"
