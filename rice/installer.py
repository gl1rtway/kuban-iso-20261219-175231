#!/usr/bin/env python3
"""Plavni for Kuban OS, Arch Linux, Plasma 6. Run from a user session."""
import argparse
import datetime
import json
import os
import pwd
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.resources import files
from pathlib import Path

from ui import colors, icons

def xdg(name, default):
    return Path(os.environ.get('XDG_'+name+'_HOME') or Path.home()/default).absolute()

DATA = xdg('DATA','.local/share')
CONF = xdg('CONFIG','.config')
STATE = xdg('STATE','.local/state')/'kuban-plavni'
ACTIVE = STATE/'active'
SERVICE = 'plasma-plasmashell.service'
CONTROL_DEPS = ['opencode','ghostty','plasma-pa','powerdevil']
DEPS = CONTROL_DEPS + ('breeze breeze-cursors aurorae tela-circle-icon-theme-orange ttf-fira-sans '
        'ttf-montserrat ttf-jetbrains-mono fastfetch plasma5support playerctl '
        'kconfig qt6-tools konsole dolphin').split()
CONFIGS = ('plasma-org.kde.plasma.desktop-appletsrc plasmashellrc plasmarc kdeglobals '
           'kwinrc kcminputrc kscreenlockerrc konsolerc ksplashrc kglobalshortcutsrc fastfetch/config.jsonc').split()
SOURCE = files('ui')
SKY = 'plasma/wallpapers/os.kuban.plavni.sky/contents/ui/delta.jpg'

def read(name):
    return (SOURCE/name).read_text(encoding='utf-8')

PLUGIN = 'os.kuban.plavni.fullscreen'
def plugin_files():
    base = 'kwin/scripts/'+PLUGIN+'/'
    meta = {'KPlugin':{'Id':PLUGIN,'Name':'Плавни • Верхняя панель','Version':'1.0',
                       'Description':'Оставляет место сверху для панели Plasma в полноэкранных приложениях'},
            'KPackageStructure':'KWin/Script','X-Plasma-API':'javascript',
            'X-Plasma-MainScript':'code/main.js'}
    return {base+'metadata.json':json.dumps(meta,ensure_ascii=False,indent=2),
            base+'contents/code/main.js':read('fullscreen.js')}

def resources(data=DATA):
    command = pwd.getpwuid(os.getuid()).pw_shell
    if not (re.fullmatch(r'/[a-zA-Z0-9_+./-]+',command) and os.access(command,os.X_OK)):
        command = '/usr/bin/bash'
    out = icons.icon_files(read('sun.svg')) | icons.deco() | plugin_files()
    out.update({'color-schemes/Plavni.colors':colors.scheme(), 'konsole/Plavni.profile':colors.PROFILE.replace('@SHELL@',command),
                'konsole/Plavni.colorscheme':colors.terminal(), 'fastfetch/plavni.jsonc':colors.fetch()})
    splash = 'plasma/look-and-feel/os.kuban.plavni/'
    out[splash+'metadata.json'] = json.dumps({'KPlugin':{'Id':'os.kuban.plavni','Name':'Plavni','Version':'1.0'},
                                                 'KPackageStructure':'Plasma/LookAndFeel',
                                                 'X-Plasma-API-Minimum-Version':'6.0'})
    out[splash+'contents/splash/Splash.qml'] = read('Splash.qml')
    out[splash+'contents/splash/sun.svg'] = read('sun.svg')
    theme = 'plasma/desktoptheme/Plavni/'
    out[theme+'metadata.json'] = json.dumps({'KPlugin':{'Id':'Plavni','Name':'Plavni','Version':'1.0'},
                                            'X-Plasma-API':'5.0'})
    out[theme+'plasmarc'] = '[Settings]\nFallbackTheme=default\n[BlurBehindEffect]\nenabled=true\n'
    out[theme+'colors'] = colors.scheme()
    for path in ['widgets/panel-background.svg','dialogs/background.svg']:
        out[theme+path] = icons.panel()
    for ident,src in [('sky','Wallpaper'),('launcher','Launcher'),('pulse','Pulse'),('track','Track')]:
        plugin = 'os.kuban.plavni.'+ident
        kind = 'Wallpaper' if ident == 'sky' else 'Applet'
        root = ('plasma/wallpapers/' if ident == 'sky' else 'plasma/plasmoids/')+plugin+'/'
        meta = {'KPlugin':{'Id':plugin,'Name':'Plavni · '+src,'Version':'1.0','Icon':'plavni-sun',
                           'Category':'Application Launchers' if ident=='launcher' else 'Utilities'},
                'KPackageStructure':'Plasma/'+kind, 'X-Plasma-API-Minimum-Version':'6.0'}
        ui = root+'contents/ui/'
        code = read(src+'.qml')
        if ident == 'launcher':
            meta['X-Plasma-Provides'] = ['org.kde.plasma.launchermenu']
            out[ui+'sun.svg'] = read('sun.svg')
        if ident == 'track':
            code = calendar_code()
        out[root+'metadata.json'] = json.dumps(meta,indent=2)+'\n'
        out[ui+'main.qml'] = code
    out[SKY] = (SOURCE/'delta.jpg').read_bytes()
    return out

