import os
import re
from collections.abc import Callable

import libqtile.resources
from libqtile import bar, layout, qtile, widget
from libqtile.config import Click, Drag, Group, Key, Match, Output, Screen
from libqtile.lazy import lazy
from libqtile.utils import guess_terminal

import subprocess
from libqtile import hook

@hook.subscribe.startup_once
def autostart():
    subprocess.Popen(['/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1'])
    subprocess.Popen(['thunar', '--daemon'])
    subprocess.Popen(['picom'])

@hook.subscribe.client_managed
def center_floating(window):
    if window.floating:
       window.center()

@hook.subscribe.client_focus
def raise_floating(window):
    if window.floating:
        window.bring_to_front()

@hook.subscribe.client_name_updated
def float_google_login(window):
    """Popup login Google di Firefox: judulnya baru terisi setelah jendela muncul."""
    classes = [c.lower() for c in (window.get_wm_class() or [])]
    if "firefox" not in classes or window.floating:
        return
    pattern = r"(?i)(login|sign[ -]?in|masuk)\s*[-\u2013\u2014]\s*(akun google|google accounts?)"
    if re.match(pattern, window.name or ""):
        window.enable_floating()
        window.center()

mod = "mod4"
#terminal = guess_terminal()
terminal = "xterm"
shot = '~/Pictures/Screenshots/$(date +%F_%H-%M-%S).png'

def sh(cmd):
    """Jalankan perintah lewat bash, sehingga ~ dan $(...) bekerja."""
    return lazy.spawn(["bash", "-c", cmd])
keys = [
    # A list of available commands that can be bound to keys can be found
    # at https://docs.qtile.org/en/latest/manual/config/lazy.html
    # Switch between windows
    Key([mod], "Left", lazy.layout.left(), desc="Move focus to left"),
    Key([mod], "Right", lazy.layout.right(), desc="Move focus to right"),
    Key([mod], "Down", lazy.layout.down(), desc="Move focus down"),
    Key([mod], "Up", lazy.layout.up(), desc="Move focus up"),
    Key([mod], "space", lazy.layout.next(), desc="Move window focus to other window"),
    # Move windows between left/right columns or move up/down in current stack.
    # Moving out of range in Columns layout will create new column.
    Key([mod, "shift"], "Left", lazy.layout.shuffle_left(), desc="Move window to the left"),
    Key([mod, "shift"], "Right", lazy.layout.shuffle_right(), desc="Move window to the right"),
    Key([mod, "shift"], "Down", lazy.layout.shuffle_down(), desc="Move window down"),
    Key([mod, "shift"], "Up", lazy.layout.shuffle_up(), desc="Move window up"),
    # Grow windows. If current window is on the edge of screen and direction
    # will be to screen edge - window would shrink.
    Key([mod, "control"], "Left", lazy.layout.grow_left(), desc="Grow window to the left"),
    Key([mod, "control"], "Right", lazy.layout.grow_right(), desc="Grow window to the right"),
    Key([mod, "control"], "Down", lazy.layout.grow_down(), desc="Grow window down"),
    Key([mod, "control"], "Up", lazy.layout.grow_up(), desc="Grow window up"),
    Key([mod], "r", lazy.layout.normalize(), desc="Reset all window sizes"),
    Key([mod], "n", lazy.spawn("thunar"), desc="File manager"),
    # Toggle between split and unsplit sides of stack.
    # Split = all windows displayed
    # Unsplit = 1 window displayed, like Max layout, but still with
    # multiple stack panes
    Key([mod, "shift"], "Return", lazy.layout.toggle_split(), desc="Toggle between split and unsplit sides of stack"),
    Key([mod], "Return", lazy.spawn(terminal), desc="Launch terminal"),
    # Toggle between different layouts as defined below
    Key([mod], "Tab", lazy.next_layout(), desc="Toggle between layouts"),
    Key([mod], "q", lazy.window.kill(), desc="Kill focused window"),
    Key([mod], "f", lazy.window.toggle_fullscreen(), desc="Toggle fullscreen on the focused window"),
    #Key([mod], "t", lazy.window.toggle_floating(), desc="Toggle floating on the focused window"),
    Key([mod], "t", lazy.window.toggle_floating(), lazy.window.center(), desc="Toggle floating dan tengahkan"), 
    Key([mod, "control"], "r", lazy.reload_config(), desc="Reload the config"),
    Key([mod, "control"], "q", lazy.shutdown(), desc="Shutdown Qtile"),
    Key([mod], "s", lazy.spawncmd(), desc="Spawn a command using a prompt widget"),
    Key([mod], "d", lazy.spawn("rofi -show drun -theme ~/.config/rofi/mono.rasi"), desc="Launcher"),

    # fullscreen, simpan
    Key([], "Print", lazy.spawn(f'maim {shot}', shell=True)),
    # fullscreen setelah 5 detik
    Key([mod, "control"], "Print", lazy.spawn(f'maim -d 5 {shot}', shell=True)),    
    # pilih area, salin ke clipboard (sekitarnya redup)
    Key(["control"], "Print", lazy.spawn("python3 ~/.config/qtile/screenshot.py clip", shell=True)),
    # pilih area, simpan
    Key(["control", "shift"], "Print", lazy.spawn("python3 ~/.config/qtile/screenshot.py save", shell=True)),

    # pilih area, salin ke clipboard
    #Key(["control"], "Print", lazy.spawn('maim -s | xclip -selection clipboard -t image/png', shell=True)),
    # pilih area, simpan
    #Key(["control", "shift"], "Print", lazy.spawn(f'maim -s {shot}', shell=True)),

    # Volume lewat numpad (mod + plus/minus)

    Key([mod], "p", sh("~/.config/rofi/powermenu.sh"), desc="Power menu"),

    # rekam layar: tekan sekali untuk mulai, tekan lagi untuk berhenti
    Key([mod], "F9", sh("~/.config/qtile/record.sh area"), desc="Rekam area"),
    Key([mod], "F10", sh("~/.config/qtile/record.sh full"), desc="Rekam fullscreen"),
]

