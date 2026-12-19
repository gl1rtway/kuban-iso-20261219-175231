#!/bin/bash
set -eu
export DISPLAY=:91 XDG_RUNTIME_DIR="$(mktemp -d)" QT_QPA_PLATFORM=xcb XDG_SESSION_TYPE=x11
export KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_CURRENT_DESKTOP=KDE
export QT_QUICK_BACKEND=software LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 PYTHONPATH=/src
trap 'test ! -f /tmp/compositor.log || { tail -30 /tmp/compositor.log; tail -30 /tmp/kwin.log || true; tail -90 desktop.log; qdbus6 org.kde.plasmashell /PlasmaShell || true; cp desktop.log /shots/; }' EXIT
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
export WLR_RENDERER=pixman WLR_BACKENDS=x11
/usr/local/bin/labwc > /tmp/compositor.log 2>&1 &
export WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland QT_QPA_PLATFORM=wayland
sleep 3
if ! timeout 5 wayland-info >/tmp/wayinfo; then
    tail -30 /tmp/compositor.log
    env -u WAYLAND_DISPLAY WLR_BACKENDS=headless /usr/local/bin/labwc >/tmp/compositor.log 2>&1 &
    sleep 3
    timeout 5 wayland-info >/tmp/wayinfo
fi
outer=$(xwininfo -root -tree | awk '/1024x768/ {print $1; exit}')
if [ -n "$outer" ]; then
    xdotool windowsize "$outer" 1600 900 windowfocus "$outer"
fi
sleep 1
xwininfo -root -tree | head -20
export WAYLAND_DISPLAY=wayland-0
/usr/local/bin/kwin_wayland --wayland-display wayland-0 --fullscreen yes --no-lockscreen --width 1600 --height 900 --socket plavni >/tmp/kwin.log 2>&1 &
export WAYLAND_DISPLAY=plavni
sleep 4
if ! timeout 5 wayland-info >/tmp/wayinfo; then
    tail -40 /tmp/kwin.log
    /usr/local/bin/kwin_wayland --virtual --no-lockscreen --width 1600 --height 900 --socket plavni-virtual >/tmp/kwin.log 2>&1 &
    export WAYLAND_DISPLAY=plavni-virtual
    sleep 4
    timeout 5 wayland-info >/tmp/wayinfo
fi
qdbus6 org.kde.KWin /KWin org.kde.KWin.activeOutputName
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
    if [[ "$WAYLAND_DISPLAY" == plavni ]]; then
        WAYLAND_DISPLAY=wayland-0 grim -t jpeg -q 94 /shots/"$1".jpg
    else
        timeout 12 spectacle -b -n -f -o /shots/"$1".jpg
    fi
    magick /shots/"$1".jpg -resize 1200x -quality 82 webp:- | base64 -w 3000 | sed "s/^/SHOT$1 /"
}
capture desktop
if [[ "$WAYLAND_DISPLAY" == plavni ]]; then
    xdotool mousemove 60 23 click 1
else
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.activateLauncherMenu
fi
sleep 3
capture launcher
xdotool type konsole
sleep 1
xdotool key Return
sleep 4
capture terminal
pgrep -x konsole
if grep -Ei 'os.kuban.plavni.*(TypeError|ReferenceError|is not a type|is not installed|is not defined|is not available)' desktop.log; then exit 1; fi