def atomic(path, content, mode=0o644):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(content.encode() if isinstance(content,str) else content)
            f.flush()
            tmp.chmod(mode)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)

def run(*args, check=True, timeout=40):
    r = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,timeout=timeout)
    if check and r.returncode:
        raise RuntimeError(f'{args[0]} → {r.returncode} {r.stderr.strip()} {r.stdout.strip()}')
    return r.stdout.strip()

GHOST_ID = 'com.mitchellh.ghostty'
GHOST_CONF = 'ghostty/plavni.ghostty'
GHOST_ICON = 'icons/Plavni/scalable/apps/'+GHOST_ID+'.svg'
TERMINAL_KEYS = {'TerminalApplication':'ghostty','TerminalService':GHOST_ID+'.desktop'}

def ghost_main():
    # Ghostty reads the legacy name when the new name doesn't exist.
    legacy = CONF/'ghostty/config'
    modern = CONF/'ghostty/config.ghostty'
    if not os.path.lexists(modern) and os.path.lexists(legacy):
        return 'ghostty/config'
    return 'ghostty/config.ghostty'

def configure_ghostty():
    main = CONF/ghost_main()
    theme = CONF/GHOST_CONF
    for p in (main,theme):
        if p.is_symlink() or (p.exists() and not p.is_file()):
            raise RuntimeError('Не перезаписываю ссылку или каталог '+str(p))
    previous = main.read_bytes() if main.exists() else b''
    # Don't truncate existing settings or overwrite their permissions.
    mode = main.stat().st_mode & 0o777 if main.exists() else 0o600
    atomic(theme,read('ghostty.conf'),0o600)
    line = b'config-file = plavni.ghostty'
    if line not in previous.splitlines():
        newline = b'' if not previous or previous.endswith(b'\n') else b'\n'
        atomic(main,previous+newline+b'\n# Kuban OS - Plavni\n'+line+b'\n',mode)
    run('ghostty','+validate-config')
    for key,value in TERMINAL_KEYS.items():
        run('kwriteconfig6','--file',str(CONF/'kdeglobals'),'--group','General','--key',key,value)

def ensure_packages(packages):
    missing = [p for p in packages if subprocess.call(['pacman','-Qq',p],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)]
    if missing:
        print('Для установки недостающих пакетов и обновления Arch потребуется sudo.',flush=True)
        subprocess.run(['sudo','pacman','-Syu','--needed',*missing],check=True)

def update_terminal():
    if os.geteuid()==0 or not ACTIVE.is_file():
        raise RuntimeError('Запусти от пользователя, у которого уже установлены Плавни.')
    ready()
    panel_modes()
    name = ACTIVE.read_text().strip()
    if not re.fullmatch(r'[0-9-]+',name): raise ValueError('Некорректная метка копии')
    folder = STATE/name
    manifest = folder/'manifest.json'
    saved = json.loads(manifest.read_bytes())
    tracked = {'config/'+n:CONF/n for n in [ghost_main(),GHOST_CONF]}
    tracked['data/'+GHOST_ICON] = DATA/GHOST_ICON
    for p in tracked.values():
        if p.is_symlink() or (p.exists() and not p.is_file()):
            raise RuntimeError('Не перезаписываю ссылку или каталог '+str(p))
    ensure_packages(['ghostty','ttf-jetbrains-mono'])
    paths = [manifest,CONF/'kdeglobals',*tracked.values()]
    previous = {p:(p.read_bytes(),p.stat().st_mode & 0o777) if p.exists() else None for p in paths}
    try:
        for key,path in tracked.items():
            if key not in saved:
                entry = previous[path]
                saved[key] = entry[1] if entry else None
                if entry: atomic(folder/key,entry[0],0o600)
        atomic(manifest,json.dumps(saved),0o600)
        atomic(DATA/GHOST_ICON,icons.ghost)
        configure_ghostty()
        reply = evaluate(read('dock.js').replace('@UPDATE@',read('terminal.js')))
        if 'PINS=' not in reply: raise RuntimeError('Не удалось обновить док. '+reply)
    except BaseException:
        for p,entry in previous.items():
            if entry is None: p.unlink(missing_ok=True)
            else: atomic(p,*entry)
        raise
    print('Ghostty назначен основным терминалом. Открой новое окно Ghostty.')