# Add key bindings to switch VTs in Wayland.
# We can't check qtile.core.name in default config as it is loaded before qtile is started
# We therefore defer the check until the key binding is run by using .when(func=...)
for vt in range(1, 8):
    keys.append(
        Key(
            ["control", "mod1"],
            f"f{vt}",
            lazy.core.change_vt(vt).when(func=lambda: qtile.core.name == "wayland"),
            desc=f"Switch to VT{vt}",
        )
    )


groups = [Group(i) for i in "12345"]

for i in groups:
    keys.extend(
        [
            # mod + group number = switch to group
            Key(
                [mod],
                i.name,
                lazy.group[i.name].toscreen(),
                desc=f"Switch to group {i.name}",
            ),
            # mod + shift + group number = switch to & move focused window to group
            Key(
                [mod, "shift"],
                i.name,
                lazy.window.togroup(i.name, switch_group=True),
                desc=f"Switch to & move focused window to group {i.name}",
            ),
            # Or, use below if you prefer not to switch to that group.
            # # mod + shift + group number = move focused window to group
            # Key([mod, "shift"], i.name, lazy.window.togroup(i.name),
            #     desc="move focused window to group {}".format(i.name)),
        ]
    )

style = dict(
    border_focus="#d4cdcd",
    border_normal="#424242",
    border_width=2,
    margin=4,
)

layouts = [
        layout.Columns(
        border_focus="#d4cdcd",         # aktif
        border_normal="#424242",        # tidak aktif
        border_focus_stack="#d4cdcd",   # aktif, kolom mode stack (unsplit)
        border_normal_stack="#424242",  # tidak aktif, kolom mode stack
        border_width=2,
	margin=4,
    ),
    layout.Bsp(fair=False, **style),
    layout.Spiral(**style),
    layout.MonadTall(**style),
    layout.MonadWide(**style),
    layout.Max(margin=4),
    # Try more layouts by unleashing below layouts.
    # layout.Stack(num_stacks=2),
    # layout.Bsp(),
    # layout.Matrix(),
    # layout.MonadTall(),
    # layout.MonadWide(),
    # layout.RatioTile(),
    # layout.Tile(),
    # layout.TreeTab(),
    # layout.VerticalTile(),
    # layout.Zoomy(),
]

