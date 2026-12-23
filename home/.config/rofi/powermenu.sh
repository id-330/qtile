#!/bin/bash
shutdown=$'\uf011  Shutdown'
reboot=$'\uf021  Restart'
sleep_=$'\uf186  Sleep'
logout=$'\uf08b  Log out'

chosen=$(printf '%s\n' "$shutdown" "$reboot" "$sleep_" "$logout" | rofi -dmenu -i -no-custom \
    -theme ~/.config/rofi/mono.rasi \
    -theme-str 'window {width: 240px;} inputbar {enabled: false;} listview {lines: 4;}')

case "$chosen" in
    *Shutdown) systemctl poweroff ;;
    *Restart)  systemctl reboot ;;
    *Sleep)    systemctl suspend ;;
    *"Log out") qtile cmd-obj -o cmd -f shutdown ;;
esac