def settings():
    run('plasma-apply-colorscheme','Plavni')
    prefs = {
        'ksplashrc':{'KSplash':{'Theme':'os.kuban.plavni','Engine':'KSplashQML'}},
        'plasmarc':{'Theme':{'name':'Plavni'}},
        'kdeglobals':{'Icons':{'Theme':'Plavni'},'KDE':{'widgetStyle':'Breeze'},
            'General':{'ColorScheme':'Plavni','AccentColor':'255,148,109','accentColorFromWallpaper':'false',
                       'font':'Fira Sans,11,-1,5,50,0,0,0,0,0',
                       'menuFont':'Fira Sans,11,-1,5,50,0,0,0,0,0',
                       'fixed':'JetBrains Mono,10,-1,5,50,0,0,0,0,0',
                       'toolBarFont':'Fira Sans,10,-1,5,57,0,0,0,0,0'},
            'WM':{'activeFont':'Montserrat,10,-1,5,63,0,0,0,0,0'}},
        'kwinrc':{'Plugins':{PLUGIN+'Enabled':'true'},'org.kde.kdecoration2':{'library':'org.kde.kwin.aurorae.v2',
                  'theme':'__aurorae__svg__Plavni','ButtonsOnLeft':'XIA','ButtonsOnRight':'',
                  'BorderSizeAuto':'false','BorderSize':'Tiny'}},
        'kcminputrc':{'Mouse':{'cursorTheme':'Breeze_Light','cursorSize':'24'}},
        'kscreenlockerrc':{'Greeter':{'WallpaperPlugin':'org.kde.image'},
              'Greeter/Wallpaper/org.kde.image/General':{'Image':(DATA/SKY).as_uri()}},
        'konsolerc':{'Desktop Entry':{'DefaultProfile':'Plavni.profile'}}}
    for file, groups in prefs.items():
        for group, entries in groups.items():
            flags = [v for k in group.split('/') for v in ['--group',k]]
            for key,value in entries.items():
                run('kwriteconfig6','--file',str(CONF/file),*flags,'--key',key,value)
    configure_ghostty()
    if not (CONF/'fastfetch/config.jsonc').exists():
        atomic(CONF/'fastfetch/config.jsonc',colors.fetch())

def evaluate(js):
    return run('qdbus6','org.kde.plasmashell','/PlasmaShell','org.kde.PlasmaShell.evaluateScript',js)
def ready():
    for _ in range(50):
        try:
            if 'PLAVNI_READY' in evaluate('if (desktopsForActivity(currentActivity()).length) print("PLAVNI_READY")'):
                return
        except RuntimeError:
            pass
        time.sleep(.5)
    raise RuntimeError('Plasma не отвечает или нет активного рабочего стола.')
def layout():
    dirs = [DATA] + [Path(p) for p in os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':') if p]
    pins = []
    for group in ['org.kde.dolphin','firefox chromium brave-browser org.mozilla.firefox google-chrome',
                  'org.kde.kate org.kde.kwrite',GHOST_ID,'org.kde.elisa spotify org.kde.gwenview',
                  'org.kde.discover','org.kde.plasma-systemmonitor','systemsettings org.kde.systemsettings']:
        for app in group.split():
            if any((d/'applications'/(app+'.desktop')).is_file() for d in dirs):
                pins.append('applications:'+app+'.desktop')
                break
    output = evaluate(read('layout.js').replace('@PINS@',json.dumps(pins)))
    m = re.search(r'PLAVNI=(\{.*?\})',output)
    if not m: raise RuntimeError('Ошибка создания панелей. '+output)
    return json.loads(m[1])

def snapshot(paths):
    folder = STATE/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(mode=0o700,parents=True)
    manifest = {}
    for key,root,names in [('config',CONF,[*CONFIGS,ghost_main(),GHOST_CONF]),('data',DATA,paths)]:
        for name in names:
            src = root/name
            if src.is_symlink() or (src.exists() and not src.is_file()):
                raise RuntimeError('Не перезаписываю ссылку или каталог '+str(src))
            part = key+'/'+name
            manifest[part] = src.stat().st_mode & 0o777 if src.exists() else None
            if src.exists(): atomic(folder/part,src.read_bytes(),0o600)
    atomic(folder/'manifest.json',json.dumps(manifest),0o600)
    return folder

