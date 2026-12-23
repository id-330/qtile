#!/usr/bin/env bash
# Sinkronkan perubahan config dari sistem saat ini kembali ke repo ~/dotfiles.
# Aman dijalankan walau config sudah berupa symlink ke repo.

set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
HOME_SRC="$HOME"

sync_file() {
    local rel="$1"
    local src="$HOME_SRC/$rel"
    local dst="$REPO_DIR/home/$rel"

    if [[ ! -e "$src" && ! -L "$src" ]]; then
        echo "    skip (tidak ada): $rel"
        return 0
    fi

    if [[ -e "$dst" ]] && [[ "$(readlink -f "$src" 2>/dev/null || true)" == "$(readlink -f "$dst" 2>/dev/null || true)" ]]; then
        return 0
    fi

    mkdir -p "$(dirname "$dst")"
    cp -a "$src" "$dst"
    echo "    sync: $rel"
}

sync_dir() {
    local rel="$1"
    local src="$HOME_SRC/$rel"
    local dst="$REPO_DIR/home/$rel"

    if [[ ! -d "$src" ]]; then
        echo "    skip (tidak ada): $rel"
        return 0
    fi

    if [[ -d "$dst" ]] && [[ "$(readlink -f "$src" 2>/dev/null || true)" == "$(readlink -f "$dst" 2>/dev/null || true)" ]]; then
        return 0
    fi

    mkdir -p "$dst"
    cp -a "$src/." "$dst/"
    echo "    sync: $rel/"
}

echo "==> Sinkronisasi file dotfiles..."
for rel in .bashrc .bash_profile .bash_logout .blerc .Xresources; do
    sync_file "$rel"
done

for dir in \
    .config/qtile \
    .config/rofi \
    .config/dunst \
    .config/picom \
    .config/fastfetch \
    .config/gtk-3.0 \
    .config/gtk-4.0 \
    .config/Thunar \
    .config/Mousepad \
    .config/xfce4 \
    .config/mapeditor.org \
    .config/gthumb \
    Pictures/Wallpaper; do
    sync_dir "$dir"
done

for file in \
    .config/mimeapps.list \
    .config/QtProject.conf \
    .local/bin/cetak-g1010; do
    sync_file "$file"
done

# Bersihkan file sampah yang tidak perlu masuk repo
find "$REPO_DIR/home" -type d -name '__pycache__' -prune -exec rm -rf {} +
find "$REPO_DIR/home" -type f \( -name '*.bak' -o -name '*.bak[0-9]*' -o -name '*.pyc' \) -delete

echo "==> Refresh daftar paket..."
pacman -Qqen | grep -vx 'yay' | sort > "$REPO_DIR/packages/pacman.txt"
pacman -Qqm | grep -vxE 'yay|yay-debug|cnijfilter2-debug' | sort > "$REPO_DIR/packages/aur.txt"

echo "==> Refresh dconf..."
if command -v dconf >/dev/null 2>&1; then
    dconf dump / > "$REPO_DIR/system/dconf.ini"
fi

echo
echo "Selesai. Cek perubahan lalu commit:"
echo "  cd $REPO_DIR && git status && git add -A && git commit -m 'Update dotfiles' && git push"
