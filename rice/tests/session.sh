#!/bin/bash
set -eu
export DISPLAY=:91 XDG_RUNTIME_DIR="$(mktemp -d)" QT_QPA_PLATFORM=xcb XDG_SESSION_TYPE=x11
export XDG_MENU_PREFIX=plasma- KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_CURRENT_DESKTOP=KDE
export QT_QUICK_BACKEND=software LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8 PYTHONPATH=/src
trap 'test ! -f /tmp/kwin.log || { tail -70 /tmp/kwin.log || true; tail -90 desktop.log; cp desktop.log /shots/; }' EXIT
Xvfb :91 -screen 0 1600x900x24 -ac -nolisten tcp >/tmp/xlog 2>&1 &
sleep 1
export LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1 QT_LOGGING_TO_CONSOLE=1 QT_NO_XDG_DESKTOP_PORTAL=1
dbus-update-activation-environment XDG_MENU_PREFIX DISPLAY XDG_RUNTIME_DIR XDG_SESSION_TYPE XDG_CURRENT_DESKTOP KDE_FULL_SESSION KDE_SESSION_VERSION LANG LC_ALL QT_QPA_PLATFORM QT_QUICK_BACKEND
python /src/tests/check.py
pacman -Q plasma-workspace plasma-desktop opencode plasma-pa powerdevil
opencode --help > /tmp/agent-usage 2>&1
grep -Ei 'prompt|message|opencode mini|opencode run' /tmp/agent-usage | head -12 || true
opencode mini --help 2>&1 | grep -Ei 'prompt|message' | head -8 || true
ls /usr/share/icons/
PYTHONPATH=/src:/src/tests python -c 'import widgets; widgets.fixtures()'
ls -l /etc/xdg/menus
kbuildsycoca6 --noincremental > /tmp/cache.log 2>&1
head -15 /tmp/cache.log
python - <<'PY'
import installer as i
data=i.resources()
import sys
sys.path.insert(0,'/src/tests')
import widgets
widgets.instrument(data)
# Model the upgrade from a version that didn't ship a KWin plugin.
for rel in i.plugin_files(): data.pop(rel)
snap=i.snapshot(data)
i.atomic(i.ACTIVE,snap.name,0o600)
for rel,d in data.items(): i.atomic(i.DATA/rel,d)
i.settings()
assert 'ghostty' in i.DEPS
assert i.run('kreadconfig6','--file','kdeglobals','--group','General','--key','TerminalApplication')=='ghostty'
assert i.run('kreadconfig6','--file','kdeglobals','--group','General','--key','TerminalService')==i.GHOST_ID+'.desktop'
print(i.run('pacman','-Q','ghostty'))
print(i.run('ghostty','+validate-config'))

i.run('kwriteconfig6','--file',str(i.CONF/'kwinrc'),'--group','Plugins','--key',i.PLUGIN+'Enabled','--delete')
PY
fastfetch -c ~/.local/share/fastfetch/plavni.jsonc >/dev/null
touch desktop.log
unset DISPLAY
/usr/local/bin/kwin_wayland --virtual --no-lockscreen --width 1600 --height 900 --socket plavni-virtual >/tmp/kwin.log 2>&1 &
export WAYLAND_DISPLAY=plavni-virtual XDG_SESSION_TYPE=wayland QT_QPA_PLATFORM=wayland
sleep 4
timeout 5 wayland-info >/tmp/wayinfo
qdbus6 org.kde.KWin /KWin org.kde.KWin.activeOutputName
dbus-update-activation-environment WAYLAND_DISPLAY XDG_SESSION_TYPE QT_QPA_PLATFORM
sleep 2

plasmashell --no-respawn > desktop.log 2>&1 &
shellpid=$!
sleep 5
kill -0 "$shellpid"
python -u - <<'PY'
import installer as i, time
i.ready()
time.sleep(4)
print(i.layout())
time.sleep(6)
def check_modes():
    current=i.panel_modes()
    print(current)
    assert current["upper"]=="none" and current["lower"]=="dodgewindows"
check_modes()
i.panel_modes("autohide","none")
i.update_dock()
check_modes()
time.sleep(2)
def pins(new=None):
    body="""const t=dock.widgets().find(w=>w.type==='org.kde.plasma.icontasks')
    t.currentConfigGroup=['General']
    @SET@
    print(JSON.stringify(t.readConfig("launchers",[])))
    return"""
    import json
    reply=i.evaluate(i.read('dock.js').replace('@UPDATE@',body.replace('@SET@','' if new is None else 't.writeConfig("launchers",'+json.dumps(new)+')')))
    print('Dock launchers',reply)
    arr=json.loads(reply)
    return arr if isinstance(arr,list) else arr.split(',')
