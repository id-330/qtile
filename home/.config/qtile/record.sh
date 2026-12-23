#!/bin/bash
# pemakaian: record.sh full | area   (jalankan lagi untuk berhenti)
PIDF=/tmp/rec.pid
DIR=~/Videos/Recordings
OUT="$DIR/$(date +%F_%H-%M-%S).mp4"

# sedang merekam -> berhenti
if [ -f "$PIDF" ] && kill -0 "$(cat $PIDF)" 2>/dev/null; then
    kill -INT "$(cat $PIDF)"
    rm -f "$PIDF"
    notify-send -t 3000 "Rekam layar" "Selesai, menyimpan video..."
    exit 0
fi

mkdir -p "$DIR"

if [ "$1" = "area" ]; then
    G=$(slop -f "%x %y %w %h") || exit 0
    read X Y W H <<< "$G"
else
    X=0; Y=0
    if command -v xdpyinfo >/dev/null 2>&1; then
        read W H <<< "$(xdpyinfo | awk '/dimensions:/{split($2,a,"x"); print a[1], a[2]}')"
    else
        read W H <<< "$(python3 -c 'import tkinter as tk; r=tk.Tk(); r.withdraw(); print(r.winfo_screenwidth(), r.winfo_screenheight())')"
    fi
fi

# lebar dan tinggi harus genap untuk H.264
W=$((W / 2 * 2)); H=$((H / 2 * 2))
[ "$W" -lt 16 ] || [ "$H" -lt 16 ] && exit 0

# audio sistem (suara yang keluar dari speaker)
MON="$(pactl get-default-sink).monitor"

setsid ffmpeg -nostdin -loglevel error \
    -f x11grab -framerate 30 -draw_mouse 1 \
    -video_size "${W}x${H}" -i "${DISPLAY:-:0}+${X},${Y}" \
    -f pulse -i "$MON" \
    -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p \
    -c:a aac -b:a 128k \
    "$OUT" &
echo $! > "$PIDF"
date +%s > /tmp/rec.start
notify-send -t 2500 "Rekam layar" "Mulai merekam (${W}x${H}). Tekan shortcut yang sama untuk berhenti."
