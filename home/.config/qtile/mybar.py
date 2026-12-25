import glob
import os
import shutil
import subprocess
import time
from math import pi

import cairocffi
import psutil
from libqtile import bar, hook, qtile, widget
from libqtile.config import Key, Screen
from libqtile.lazy import lazy

FG, DIM, BG = "#d0d0d0", "#6a6a6a", "#141414"
FONT = "JetBrainsMono Nerd Font"


def read(path):
    with open(path) as f:
        return f.read().strip()


def gpu_temp():
    for path in glob.glob("/sys/class/drm/card*/device/hwmon/hwmon*/temp1_input"):
        return f"{int(read(path)) // 1000}°C"
    if shutil.which("nvidia-smi"):
        cmd = ["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"]
        return subprocess.check_output(cmd, text=True).strip() + "°C"
    return "N/A"


def network():
    for path in glob.glob("/sys/class/net/*"):
        if os.path.basename(path) == "lo":
            continue
        if read(path + "/operstate") == "up":
            wifi = os.path.exists(path + "/wireless")
            return ("\U000f05a9" if wifi else "\U000f0200") + " Connected"
    return "\U000f05aa Offline"


def volume():
    try:
        out = subprocess.check_output(
            ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], text=True)
    except (OSError, subprocess.CalledProcessError):
        return "N/A"
    if "MUTED" in out:
        return "Mute"
    return f"{round(float(out.split()[1]) * 100)}%"


def wpctl(*args):
    def action(*_):
        subprocess.run(["wpctl", *args])
        vol.update(volume())  # tampilan langsung berubah
    return action


# ---------- info saat kursor di atas widget ----------

def cpu_info():
    load = psutil.cpu_percent(percpu=True)
    freq = psutil.cpu_freq()
    lines = [f"Core {i}: {p:.0f}%" for i, p in enumerate(load)]
    if freq:
        lines.insert(0, f"Frekuensi: {freq.current / 1000:.2f} GHz")
    return "\n".join(lines)


def ram_info():
    ram, swap = psutil.virtual_memory(), psutil.swap_memory()
    gib = 1024 ** 3
    return (f"Dipakai: {(ram.total - ram.available) / gib:.1f} / {ram.total / gib:.1f} GiB\n"
            f"Tersedia: {ram.available / gib:.1f} GiB\n"
            f"Swap: {swap.used / gib:.1f} / {swap.total / gib:.1f} GiB")


def gpu_info():
    lines = []
    if shutil.which("lspci"):
        out = subprocess.check_output(["lspci"], text=True)
        lines += [l.split(": ", 1)[1] for l in out.splitlines() if "VGA" in l]
    lines.append(f"Suhu: {gpu_temp()}")
    for path in glob.glob("/sys/class/drm/card*/device/gpu_busy_percent"):
        lines.append(f"Beban: {read(path)}%")
    return "\n".join(lines)


def tooltip(w, title, func):
    def enter(x, y):
        subprocess.Popen(["notify-send", "-r", "991", "-t", "8000", title, func()])

    def leave(x, y):
        subprocess.Popen(["dunstctl", "close", "991"])

    w.mouse_enter = enter
    w.mouse_leave = leave
    return w


# ---------- ikon layout sederhana (kotak sudut bulat) ----------

ICON_DIR = os.path.expanduser("~/.config/qtile/icons")

# nama layout: daftar kotak (x, y, lebar, tinggi) pada kanvas 64x64
SHAPES = {
    "bsp": [(8, 8, 21, 48), (35, 8, 21, 21), (35, 35, 21, 21)],
    "spiral": [(8, 8, 21, 48), (35, 8, 21, 21), (35, 35, 8, 21), (48, 35, 8, 21)],
    "monadtall": [(8, 8, 27, 48), (41, 8, 15, 13), (41, 25, 15, 14), (41, 43, 15, 13)],
    "monadwide": [(8, 8, 48, 27), (8, 41, 13, 15), (25, 41, 14, 15), (43, 41, 13, 15)],
    "columns": [(8, 8, 13, 48), (25, 8, 14, 48), (43, 8, 13, 48)],
    "max": [(8, 8, 48, 48)],
}


