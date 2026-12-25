# Dotfiles Qtile — Arch Linux

Backup konfigurasi Qtile (X11) + bash + terminal + screenshot/record screen + seluruh dependensi yang dipakai di mesin ini. Tujuannya: setelah install ulang Arch dari nol, cukup clone repo ini lalu jalankan `./install.sh` dan settingan kembali seperti semula.

## Persyaratan

- Arch Linux dasar sudah terpasang dan bisa boot (bootloader, partisi, user, password, jaringan sudah beres).
- User biasa yang punya akses `sudo`.
- Koneksi internet.
- Repo ini **tidak** mengurus partisi, bootloader, `/etc/fstab`, atau pembuatan user.

## Restore dari nol

```bash
sudo pacman -Syu --needed git
git clone <URL-REPO-ANDA> ~/dotfiles
cd ~/dotfiles
./install.sh
```

Setelah selesai, logout lalu login lagi (atau reboot). Login lewat **ly**, pilih/otomatis masuk sesi **Qtile**. Layar hitam dengan bar bawah bertema monokrom adalah tampilan normal Qtile.

Yang dilakukan `install.sh`:

1. `pacman -Syu --needed` semua paket resmi di `packages/pacman.txt` + `packages/extra-deps.txt`.
2. Install `yay` kalau belum ada, lalu install paket AUR di `packages/aur.txt` (`cnijfilter2`, `papirus-folders`).
3. Clone dan build **ble.sh** ke `~/.local/share/blesh` (dipakai `.bashrc` untuk autocomplete bash).
4. Enable service sistem: NetworkManager, bluetooth, cronie, cups, ly@tty1, systemd-timesyncd.
5. Enable service user PipeWire/WirePlumber.
6. Membuat symlink dotfiles dari `home/` ke `$HOME` (file lama yang bentrok dipindah ke `~/.dotfiles-backup-<waktu>/`).
7. Memuat setting dconf (tema dark GTK, dll).
8. Membuat folder output `~/Pictures/Screenshots` dan `~/Videos/Recordings`.

Opsi lain:

```bash
./install.sh --links-only   # hanya pasang symlink + dconf, tanpa pacman/service
./install.sh --help
```

## Isi repo

| Path | Isi |
|---|---|
| `home/.config/qtile/` | `config.py` (keybinding, autostart, layout, workspace per monitor), `mybar.py` (bar, widget, volume, printer, REC), `display_setup.py` (DVI primary kiri + HDMI kanan), `kalender.py`, `screenshot.py`, `record.sh`, ikon layout |
| `home/.config/rofi/` | launcher `mono.rasi` + `powermenu.sh` |
| `home/.config/dunst/` | notifikasi |
| `home/.config/picom/` | compositor (sudut membulat, vsync) |
| `home/.config/fastfetch/` | `config.jsonc` + logo Arch |
| `home/.config/gtk-3.0/`, `gtk-4.0/`, `mimeapps.list` | tema adw-gtk3-dark, Papirus-Dark, CSS kustom, asosiasi file |
| `home/.config/Thunar/`, `xfce4/`, `Mousepad/`, `gthumb/`, `mapeditor.org/`, `QtProject.conf` | setting aplikasi pendukung |
| `home/.bashrc`, `.bash_profile`, `.blerc`, `.Xresources` | bash + git prompt + ble.sh + konfigurasi xterm |
| `home/.local/bin/cetak-g1010` | script dialog cetak printer Canon G1010 |
| `home/Pictures/Wallpaper/` | wallpaper Qtile (dipakai `mybar.py`) |
| `packages/` | daftar paket resmi, AUR, dependensi tambahan, service |
| `system/dconf.ini` | dump dconf |
| `scripts/setup-printer.sh` | helper opsional daftarkan ulang printer G1010 |
| `install.sh` | installer restore |
| `backup.sh` | sinkronkan perubahan config terbaru dari `$HOME` ke repo |

## Dual monitor

- **Monitor utama (DVI-D-0, primary, kiri):** 6 workspace, `Super + 1..6`.
- **Monitor kedua (HDMI-A-0, kanan):** 4 workspace, `Super + 1..4` saat fokus/aktif di monitor itu.
- Tiap monitor punya set workspace sendiri (`screen_affinity`), jadi pindah workspace di satu monitor tidak mengubah workspace monitor lain.
- `display_setup.py` otomatis mengatur DVI sebagai primary di `(0,0)` dan HDMI di sebelah kanannya memakai XRandR lewat `xcffib` (tidak perlu paket `xorg-xrandr`). Kalau bukan pasangan DVI+HDMI, script tidak mengubah tata letak.

## Keybinding Qtile (Mod = Super/Windows)

