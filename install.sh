#!/usr/bin/env bash
# Restore dotfiles Qtile + paket + service di Arch Linux.
# Jalankan sebagai user biasa (BUKAN root): ./install.sh
# Opsi:
#   --links-only   hanya pasang symlink dotfiles + dconf (tanpa pacman/service)
#   -h, --help     tampilkan bantuan

set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
MODE="full"

case "${1:-}" in
    --links-only) MODE="links" ;;
    -h|--help)
        sed -n '2,9p' "$0"
        exit 0
        ;;
    "") ;;
    *)
        echo "Opsi tidak dikenal: $1 (pakai --links-only atau --help)" >&2
        exit 1
        ;;
esac

if [[ "$(id -u)" -eq 0 ]]; then
    echo "Jalankan sebagai user biasa, bukan root/sudo. Script akan memanggil sudo sendiri." >&2
    exit 1
fi

if [[ "$MODE" == "full" ]]; then
    if ! command -v pacman >/dev/null 2>&1; then
        echo "pacman tidak ditemukan. Script ini untuk Arch Linux." >&2
        exit 1
    fi
    if ! command -v sudo >/dev/null 2>&1; then
        echo "sudo belum terpasang. Install sudo dulu atau jalankan dengan opsi --links-only." >&2
        exit 1
    fi

    echo "==> Upgrade sistem dan install paket resmi..."
    mapfile -t OFFICIAL < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/pacman.txt" "$REPO_DIR/packages/extra-deps.txt" | sed 's/^[^:]*://')
    sudo pacman -Syu --needed --noconfirm "${OFFICIAL[@]}"

    echo "==> Menyiapkan AUR helper (yay)..."
    if ! command -v yay >/dev/null 2>&1; then
        tmp="$(mktemp -d)"
        git clone https://aur.archlinux.org/yay.git "$tmp/yay"
        (cd "$tmp/yay" && makepkg -si --noconfirm)
        rm -rf "$tmp"
    fi

    echo "==> Install paket AUR..."
    mapfile -t AUR < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/aur.txt" || true)
    if ((${#AUR[@]})); then
        yay -S --needed --noconfirm "${AUR[@]}"
    fi

    echo "==> Install ble.sh (bash autocomplete) -> ~/.local/share/blesh..."
    if [[ ! -f "$HOME/.local/share/blesh/ble.sh" ]]; then
        tmp="$(mktemp -d)"
        git clone --recursive --depth 1 --shallow-submodules \
            https://github.com/akinomyoga/ble.sh.git "$tmp/ble.sh"
        make -C "$tmp/ble.sh" install PREFIX="$HOME/.local"
        rm -rf "$tmp"
    else
        echo "    ble.sh sudah ada, dilewati."
    fi

    echo "==> Enable service sistem..."
    sudo systemctl set-default graphical.target || true
    while IFS= read -r unit; do
        [[ -z "$unit" || "$unit" == \#* ]] && continue
        if sudo systemctl enable "$unit" >/dev/null 2>&1; then
            echo "    enabled: $unit"
        else
            echo "    PERINGATAN: gagal enable $unit" >&2
        fi
    done < "$REPO_DIR/packages/services.txt"

    echo "==> Enable service user (pipewire/wireplumber)..."
    mapfile -t USER_UNITS < <(grep -vE '^\s*(#|$)' "$REPO_DIR/packages/user-services.txt")
    if systemctl --user enable --now "${USER_UNITS[@]}" >/dev/null 2>&1; then
        echo "    service user enabled."
    else
        echo "    PERINGATAN: systemctl --user gagal (mungkin belum ada session DBus)." >&2
        echo "    Setelah login/reboot jalankan: systemctl --user enable --now ${USER_UNITS[*]}" >&2
    fi
fi

echo "==> Membuat direktori output..."
mkdir -p "$HOME/.config" "$HOME/.local/bin" "$HOME/.local/share" \
         "$HOME/Pictures/Screenshots" "$HOME/Videos/Recordings"

BACKUP_DIR="$HOME/.dotfiles-backup-$(date +%Y%m%d-%H%M%S)"
BACKUP_MADE=0

link_path() {
    local rel="$1"
    local src="$REPO_DIR/home/$rel"
    local dst="$HOME/$rel"

    if [[ ! -e "$src" && ! -L "$src" ]]; then
        echo "    skip (tidak ada di repo): $rel"
        return 0
    fi

    mkdir -p "$(dirname "$dst")"

    if [[ -L "$dst" && "$(readlink -f "$dst" 2>/dev/null || true)" == "$(readlink -f "$src" 2>/dev/null || true)" ]]; then
        return 0
    fi

    if [[ -e "$dst" || -L "$dst" ]]; then
        mkdir -p "$BACKUP_DIR/$(dirname "$rel")"
        mv "$dst" "$BACKUP_DIR/$rel"
        echo "    backup: ~/$rel -> $BACKUP_DIR/$rel"
        BACKUP_MADE=1
    fi

    ln -s "$src" "$dst"
    echo "    link:   ~/$rel -> $src"
}

echo "==> Memasang symlink dotfiles..."
for rel in .bashrc .bash_profile .bash_logout .blerc .Xresources; do
    link_path "$rel"
done

# Semua item yang dilacak di home/.config (file maupun direktori)
shopt -s nullglob dotglob
for item in "$REPO_DIR"/home/.config/*; do
    name="$(basename "$item")"
    link_path ".config/$name"
done
shopt -u nullglob dotglob

link_path ".local/bin/cetak-g1010"
link_path "Pictures/Wallpaper"

if [[ -f "$REPO_DIR/system/dconf.ini" ]] && command -v dconf >/dev/null 2>&1; then
    echo "==> Memuat setting dconf (GTK/theme dark)..."
    dconf load / < "$REPO_DIR/system/dconf.ini" || \
        echo "    PERINGATAN: dconf load gagal, lanjutkan." >&2
fi

echo
echo "Selesai."
if [[ "$BACKUP_MADE" -eq 1 ]]; then
    echo "File lama yang tertimpa disimpan di: $BACKUP_DIR"
fi
echo "Silakan logout lalu login lagi (atau reboot) agar Qtile/ly membaca config baru."
echo "Untuk printer Canon G1010: lihat README bagian 'Printer G1010'."