def recover(folder):
    manifest = json.loads((folder/'manifest.json').read_text())
    for part,mode in manifest.items():
        key,name = part.split('/',1)
        if Path(name).is_absolute() or '..' in Path(name).parts: raise ValueError(name)
        dest = {'config':CONF,'data':DATA}[key]/name
        if mode is None:
            dest.unlink(missing_ok=True)
        else:
            atomic(dest,(folder/part).read_bytes(),mode)
    for part in manifest:
        if part.startswith('data/'):
            p = (DATA/part[5:]).parent
            while p != DATA and p.name not in ('icons','plasma','plasmoids','wallpapers','desktoptheme','look-and-feel','themes','aurorae'):
                try: p.rmdir()
                except OSError: break
                p = p.parent

def shell(action):
    run('systemctl','--user',action,SERVICE)
    if action == 'start': ready()

def refresh():
    run('qdbus6','org.kde.KWin','/KWin','org.kde.KWin.reconfigure',check=False)

def install(restore,yes):
    if os.geteuid()==0: raise RuntimeError('Запусти в Plasma от своего пользователя без sudo.')
    if not shutil.which('pacman') or not os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
        raise RuntimeError('Нужна графическая сессия KDE Plasma 6 в Arch Linux.')
    if restore != ACTIVE.exists():
        raise RuntimeError('Нет активной копии для восстановления.' if restore else 'Сначала верни прежний вид с --restore.')
    if run('systemctl','--user','is-active',SERVICE,check=False) != 'active':
        raise RuntimeError('Не найдена запущенная служба '+SERVICE)
    print('Будут восстановлены целые файлы настроек из копии.' if restore else
          'Изменятся оформление и панели основного экрана. Прежние настройки сохранятся в '+str(STATE))
    if not yes and input('Продолжить? [y/N] ').lower() not in ('y','yes','д','да'): return
    if not restore:
        ensure_packages(DEPS)
    ready()
    data = resources()
    prev = None
    if restore:
        prev = STATE/ACTIVE.read_text().strip()
        if prev.parent!=STATE or not (prev/'manifest.json').is_file(): raise RuntimeError('Копия недоступна.')
    snap = None
    try:
        shell('stop')
        snap = snapshot(data)
        print('Резервная копия',snap,flush=True)
        if restore:
            recover(prev)
        else:
            for rel,content in data.items(): atomic(DATA/rel,content)
            settings()
        refresh()
        shell('start')
        if restore:
            ACTIVE.unlink()
        else:
            print(layout())
            atomic(ACTIVE,snap.name,0o600)
    except BaseException:
        try:
            if snap is not None:
                shell('stop')
                recover(snap)
                refresh()
        finally:
            shell('start')
        raise
    print('Готово. Выйди из сеанса и войди снова для применения всех настроек.')

def panel_modes(upper=None,lower=None):
    change = ''
    if upper is not None:
        if upper not in ('none','autohide','dodgewindows') or lower not in ('none','autohide','dodgewindows'):
            raise ValueError('Неизвестный режим панели')
        change = f'top.hiding = "{upper}"; dock.hiding = "{lower}";'
    reply = evaluate(read('dock.js').replace('@UPDATE@',change))
    if 'PLAVNI=' not in reply: raise RuntimeError('Панели не найдены. '+reply)
    return json.loads(reply.split('PLAVNI=')[-1])

def update_dock():
    if os.geteuid()==0 or not ACTIVE.is_file():
        raise RuntimeError('Запусти от пользователя, у которого уже установлены Плавни.')
    ready()
    old = panel_modes()
    files = plugin_files()
    name = ACTIVE.read_text().strip()
    if not re.fullmatch(r'[0-9-]+',name): raise ValueError('Некорректная метка копии')
    # Extend the original restore list only with formerly absent Plavni files.
    manifest = STATE/name/'manifest.json'
    original = manifest.read_bytes()
    saved = json.loads(original)
    for path in files:
        dest = DATA/path
        if dest.is_symlink() or ('data/'+path not in saved and dest.exists()):
            raise RuntimeError('Файл уже существует вне установки Плавней '+str(dest))
        saved.setdefault('data/'+path,None)
    paths = [CONF/'kwinrc',manifest]+[DATA/x for x in files]
    previous = {p:(p.read_bytes(),p.stat().st_mode & 0o777) if p.exists() else None for p in paths}
    try:
        atomic(manifest,json.dumps(saved),0o600)
        for path,content in files.items(): atomic(DATA/path,content)
        run('kwriteconfig6','--file',str(CONF/'kwinrc'),'--group','Plugins','--key',PLUGIN+'Enabled','true')
        run('qdbus6','org.kde.KWin','/KWin','org.kde.KWin.reconfigure')
        panel_modes('none','dodgewindows')
        current = panel_modes()
        if current != dict(old,upper='none',lower='dodgewindows'):
            raise RuntimeError('Plasma не подтвердила изменение видимости панелей.')
    except BaseException:
        for p,entry in previous.items():
            if entry is None: p.unlink(missing_ok=True)
            else: atomic(p,*entry)
        refresh()
        panel_modes(old['upper'],old['lower'])
        raise
    print('Док обновлён. Раскладка и закреплённые приложения сохранены.')