| Tombol | Fungsi |
|---|---|
| `Super + Return` | buka xterm |
| `Super + N` | buka Thunar |
| `Super + D` | rofi launcher |
| `Super + P` | power menu (shutdown/restart/sleep/logout) |
| `Super + Q` | tutup jendela |
| `Super + F` | fullscreen |
| `Super + T` | toggle floating + center |
| `Super + Shift + Return` | toggle split stack |
| `Super + Ctrl + R` | reload config Qtile |
| `Super + Ctrl + Q` | shutdown Qtile |
| `Super + Tab` | ganti layout |
| `Super + 1..6` | ganti workspace di monitor utama (DVI); di monitor kedua (HDMI) berlaku `Super + 1..4` |
| `Super + Shift + 1..6` | kirim jendela aktif ke workspace monitor yang sedang aktif (DVI 1..6, HDMI 1..4) |
| `Super + Shift + kiri/kanan` | pindahkan jendela aktif (tiled/floating) ke monitor sebelah |
| `Super + panah` | pindah fokus; `Super + Shift + atas/bawah` geser jendela dalam layout; `Super + Ctrl + panah` resize |
| `Print` | screenshot fullscreen, simpan ke `~/Pictures/Screenshots` |
| `Super + Ctrl + Print` | screenshot fullscreen setelah delay 5 detik |
| `Ctrl + Print` | pilih area screenshot, salin ke clipboard |
| `Ctrl + Shift + Print` | pilih area screenshot, simpan ke `~/Pictures/Screenshots` |
| `Super + F9` | mulai/berhenti rekam area layar (tersimpan di `~/Videos/Recordings`) |
| `Super + F10` | mulai/berhenti rekam fullscreen |
| `XF86Audio*` / `Super + KP_Add`, `KP_Subtract`, `KP_Multiply` | volume naik/turun/mute via WirePlumber |
| Klik kiri jam | popup kalender |
| Klik kiri ikon printer | menu antrean `cetak-g1010` |
| Hover widget CPU/RAM/GPU | tooltip detail via notifikasi |

Saat merekam, bar menampilkan indikator `● REC mm:ss`. Rekam memakai audio monitor speaker (`pactl get-default-sink`), jadi pastikan PipeWire/PulseAudio jalan.

## Printer Canon G1010

Paket driver (`gutenprint`, `cups`, `cnijfilter2`) dan script `~/.local/bin/cetak-g1010` ikut di-backup, tetapi antrean printer CUPS disimpan di `/etc/cups` milik root sehingga tidak bisa disalin otomatis. Setelah restore, daftarkan ulang dengan:

```bash
./scripts/setup-printer.sh
```

Script memakai driver Gutenprint G1000 series dan URI USB printer. Kalau serial USB berbeda, edit `FALLBACK_URI` di script atau daftarkan lewat CUPS web (`http://localhost:631`). Ikon printer di bar Qtile akan muncul saat ada antrean cetak.

## Yang sengaja tidak di-backup

- Profil Firefox (`~/.config/mozilla`, ~263 MB) berisi cookie/login/data pribadi.
- State aplikasi/riwayat: `~/.bash_history`, `~/.local/share/blesh` (di-install ulang oleh installer), `~/.config/ai.opencode.desktop`, `opencode`, `go`, `pulse/cookie`, `~/.gnupg`.
- File `.bak*` lama dan `__pycache__`.
- Gambar screenshot/recording yang sudah ada dan data pribadi lain (`Documents`, `Downloads`, `Decomp`, `PS1`, `Applications/DuckStation.AppImage`).
- Paket debug (`yay-debug`, `cnijfilter2-debug`) tidak diikutkan karena hanya simbol debug.
- File sistem root lain (`/etc/fstab`, `/etc/ly/config.ini` yang masih default, konfigurasi bootloader).

## Update backup di kemudian hari

Repo ini memakai symlink, jadi perubahan pada file yang sudah di-link langsung masuk ke repo. Kalau ada config baru atau file yang belum di-link, jalankan:

```bash
cd ~/dotfiles
./backup.sh
git add -A
git commit -m "Update dotfiles"
git push
```

## Publish ke GitHub (pertama kali)

Buat repository kosong di GitHub (tanpa README/license), lalu:

```bash
cd ~/dotfiles
git branch -M main
git remote add origin git@github.com:<USERNAME>/<NAMA-REPO>.git
git push -u origin main
```

Gunakan URL HTTPS (`https://github.com/<USERNAME>/<NAMA-REPO>.git`) bila belum mengatur SSH key.

## Catatan mesin

Daftar paket diambil dari mesin ini, jadi mencakup paket spesifik hardware: `linux-zen` + `linux-lts`, `intel-ucode`, driver Intel/AMD/Nouveau, `vpl-gpu-rt`, `cnijfilter2`, `gutenprint`. Kalau restore ke hardware berbeda, sesuaikan daftar paket sebelum menjalankan installer. `mybar.py` sudah memakai `expanduser` untuk wallpaper, jadi aman jika username/home berbeda (kecuali aksi Thunar `Print to G1010` yang masih menunjuk `/home/ree/.local/bin/cetak-g1010`, sesuaikan bila username baru berbeda).