def make_icons():
    os.makedirs(ICON_DIR, exist_ok=True)
    for name, boxes in SHAPES.items():
        surface = cairocffi.ImageSurface(cairocffi.FORMAT_ARGB32, 64, 64)
        ctx = cairocffi.Context(surface)
        ctx.set_source_rgb(0.82, 0.82, 0.82)
        for x, y, w, h in boxes:
            r = 4
            ctx.new_sub_path()
            ctx.arc(x + w - r, y + r, r, -pi / 2, 0)
            ctx.arc(x + w - r, y + h - r, r, 0, pi / 2)
            ctx.arc(x + r, y + h - r, r, pi / 2, pi)
            ctx.arc(x + r, y + r, r, pi, 3 * pi / 2)
            ctx.close_path()
            ctx.fill()
        surface.write_to_png(os.path.join(ICON_DIR, f"layout-{name}.png"))


make_icons()


def make_power_icon():
    """Lingkaran merah dengan simbol power putih, pas di tengah."""
    surface = cairocffi.ImageSurface(cairocffi.FORMAT_ARGB32, 64, 64)
    ctx = cairocffi.Context(surface)
    ctx.set_source_rgb(0.902, 0.0, 0.149)  # #E60026
    ctx.arc(32, 32, 32, 0, 2 * pi)
    ctx.fill()
    ctx.set_source_rgb(0.95, 0.95, 0.95)
    ctx.set_line_width(6)
    ctx.set_line_cap(cairocffi.LINE_CAP_ROUND)
    ctx.arc(32, 33, 15, -pi / 2 + 0.7, 3 * pi / 2 - 0.7)
    ctx.stroke()
    ctx.move_to(32, 13)
    ctx.line_to(32, 31)
    ctx.stroke()
    path = os.path.join(ICON_DIR, "power.png")
    surface.write_to_png(path)
    return path


# ---------- widget ----------

def run(cmd):
    return {"Button1": lambda: qtile.spawn(cmd, shell=True)}


def sep():
    return widget.TextBox("|", font=FONT, fontsize=12, foreground=DIM, padding=6)


def text(cls, **kwargs):
    return cls(font=FONT, fontsize=12, foreground=FG, padding=8, **kwargs)


def app(icon, cmd):
    return widget.TextBox(icon, font=FONT, fontsize=15, foreground=FG,
                          padding=7, mouse_callbacks=run(cmd))


class PacGroupBox(widget.GroupBox):
    """GroupBox ala Pac-Man untuk workspace milik monitor ini saja.
    Workspace aktif ditandai titik putih di bawah ikonnya."""

    @property
    def groups(self):
        screen = getattr(self.bar, "screen", None)
        if screen is None:
            return []
        return [
            g for g in self.qtile.groups
            if getattr(g, "screen_affinity", None) == screen.index and g.label
        ]

    def go_to_group(self, group):
        if group is not None:
            self.bar.screen.set_group(group, warp=False)

    def next_group(self):
        gs = self.groups
        if not gs:
            return
        try:
            i = gs.index(self.bar.screen.group)
        except ValueError:
            i = -1
        self.go_to_group(gs[(i + 1) % len(gs)])

    def prev_group(self):
        gs = self.groups
        if not gs:
            return
        try:
            i = gs.index(self.bar.screen.group)
        except ValueError:
            i = 0
        self.go_to_group(gs[(i - 1) % len(gs)])

    def draw(self):
        self.drawer.clear(self.background or self.bar.background)
        offset = self.margin_x
        current = self.bar.screen.group.name if self.bar.screen.group else None
        for g in self.groups:
            bw = self.box_width([g])

            if self.group_has_urgent(g):
                text_color = self.urgent_text
            elif g.windows:
                text_color = self.active
            else:
                text_color = self.inactive

            dot_color = None
            if current == g.name:
                # workspace yang sedang tampil di monitor ini
                text_color = "#f5f5f5"
                dot_color = "#ffffff"

            self.drawbox(offset, g.label, None, text_color, width=bw)

            if dot_color:
                ctx = self.drawer.ctx
                ctx.save()
                self.drawer.set_source_rgb(dot_color)
                ctx.arc(offset + bw / 2, self.bar.size - 3.5, 1.5, 0, 2 * pi)
                ctx.fill()
                ctx.restore()

            offset += bw + self.spacing
        self.draw_at_default_position()


# nama wm_class: (ikon, perintah, warna saat aplikasinya terbuka)
APPS = {
    "xterm": ("\uf120", "xterm", "#87d787"),
    "firefox": ("\U000f0239", "firefox", "#ff8c42"),
    "thunar": ("\U000f024b", "thunar", "#5fafff"),
}