TRACK_UI = 'plasma/plasmoids/os.kuban.plavni.track/contents/ui/main.qml'

def calendar_code():
    cmd = '/usr/bin/ghostty -e /usr/bin/python3 -I -c '+shlex.quote(read('agent.py'))
    return read('Track.qml').replace('@AGENT_CMD@',json.dumps(cmd))

LAUNCHER_UI = 'plasma/plasmoids/os.kuban.plavni.launcher/contents/ui/main.qml'

def can_restart_shell():
    # A working Plasma session need not be managed by this user unit.
    try:
        return run('systemctl','--user','is-active',SERVICE,check=False,timeout=5)=='active'
    except (OSError,subprocess.TimeoutExpired):
        return False

def update_calendar(with_launcher=False):
    if os.geteuid()==0:
        raise RuntimeError('Запускай из Plasma без sudo.')
    updates={DATA/TRACK_UI:calendar_code().encode()}
    if with_launcher:
        updates[DATA/LAUNCHER_UI]=read('Launcher.qml').encode()
    for path in updates:
        if path.is_symlink() or not path.is_file():
            raise RuntimeError('Не найден виджет Плавней или это ссылка: '+str(path))
    ready()
    ensure_packages(CONTROL_DEPS)
    previous={}
    restarting=False
    try:
        for path,code in updates.items():
            old=path.read_bytes()
            if old==code:
                continue
            mode=path.stat().st_mode & 0o777
            atomic(path,code,mode)
            previous[path]=(old,mode)
        if not can_restart_shell():
            print('Файлы виджетов обновлены.' if previous else 'Файлы виджетов уже актуальны.')
            print('Автоперезапуск Plasma недоступен. Если ты ещё не перезаходил после обновления, '
                  'сохрани работу, выйди из сеанса и войди снова.')
            return
        if not previous:
            print('Виджеты уже обновлены.')
            return
        restarting=True
        run('systemctl','--user','restart',SERVICE)
        ready()
    except BaseException:
        for path,entry in previous.items():
            atomic(path,*entry)
        if restarting:
            run('systemctl','--user','restart',SERVICE,check=False)
        raise
    print('Пункт управления и меню обновлены.' if with_launcher else 'Пункт управления обновлён.')

def main():
    arg = argparse.ArgumentParser(description='Плавни • Kuban OS / Plasma 6')
    group = arg.add_mutually_exclusive_group()
    group.add_argument('--restore',action='store_true',help='Вернуть прежние настройки')
    group.add_argument('--update-widgets',action='store_true',help='Обновить пункт управления и меню Кубань')
    group.add_argument('--update-calendar',action='store_true',help='Обновить только центральный виджет верхней панели')
    group.add_argument('--update-terminal',action='store_true',help='Добавить Ghostty в уже установленные Плавни')
    group.add_argument('--update-dock',action='store_true',help='Обновить панели Плавней и поведение окон без переустановки')
    group.add_argument('--export',type=Path,help='Распаковать в новый каталог без установки')
    arg.add_argument('--yes',action='store_true',help='Не спрашивать о смене оформления')
    opts = arg.parse_args()
    if opts.update_calendar or opts.update_widgets:
        update_calendar(opts.update_widgets)
    elif opts.update_terminal:
        update_terminal()
    elif opts.update_dock:
        update_dock()
    elif opts.export:
        dest = opts.export.absolute()
        dest.mkdir(parents=True,exist_ok=False)
        for rel,content in resources(dest).items(): atomic(dest/rel,content)
        atomic(dest/GHOST_CONF,read("ghostty.conf"))
    else:
        install(opts.restore,opts.yes)

if __name__=='__main__':
    try: main()
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
        sys.exit('Плавни • '+str(exc))