widget_defaults = dict(
    font="sans",
    fontsize=12,
    padding=3,
)
extension_defaults = widget_defaults.copy()

logo = os.path.join(os.path.dirname(libqtile.resources.__file__), "logo.png")
screens = [
    Screen(
        bottom=bar.Bar(
            [
                widget.CurrentLayout(),
                widget.GroupBox(),
                widget.Prompt(),
                widget.WindowName(),
                widget.Chord(
                    chords_colors={
                        "launch": ("#ff0000", "#ffffff"),
                    },
                    name_transform=lambda name: name.upper(),
                ),
                widget.TextBox("default config", name="default"),
                widget.TextBox("Press &lt;M-r&gt; to spawn", foreground="#d75f5f"),
                # NB Systray is incompatible with Wayland, consider using StatusNotifier instead
                # widget.StatusNotifier(),
                widget.Systray(),
                widget.Clock(format="%Y-%m-%d %a %I:%M %p"),
                widget.QuickExit(),
            ],
            24,
            # border_width=[2, 0, 2, 0],  # Draw top and bottom borders
            # border_color=["ff00ff", "000000", "ff00ff", "000000"]  # Borders are magenta
        ),
        background="#000000",
        wallpaper=logo,
        wallpaper_mode="center",
        # You can uncomment this variable if you see that on X11 floating resize/moving is laggy
        # By default we handle these events delayed to already improve performance, however your system might still be struggling
        # This variable is set to None (no cap) by default, but you can set it to 60 to indicate that you limit it to 60 events per second
        # x11_drag_polling_rate = 60,
    ),
]

# Instead of screens, you can define a function here to specify which Screen
# should correspond to which Output.
fake_screens: list[Screen] | None = None

# Instead of screens or fake screens, you can define a function here that
# returns a list of Screen objects based on the list of Outputs; that way you
# can decide based on e.g. the number of screens, or which ports are plugged
# in exactly what do render in each bar for each screen.
generate_screens: Callable[[list[Output]], list[Screen]] | None = None

# Drag floating layouts.
mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []  # type: list
follow_mouse_focus = True
bring_front_click = False
floats_kept_above = True
cursor_warp = False
floating_layout = layout.Floating(
    border_focus="#d4cdcd",         # aktif
    border_normal="#424242",        # tidak aktif
    border_width=2,
    float_rules=[
        # Run the utility of `xprop` to see the wm class and name of an X client.
        *layout.Floating.default_float_rules,
        Match(wm_class="confirmreset"),  # gitk
        Match(wm_class="makebranch"),  # gitk
        Match(wm_class="maketag"),  # gitk
        Match(wm_class="ssh-askpass"),  # ssh-askpass
        Match(title="branchdialog"),  # gitk
        Match(title="pinentry"),  # GPG key password entry
        Match(wm_class=re.compile(r"(?i)file-?roller")),
        Match(title="Compress"),
        Match(title="Extract"),
        Match(title=re.compile(r"(?i)sign[ -]?in|log[ -]?in|masuk|login")),	
]
)
auto_fullscreen = True
focus_on_window_activation = "smart"
focus_previous_on_window_remove = False
reconfigure_screens = True

# How long (in seconds) to wait after a screen change event before firing the
# screen_change hook, coalescing bursts of events into a single one.
screen_change_debounce_timeout = 1

# If things like steam games want to auto-minimize themselves when losing
# focus, should we respect this or not?
auto_minimize = True

# When using the Wayland backend, this can be used to configure input devices.
wl_input_rules = None

# xcursor theme (string or None) and size (integer) for Wayland backend
wl_xcursor_theme = None
wl_xcursor_size = 24

idle_timers = []  # type: list
idle_inhibitors = []  # type: list

# XXX: Gasp! We're lying here. In fact, nobody really uses or cares about this
# string besides java UI toolkits; you can see several discussions on the
# mailing lists, GitHub issues, and other WM documentation that suggest setting
# this string if your java app doesn't work correctly. We may as well just lie
# and say that we're a working one by default.
#
# We choose LG3D to maximize irony: it is a 3D non-reparenting WM written in
# java that happens to be on java's whitelist.
wmname = "LG3D"
from mybar import screens
from mybar import volume_keys
keys.extend(volume_keys)