calendar_popup = None


def toggle_calendar():
    global calendar_popup
    if calendar_popup and calendar_popup.poll() is None:
        calendar_popup.terminate()
        calendar_popup = None
    else:
        script = os.path.expanduser("~/.config/qtile/kalender.py")
        calendar_popup = subprocess.Popen(["python3", script])


sink = "@DEFAULT_AUDIO_SINK@"
# tombol volume keyboard
volume_keys = [
    Key([], "XF86AudioRaiseVolume",
        lazy.function(wpctl("set-volume", "-l", "1.0", sink, "5%+"))),
    Key([], "XF86AudioLowerVolume",
        lazy.function(wpctl("set-volume", sink, "5%-"))),
    Key([], "XF86AudioMute",
        lazy.function(wpctl("set-mute", sink, "toggle"))),
    # numpad: mod + plus / minus / kali
    Key(["mod4"], "KP_Add",
        lazy.function(wpctl("set-volume", "-l", "1.0", sink, "5%+"))),
    Key(["mod4"], "KP_Subtract",
        lazy.function(wpctl("set-volume", sink, "5%-"))),
    Key(["mod4"], "KP_Multiply",
        lazy.function(wpctl("set-mute", sink, "toggle"))),
]

POWER_ICON = make_power_icon()

def rec_status():
    """Tampil '● REC mm:ss' saat merekam, kosong kalau tidak."""
    try:
        pid = int(read("/tmp/rec.pid"))
        start = int(read("/tmp/rec.start"))
    except (OSError, ValueError):
        return ""
    if not os.path.exists(f"/proc/{pid}"):
        return ""
    sec = max(0, int(time.time()) - start)
    h, rest = divmod(sec, 3600)
    m, s = divmod(rest, 60)
    clock_txt = f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
    dot = "\u25cf" if sec % 2 == 0 else " "
    return f" {dot} REC {clock_txt} "


