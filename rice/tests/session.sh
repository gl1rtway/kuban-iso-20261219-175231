#!/bin/bash
set -eu
export DISPLAY=:91 XDG_RUNTIME_DIR="$(mktemp -d)" QT_QPA_PLATFORM=xcb XDG_SESSION_TYPE=x11
export KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_CURRENT_DESKTOP=KDE
export QT_QUICK_BACKEND=software LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 PYTHONPATH=/src
trap 'test ! -f /tmp/compositor.log || { tail -50 /tmp/compositor.log; tail -15 /tmp/backup.log || true; tail -90 desktop.log; qdbus6 org.kde.plasmashell /PlasmaShell || true; cp desktop.log /shots/; }' EXIT
Xvfb :91 -screen 0 1600x900x24 -ac -nolisten tcp >/tmp/xlog 2>&1 &
sleep 1
export LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1 QT_LOGGING_TO_CONSOLE=1 QT_NO_XDG_DESKTOP_PORTAL=1
dbus-update-activation-environment DISPLAY XDG_RUNTIME_DIR XDG_SESSION_TYPE XDG_CURRENT_DESKTOP KDE_FULL_SESSION KDE_SESSION_VERSION LANG LC_ALL QT_QPA_PLATFORM QT_QUICK_BACKEND
python /src/tests/check.py
pacman -Q plasma-workspace plasma-desktop
ls /usr/share/icons/
kbuildsycoca6 --noincremental > /tmp/cache.log 2>&1
python - <<'PY'
import installer as i
data=i.resources()
for rel,d in data.items(): i.atomic(i.DATA/rel,d)
i.settings()
PY
python -I /src/ui/apps.py | python -c "import sys,json; a=json.load(sys.stdin);print(len(a),'apps');assert len(a)>1"
fastfetch -c ~/.local/share/fastfetch/plavni.jsonc >/dev/null
touch desktop.log
KWIN_COMPOSE=Q /usr/local/bin/kwin_wayland --no-lockscreen --no-global-shortcuts --width 1600 --height 900 --socket plavni-test >/tmp/compositor.log 2>&1 &
export WAYLAND_DISPLAY=plavni-test XDG_SESSION_TYPE=wayland QT_QPA_PLATFORM=wayland
for n in {1..50}; do
    test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" && break
    sleep 0.2
done
sleep 3
if ! timeout 5 wayland-info >/tmp/wayinfo; then
    tail -50 /tmp/compositor.log
    env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 QT_QPA_PLATFORM=xcb WLR_BACKENDS=x11 WLR_RENDERER=pixman labwc >/tmp/backup.log 2>&1 &
    export WAYLAND_DISPLAY=wayland-0
    sleep 3
    timeout 5 wayland-info >/tmp/wayinfo
fi
head -5 /tmp/wayinfo
xwininfo -root -tree | head -20
dbus-update-activation-environment WAYLAND_DISPLAY XDG_SESSION_TYPE QT_QPA_PLATFORM
sleep 2
xdotool search --onlyvisible --name . getwindowname %@ || true
export DEBUGINFOD_URLS=""
plasmashell --no-respawn >desktop.log 2>&1 &
shellpid=$!
sleep 5
if ! kill -0 $shellpid; then
    timeout 20 gdb -nx -batch -ex run -ex bt --args plasmashell --no-respawn >>desktop.log 2>&1 || true
    exit 1
fi
python -u - <<'PY'
import installer as i, time
i.ready()
time.sleep(4)
print(i.layout())
time.sleep(6)
print(i.evaluate('panels().forEach(p=>print(p.id, p.location, p.lengthMode, p.widgets().map(a=>a.type)))'))
PY
capture() {
    magick import -window root -quality 92 /shots/"$1".jpg
    magick /shots/"$1".jpg -resize 1200x -quality 82 webp:- | base64 -w 3000 | sed "s/^/SHOT$1 /"
}
capture desktop
xdotool mousemove 60 23 click 1
sleep 3
capture launcher
xdotool type konsole
sleep 1
xdotool key Return
sleep 4
capture terminal
pgrep -x konsole
if grep -Ei 'os.kuban.plavni.*(TypeError|ReferenceError|is not a type|is not installed|is not defined|is not available)' desktop.log; then exit 1; fi