initial=pins()
ghost="applications:com.mitchellh.ghostty.desktop"
assert ghost in initial
pins(["applications:org.kde.konsole.desktop" if p==ghost else p for p in initial])
i.update_terminal()
assert pins()==initial
i.update_terminal()
assert pins()==initial
print(i.evaluate('panels().forEach(p=>print(JSON.stringify([p.id, p.location, p.lengthMode, p.widgets().map(a=>a.type)])))'))
PY
capture() {
    timeout 15 spectacle -b -n -f -o /shots/"$1".jpg
    magick /shots/"$1".jpg -resize 1200x -quality 82 webp:- | base64 -w 3000 | sed "s/^/SHOT$1 /"
}
capture desktop
# Activate the actual plasmoid using a shortcut only in the disposable test session.
widget=$(python - <<'PY'
import installer as i
print(i.evaluate("""panels().forEach(p=>p.widgets().forEach(w=>{
    if(w.type==="os.kuban.plavni.track") {w.globalShortcut="Meta+Shift+F10";print(w.id)}
}))"""))
PY
)
sleep 1
toggle_calendar() {
    qdbus6 org.kde.kglobalaccel /component/plasmashell org.kde.kglobalaccel.Component.invokeShortcut "activate widget $widget"
}
toggle_calendar
sleep 3
capture calendar
toggle_calendar
sleep 1
toggle_calendar
sleep 2
capture partial
toggle_calendar
sleep 1
toggle_calendar
sleep 2
capture power
grep -F 'Plavni power recorder lock sleep logout1 reboot1 off1' desktop.log
toggle_calendar
sleep 1
toggle_menu() {
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.activateLauncherMenu
}
toggle_menu
sleep 3
capture launcher
toggle_menu
sleep 1
ghostty +show-config > /tmp/terminal.conf
grep -Fx 'font-family = JetBrains Mono' /tmp/terminal.conf
grep -Fxi 'background = #0b191e' /tmp/terminal.conf
grep -Fxi 'foreground = #fff1db' /tmp/terminal.conf
grep -Fxi 'cursor-color = #ff946d' /tmp/terminal.conf
export GSK_RENDERER=gl GDK_BACKEND=wayland
dbus-update-activation-environment GSK_RENDERER GDK_BACKEND
# No user systemd in dbus-run-session. Start the packaged service's command
# here before launching entries through the Plavni menu.
cat /usr/share/dbus-1/services/com.mitchellh.ghostty.service
grep '^ExecStart=' /usr/lib/systemd/user/app-com.mitchellh.ghostty.service || true
grep -E '^(Exec|DBusActivatable)=' /usr/share/applications/com.mitchellh.ghostty.desktop
ghostty --gtk-single-instance=true --initial-window=false &
sleep 2
for kind in gui tty; do
    toggle_menu
    for attempt in {1..24}; do
        if test -e "$HOME/launched-$kind"; then break; fi
        sleep 0.5
    done
    test -e "$HOME/launched-$kind"
    echo "Verified menu launch: $kind"
    sleep 1
done
toggle_menu
sleep 4
capture terminal
grep 'Plavni selection' desktop.log
pgrep -x ghostty
source /src/tests/dock.sh
# Confirm that normal GUI processes actually create windows under KWin.
for app in kate dolphin; do
    toggle_menu
    sleep 5
    cat > "$HOME/check-$app.js" <<JS
const found = workspace.windowList().some(w => w.normalWindow && String(w.resourceClass).toLowerCase().includes("$app"))
print("Plavni-window-$app-" + found)
JS
    id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$HOME/check-$app.js" "check-$app")
    qdbus6 org.kde.KWin /Scripting/Script"$id" org.kde.kwin.Script.run
    sleep 1
    grep "Plavni-window-$app-true" /tmp/kwin.log
done
# A blank virtual output and a launcher which never opened must fail the job.
python - <<'PY'
import subprocess
def shot(name):
    return subprocess.check_output(["magick","/shots/"+name+".jpg","-resize","120x68!","-depth","8","rgb:-"])
a=shot("desktop")
assert len(set(a))>80
for name in ("calendar","launcher","terminal"):
    assert sum(abs(c-d)>32 for c,d in zip(a,shot(name)))>350
PY
if grep -Ei 'os.kuban.plavni.*(TypeError|ReferenceError|is not a type|is not installed|is not defined|is not available)' desktop.log; then exit 1; fi

# Real plasmashell, no systemd --user. Upgrade the instrumented widgets back
# to production files, keeping the current desktop alive until next login.
python /src/installer.py --update-widgets > /tmp/widget-update.log
cat /tmp/widget-update.log
grep -F 'Автоперезапуск Plasma недоступен' /tmp/widget-update.log
kill -0 "$shellpid"
python - <<'PY'
import installer as i
i.ready()
for path in [i.TRACK_UI,i.LAUNCHER_UI]:
    assert (i.DATA/path).read_text()==i.resources()[path]
print("PASS widget update without user systemd")
PY
# Simulate a new shell on this disposable output. Only CI stops its own PID.
kill -TERM "$shellpid"
wait "$shellpid" || true
plasmashell --no-respawn >> desktop.log 2>&1 &
shellpid=$!
sleep 4
kill -0 "$shellpid"
python - <<'PY'
import installer as i
i.ready()
modes=i.panel_modes()
assert modes['upper']=='none' and modes['lower']=='dodgewindows'
for widget in ('launcher','track'):
    assert 'os.kuban.plavni.'+widget in i.evaluate('panels().forEach(p=>p.widgets().forEach(w=>print(w.type)))')
print("PASS panels after fresh Plasma shell")
PY