def printer_queue():
    """Kosong kalau tidak ada antrean cetak; klik untuk membuka menu rofi."""
    try:
        out = subprocess.check_output(
            ["lpstat", "-W", "not-completed", "-o", "G1010"], text=True, timeout=3)
        n = len([l for l in out.splitlines() if l.strip()])
        if not n:
            return ""
        state = subprocess.check_output(["lpstat", "-p", "G1010"], text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return ""
    held = os.path.exists("/tmp/cetak-g1010-held")
    return f"\U000f042a {n}" + (" jeda" if held else " mati" if "disabled" in state else "")


def printer_menu():
    """Buka menu antrean rofi tepat di atas ikon printer di layar aktif."""
    script = os.path.expanduser("~/.local/bin/cetak-g1010")
    try:
        scr = qtile.current_screen
        b = scr.bottom
        printer = next(w for w in b.widgets if getattr(w, "_is_printer", False))
        cx = b.x + printer.offsetx + printer.width // 2 - scr.x
        cx = max(180, min(cx, scr.width - 180))  # menu lebarnya 340px
        qtile.spawn(f"{script} --menu {cx}")
    except Exception:
        qtile.spawn(f"{script} --menu")


def make_widgets():
    """Buat satu set widget baru; tiap bar butuh instance widget sendiri."""
    clock = text(widget.Clock, format="%a, %b %d  %H:%M",
                 mouse_callbacks={"Button1": toggle_calendar})
    cpu = text(widget.CPU, format="\U000f0ee0 {load_percent:.0f}%")
    ram = text(widget.Memory, format="\U000f035b {MemPercent:.0f}%")
    gpu = text(widget.GenPollText, func=gpu_temp, update_interval=5, fmt="\U000f050f {}")
    # scroll naik/turun = volume, klik kiri = mute
    vol = text(widget.GenPollText, func=volume, update_interval=1, fmt="\U000f057e {}",
               mouse_callbacks={
                   "Button1": wpctl("set-mute", sink, "toggle"),
                   "Button4": wpctl("set-volume", "-l", "1.0", sink, "5%+"),
                   "Button5": wpctl("set-volume", sink, "5%-"),
               })
    rec = widget.GenPollText(func=rec_status, update_interval=1, font=FONT, fontsize=12,
                             foreground="#ff5f5f", padding=0)
    printer = widget.GenPollText(
        func=printer_queue, update_interval=2, font=FONT, fontsize=12, foreground=FG,
        padding=8, mouse_callbacks={"Button1": printer_menu})
    printer._is_printer = True
    power = widget.Image(filename=POWER_ICON, margin=4, margin_x=8,
                         mouse_callbacks=run("bash ~/.config/rofi/powermenu.sh"))

    app_widgets = []
    for wm_class, (icon, cmd, color) in APPS.items():
        w = app(icon, cmd)
        w._wm_class = wm_class
        w._active_color = color
        app_widgets.append(w)

    return [
        widget.CurrentLayout(mode="icon", custom_icon_paths=[ICON_DIR], scale=0.6, padding=8),
        sep(),
        # workspace ala Pac-Man: Pac-Man (kuning) + pelet;
        # yang aktif ditandai titik putih di bawahnya (tanpa pil)
        PacGroupBox(
            font=FONT, fontsize=13, markup=True, rounded=False, disable_drag=True,
            borderwidth=0, padding_x=6, padding_y=0, margin_x=2, spacing=2,
            active="#b0b0b0",    # workspace tersembunyi yang ada isinya
            inactive="#555555",  # workspace tersembunyi yang kosong
            urgent_text="#ff5f5f", urgent_border="#ff5f5f",
            use_mouse_wheel=True,
        ),
        sep(),
        *app_widgets,
        widget.Prompt(font=FONT, fontsize=12, foreground=FG),
        widget.Spacer(),
        clock,
        widget.Spacer(),
        rec,
        printer,
        tooltip(cpu, "CPU", cpu_info),
        tooltip(ram, "RAM", ram_info),
        tooltip(gpu, "GPU", gpu_info),
        vol,
        text(widget.GenPollText, func=network, update_interval=5),
        power,
    ]


def make_screen():
    """Satu layar lengkap dengan bar dan wallpaper sendiri."""
    return Screen(
        bottom=bar.Bar(make_widgets(), 28, background=BG, margin=[0, 6, 6, 6],
                       border_width=0, border_color="#3a3a3a"),
        background="#000000",
        wallpaper=os.path.expanduser("~/Pictures/Wallpaper/wp.png"),
        wallpaper_mode="fill",
    )


def generate_screens(output_info):
    """Dipanggil Qtile: buat satu layar per monitor (termasuk saat hotplug)."""
    return [make_screen() for _ in output_info]


# ---------- warna ikon mengikuti aplikasi yang terbuka ----------

def refresh(closed=None):
    opened = set()
    for win in list(qtile.windows_map.values()):
        if win is closed or type(win).__name__ == "Internal":
            continue
        get_class = getattr(win, "get_wm_class", None)
        if get_class:
            opened.update(c.lower() for c in (get_class() or []))
    for scr in qtile.screens:
        b = getattr(scr, "bottom", None)
        if not b:
            continue
        for w in b.widgets:
            wm_class = getattr(w, "_wm_class", None)
            if not wm_class or not getattr(w, "configured", False):
                continue
            w.foreground = w._active_color if wm_class in opened else FG
            w.layout.colour = w.foreground
            w.draw()


@hook.subscribe.client_managed
def app_opened(window):
    refresh()


@hook.subscribe.client_killed
def app_closed(window):
    refresh(closed=window)


@hook.subscribe.startup_complete
def bar_ready():
    refresh()


# saat config di-reload, warnai ulang aplikasi yang sudah terbuka
try:
    qtile.call_later(1, refresh)
except Exception:
    pass


# ---------- perkecil dialog simpan/buka file (misalnya unduhan Firefox) ----------

def shrink(window):
    window.set_size_floating(820, 540)
    window.center()


@hook.subscribe.client_managed
def small_file_dialog(window):
    get_role = getattr(window, "get_wm_role", None)
    if get_role and get_role() == "GtkFileChooserDialog":
        qtile.call_later(0.2, shrink, window)


# ---------- kalender selalu di atas bar ----------

def lift_calendar(window):
    screen = qtile.current_screen
    x = screen.x + (screen.width - window.width) // 2
    # dy + dheight = batas bawah area di luar bar (margin bar sudah dihitung)
    y = screen.dy + screen.dheight - window.height - 6
    window.set_position_floating(x, y)


@hook.subscribe.client_managed
def place_calendar(window):
    if calendar_popup and window.get_pid() == calendar_popup.pid:
        # ditunda sebentar supaya tidak ditimpa posisi dari kalender.py
        qtile.call_later(0.1, lift_calendar, window)
