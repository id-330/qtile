#!/usr/bin/env python3
"""Popup kalender gaya GNOME, muncul di tengah bawah layar."""
import calendar as cal
import datetime

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]

CSS = b"""
window { background: #141414; border: 2px solid #3a3a3a; border-radius: 10px; }
label { color: #d0d0d0; font-family: Nunito; }
.hari { color: #8a8a8a; font-size: 11pt; }
.tanggal { font-size: 18pt; font-weight: bold; }
button { background: none; border: none; box-shadow: none; min-width: 24px;
         min-height: 24px; padding: 0; color: #d0d0d0; }
button:hover { background: #2a2a2a; border-radius: 12px; }
.judul { font-weight: bold; }
.nama { color: #8a8a8a; }
.luar { color: #555555; }
.kini { background: #34495e; color: #e5c890; border-radius: 16px; font-weight: bold; }
"""

today = datetime.date.today()

provider = Gtk.CssProvider()
provider.load_from_data(CSS)
Gtk.StyleContext.add_provider_for_screen(
    Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)

# POPUP: tidak ikut di-tile oleh Qtile dan posisinya bebas diatur
win = Gtk.Window(type=Gtk.WindowType.POPUP)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, border_width=14)
win.add(box)

for text, css_class in (
        (HARI[today.weekday()], "hari"),
        (f"{today.day} {BULAN[today.month - 1]} {today.year}", "tanggal")):
    label = Gtk.Label(label=text, xalign=0)
    label.get_style_context().add_class(css_class)
    box.pack_start(label, False, False, 0)

shown = [today.year, today.month]

nav = Gtk.Box(spacing=8, margin_top=10)
title = Gtk.Label()
title.get_style_context().add_class("judul")
grid = Gtk.Grid(column_homogeneous=True, row_spacing=2, column_spacing=4,
                margin_top=6)


def cell(text, css_class=None):
    # ukuran kotak = lebar tinggi sama, angka selalu pas di tengah
    label = Gtk.Label(label=str(text))
    label.set_size_request(32, 32)
    label.set_halign(Gtk.Align.CENTER)
    label.set_valign(Gtk.Align.CENTER)
    if css_class:
        label.get_style_context().add_class(css_class)
    return label


def draw_month():
    year, month = shown
    title.set_text(f"{BULAN[month - 1]} {year}")
    for child in grid.get_children():
        child.destroy()
    for col, name in enumerate(["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]):
        grid.attach(cell(name, "nama"), col, 0, 1, 1)
    weeks = cal.Calendar(firstweekday=6).monthdatescalendar(year, month)
    for row, week in enumerate(weeks, start=1):
        for col, day in enumerate(week):
            css = "luar" if day.month - month else "kini" if day == today else None
            grid.attach(cell(day.day, css), col, row, 1, 1)
    grid.show_all()


def move_month(_, step):
    index = shown[0] * 12 + shown[1] - 1 + step
    shown[0], shown[1] = index // 12, index % 12 + 1
    draw_month()


for symbol, step in (("\u2039", -1), ("\u203a", 1)):
    button = Gtk.Button(label=symbol)
    button.connect("clicked", move_month, step)
    if step < 0:
        nav.pack_start(button, False, False, 0)
        nav.pack_start(title, True, True, 0)
    else:
        nav.pack_start(button, False, False, 0)

box.pack_start(nav, False, False, 0)
box.pack_start(grid, False, False, 0)
draw_month()

win.show_all()
width, height = win.get_size()
display = Gdk.Display.get_default()
monitor = display.get_primary_monitor() or display.get_monitor(0)
area = monitor.get_geometry()
win.move(area.x + (area.width - width) // 2, area.y + area.height - height - 42)

Gtk.main()
