#!/usr/bin/env python3
"""Kuban OS. Run as a regular user in the Arch Linux VM.
python3 build_iso.py original.iso
No uploads, no mounts. Reads original from local file from the verified private release.
"""
import argparse,base64,hashlib,os,re,shutil,struct,subprocess,sys,tempfile,time,zlib
from pathlib import Path
from collections import Counter

class Failure(Exception): pass
LOG=[]
def say(*words):
    s=' '.join(map(str,words))
    s=''.join(c if c.isprintable() or c=='\n' else '?' for c in s)
    print(s,flush=True)
    LOG.append(s)
def check(cond,msg):
    if not cond: raise Failure(msg)
def run(*args,discard=False):
    result=subprocess.run([str(x) for x in args],stdout=subprocess.DEVNULL if discard else subprocess.PIPE,
                          stderr=subprocess.PIPE,env=dict(os.environ,LC_ALL='C',LANG='C'))
    err=result.stderr.decode(errors='replace').strip()
    if result.returncode:
        raise Failure(f'{args[0]}: код {result.returncode}\n'+(err or (result.stdout or b'').decode(errors='replace'))[-1800:])
    if err and any(x in err.lower() for x in ['warning','failed','error','corrupt','sorry']):
        say('Диагностика',args[0],err[-1200:])
    return (result.stdout or b'').decode(errors='replace')
def sha(p,kind='sha256'):
    h=hashlib.new(kind)
    with p.open('rb') as f:
        for buf in iter(lambda:f.read(4*1024**2),b''): h.update(buf)
    return h.hexdigest()
def readat(f,off,size):
    f.seek(off)
    b=f.read(size)
    check(len(b)==size,'Не хватает данных по адресу '+str(off))
    return b

def volume(p):
    size=p.stat().st_size
    check(size>=20*2048,'Слишком короткий файл')
    with p.open('rb') as f:
        pvd=cat=None
        for sec in range(16,80):
            b=readat(f,sec*2048,2048)
            check(b[1:6]==b'CD001','Нет корректной последовательности дескрипторов ISO9660')
            if b[0]==1: pvd=b
            if b[0]==0 and b[7:30].startswith(b'EL TORITO SPECIFICATION'):
                cat=int.from_bytes(b[71:75],'little')
            if b[0]==255: break
        else: raise Failure('Нет конца дескрипторов ISO9660')
        check(pvd is not None,'Отсутствует основной дескриптор')
        blocks=int.from_bytes(pvd[80:84],'little')
        check(blocks==int.from_bytes(pvd[84:88],'big') and 0<blocks*2048<=size,'Обрезан ISO или неверный размер тома')
        check(int.from_bytes(pvd[128:130],'little')==2048,'Нестандартный размер блока ISO')
        label=pvd[40:72].decode('ascii',errors='replace').rstrip()
        stamp=pvd[830:846].decode('ascii',errors='replace')
        say('ISO9660:',label,'| метка времени:',stamp,'| байт:',size)
        if cat:
            c=readat(f,cat*2048,64)
            check(c[0]==1 and c[30:32]==b'\x55\xaa' and sum(struct.unpack('<16H',c[:32]))%65536==0,
                  'Повреждена проверочная запись каталога El Torito')
            check(int.from_bytes(c[40:44],'little')*2048<size,'Загрузочный образ за пределами файла')
            say('El Torito: контрольная сумма каталога верна.')
        else: say('ВНИМАНИЕ: нет загрузочного каталога El Torito.')
        gpt=readat(f,512,8)==b'EFI PART'
        if gpt:
            offset=1
            for i in range(2):
                h=bytearray(readat(f,offset*512,512))
                n,crc=struct.unpack_from('<II',h,12)
                h[16:20]=b'\0'*4
                check(h[:8]==b'EFI PART' and 92<=n<=512 and zlib.crc32(h[:n])==crc,'Ошибка CRC заголовка GPT')
                this,other=struct.unpack_from('<QQ',h,24)
                check(this==offset and (other==1 if i else other>1),'Неверные ссылки заголовков GPT')
                start,num,ent,expected=struct.unpack_from('<QIII',h,72)
                check(0<num*ent<=16777216 and ent>=128,'Необычный размер таблицы GPT')
                check(zlib.crc32(readat(f,start*512,num*ent))==expected,'Ошибка CRC записей GPT')
                offset=other
            say('GPT: обе таблицы и оба заголовка прошли проверку CRC32.')
        return label,stamp,gpt,bool(cat)

def xr(p,*args):
    return run('xorriso','-no_rc','-abort_on','FAILURE','-return_with','SORRY','32','-report_about','WARNING',
               '-indev',p,*args)
def listing(p):
    text=xr(p,'-find','/','-type','f','-exec','echo','--')
    return [line.strip().strip("'") for line in text.splitlines() if line.strip().strip("'").startswith('/')]
def extract(p,name,out):
    check(re.fullmatch(r'/[A-Za-z0-9_+./-]+',name) and '..' not in name.split('/'),'Неподдерживаемое имя в ISO')
    xr(p,'-osirrox','on','-extract',name,out)
    check(not out.is_symlink() and out.is_file(),'Не удалось прочитать '+name)
    out.chmod(0o600)

def inspect_iso(p,work,expected=None):
    say('Проверяю',p.name)
    start=p.stat()
    h=sha(p)
    say('SHA-256:',h)
    if expected:
        check(h==expected.lower(),'SHA-256 отличается от указанной суммы')
        say('Совпадает с указанным SHA-256.')
    else: say('Эталона SHA-256 нет. Происхождение образа не подтверждено.')
    vol=volume(p)
    info=xr(p,'-report_el_torito','plain','-report_system_area','plain')
    for line in info.splitlines():
        if any(x in line for x in ['El Torito boot img','El Torito img path','System area summary','GPT partition name']):
            say(line[:220])
    boots=Counter(re.findall(r'El Torito boot img\s*:\s*\d+\s+(\S+)\s+y\b',info,re.I))
    names=listing(p)
    check(names,'xorriso не нашёл файлов')
    say('Файлов в ISO:',len(names))
    roots=[n for n in names if n.endswith(('/airootfs.sfs','/airootfs.erofs'))]
    for n in names:
        if re.search(r'/(vmlinuz[^/]*|initramfs[^/]*|airootfs[^/]*|[^/]*\.sfs|[^/]*\.squashfs|[^/]*\.efi|[^/]*\.erofs)$',n,re.I):
            say(' ',n[:200])
    if not any('/vmlinuz' in x for x in names): say('ВНИМАНИЕ: отдельное ядро vmlinuz не видно, возможен UKI.')
    if not any('/initramfs' in x for x in names): say('ВНИМАНИЕ: отдельный initramfs не виден.')
    check(len(roots)==1,'Ожидался один Archiso airootfs.sfs или airootfs.erofs. Найдено: '+str(len(roots)))
    root=roots[0]; parent=root.rsplit('/',1)[0]
    img=work/'system.img'
    extract(p,root,img)
    digest=sha(img,'sha512')
    checkfile=parent+'/airootfs.sha512'
    if checkfile in names:
        file=work/'sum'
        extract(p,checkfile,file)
        check(file.stat().st_size<65536,'Слишком длинная внутренняя сумма')
        line=file.read_text().strip()
        m=re.fullmatch(r'([0-9a-fA-F]{128})\s+\*?(?:\./)?(airootfs\.(?:sfs|erofs))',line)
        check(m and root.endswith('/'+m[2]) and m[1].lower()==digest,'Ошибка внутренней SHA-512 или формата airootfs.sha512')
        say('Внутренняя SHA-512 корневой системы совпадает.')
    else: say('ВНИМАНИЕ: в ISO отсутствует airootfs.sha512, сравнить нечем.')
    signs=[n for n in names if n.startswith(parent+'/airootfs') and n.endswith(('.sig','.asc','.p7s'))]
    if signs: say('Есть подписи корневой системы. Они не проверены. Изменение отключено.')
    check((start.st_size,start.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns),'ISO изменился во время чтения')
    return dict(vol=vol,boots=boots,names=names,root=root,img=img,hash=h,signs=signs,checkfile=checkfile)

def contents(img):
    text=run('unsquashfs','-lln',img)
    manifest={}
    for line in text.splitlines():
        parts=line.split(' squashfs-root/',1)
        if len(parts)!=2: continue
        attr,path=parts
        fields=attr.split()
        if len(fields)>=2: manifest[path]=(fields[0],fields[1],fields[2] if fields[0][0]=='-' else '')
    check(len(manifest)>0,'Не удалось разобрать файловый список SquashFS')
    return manifest

def audit(img):
    stat=run('unsquashfs','-s',img)
    say('\n'.join(x for x in stat.splitlines() if x.startswith(('Compression','Block size','Number of inodes','Filesystem size','Xattrs'))))
    entries=contents(img)
    names={s.split(' -> ')[0] for s in entries}
    say('Записей в SquashFS:',len(entries))
    for key in ['usr/bin/plasmashell','usr/bin/startplasma-wayland','usr/bin/kwriteconfig6','usr/bin/python3','usr/bin/qdbus6',
                'usr/bin/konsole','usr/bin/fastfetch','usr/bin/sddm','usr/bin/calamares','usr/bin/archinstall',
                'usr/share/icons/Tela-circle-orange-dark/index.theme','usr/bin/plasma-apply-colorscheme','usr/bin/plasma-apply-wallpaperimage']:
        say('  +' if key in names else '  —',key)
    hints=sorted(s for s in names if re.search(r'(^etc/calamares/(settings.conf|modules/(unpackfs|packages|shellprocess).*conf)$|^usr/(local/)?bin/[^/]*install[^/]*$|^etc/systemd/system/display-manager.service$|^opt/[^/]{0,50}/[^/]*install[^/]*$)',s))
    for x in hints[:35]: say('  Обнаружено:',x[:160])
    if 'usr/bin/plasmashell' not in names: say('ВНИМАНИЕ: в airootfs нет plasmashell. Тема не устанавливает KDE.')
    if not any(s.startswith('usr/lib/modules/') for s in names): say('ВНИМАНИЕ: нет обычного каталога модулей ядра.')
    return entries,names

def deep(img):
    say('Читаю и распаковываю поток SquashFS целиком. Это может занять несколько минут…')
    run('unsquashfs','-processors','2','-no-progress','-strict-errors','-pf','-',img,discard=True)
    say('Полное чтение SquashFS завершилось без ошибки утилиты.')

AUTO=r"""#!/usr/bin/bash
set -eu
umask 077
state="${XDG_STATE_HOME:-$HOME/.local/state}/kuban-steppe"
share="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$state" "$share/icons" "$share/fonts"
[[ ! -e "$state/iso-v1.done" ]] || exit 0
exec >"$state/iso-login.log" 2>&1
for d in /opt/kuban/icons/Tela-circle-orange*; do
    [[ -d "$d" ]] || continue
    name="${d##*/}"
    if [[ ! -e "$share/icons/$name" && ! -L "$share/icons/$name" && ! -e "/usr/share/icons/$name" ]]; then
        ln -s "$d" "$share/icons/$name"
    fi
done
if [[ -d /opt/kuban/fonts && ! -e "$share/fonts/kuban-steppe" && ! -L "$share/fonts/kuban-steppe" ]]; then
    ln -s /opt/kuban/fonts "$share/fonts/kuban-steppe"
fi
for i in {1..60}; do
    if busctl --user status org.kde.plasmashell >/dev/null 2>&1; then break; fi
    sleep 1
done
sleep 3
if [[ $EUID != 0 ]] && command -v python3 >/dev/null; then
    if python3 -I /opt/kuban/kuban.py --panel --no-packages; then
        touch "$state/iso-v1.done"
        exit 0
    fi
fi
# Минимальный режим для сборок Plasma без Python или интерфейса сценариев.
cp -rn /opt/kuban/data/. "$share/"
plasma-apply-colorscheme KubanSteppe
kwriteconfig6 --file kdeglobals --group Icons --key Theme Tela-circle-orange-dark
kwriteconfig6 --file kdeglobals --group General --key font 'Noto Sans,10,-1,5,400,0,0,0,0,0'
kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile KubanSteppe.profile
kwriteconfig6 --file kscreenlockerrc --group Greeter --key WallpaperPlugin org.kde.image
kwriteconfig6 --file kscreenlockerrc --group Greeter --group Wallpaper --group org.kde.image --group General --key Image file:///opt/kuban/data/wallpapers/KubanSteppe.jpg
plasma-apply-wallpaperimage /opt/kuban/data/wallpapers/KubanSteppe.jpg
touch "$state/iso-v1.done"
"""
DESKTOP="""[Desktop Entry]
Type=Application
Name=Kuban Steppe
Comment=Apply the Kuban theme once at first Plasma login
OnlyShowIn=KDE;
Exec=/usr/bin/bash /opt/kuban/first-login.sh
Terminal=false
"""
HOW="""Кубань • Степной закат
В Plasma на Live-носителе тема применяется один раз для каждого пользователя.
Журнал сеанса: ~/.local/state/kuban-steppe/iso-login.log
Если установщик копирует /opt/kuban и /etc/xdg/autostart/kuban-steppe.desktop,
оформление применится и при первом входе на диск. Для новой установки из пакетов
выбери KDE Plasma, войди в неё, подключи этот ISO, открой папку kuban-theme на нём.
Из терминала в этой папке выполни без sudo:
python3 kuban.py --panel
Нужны интернет и права sudo на установку пакетов. Затем выйди из сеанса и войди снова.
Откат пользовательских настроек после успешной установки Python:
python3 kuban.py --restore
Прямое копирование данных в минимальном режиме Bash не создаёт резервной копии.
Оформление не добавляет сам рабочий стол, загрузчик или установщик ОС.
Это изменённый образ. Оригинальная внешняя подпись к нему не применима.
"""
def theme():
    data=Path('kuban.py').read_bytes()
    check(hashlib.sha256(data).hexdigest()==THEME_HASH,'Ошибка встроенного установщика')
    return data

def empty_path(root,name):
    p=root
    for part in Path(name).parts:
        check(part not in ('..','/','.'),'Неверный путь')
        p=p/part
        check(not p.is_symlink(),'Не буду писать через ссылку '+name)
    check(not p.exists(),'Уже существует '+name)
    p.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
    return p

def addtheme(root,kit,data):
    base=empty_path(root,'opt/kuban')
    base.mkdir(mode=0o755)
    shutil.copyfile(kit/'kuban.py',base/'kuban.py')
    shutil.copytree(data,base/'data')
    (base/'first-login.sh').write_text(AUTO)
    (base/'README.txt').write_text(HOW)
    target=empty_path(root,'etc/xdg/autostart/kuban-steppe.desktop')
    target.write_text(DESKTOP)
    target.chmod(0o644)
    # Defaults for newly created users. Keep existing distro settings intact.
    def stage(rel,content):
        if (root/rel).exists() or (root/rel).is_symlink(): return
        path=empty_path(root,rel)
        path.write_bytes(content)
        path.chmod(0o644)
    stage('etc/skel/.config/fastfetch/config.jsonc',(data/'fastfetch/kuban.jsonc').read_bytes())
    stage('etc/skel/.config/konsolerc',b'[Desktop Entry]\nDefaultProfile=KubanSteppe.profile\n')
    for f in ('konsole/KubanSteppe.profile','konsole/KubanSteppe.colorscheme','color-schemes/KubanSteppe.colors'):
        stage('usr/share/'+f,(data/f).read_bytes())
    if (root/'usr/share/sddm/themes/breeze/theme.conf').is_file() and not (root/'usr/share/sddm/themes/breeze/theme.conf.user').exists():
        stage('usr/share/sddm/themes/breeze/KubanSteppe.jpg',(data/'wallpapers/KubanSteppe.jpg').read_bytes())
        stage('usr/share/sddm/themes/breeze/theme.conf.user',b'[General]\ntype=image\nbackground=KubanSteppe.jpg\n')
    if not (root/'usr/share/icons/Tela-circle-orange-dark/index.theme').is_file():
        icons=Path('/usr/share/icons')
        check((icons/'Tela-circle-orange-dark/index.theme').is_file(),'На VM нужен пакет tela-circle-icon-theme-orange')
        for d in icons.glob('Tela-circle-orange*'):
            if d.is_dir(): shutil.copytree(d,base/'icons'/d.name,symlinks=True)
        for lic in Path('/usr/share/licenses').glob('tela-circle-icon-theme*'):
            if lic.is_dir(): shutil.copytree(lic,base/'licenses'/lic.name,symlinks=True)
    fonts=Path('/usr/share/fonts')
    for name in ('NotoSans-Regular.ttf','NotoSans-Bold.ttf','NotoSans[wdth,wght].ttf','JetBrainsMono-Regular.ttf','JetBrainsMono-Bold.ttf'):
        for font in fonts.rglob(name.replace('[','[[]')):
            if not font.is_file(): continue
            (base/'fonts').mkdir(exist_ok=True)
            shutil.copyfile(font,base/'fonts'/name)
            break
    for lic in ('noto-fonts','ttf-jetbrains-mono'):
        d=Path('/usr/share/licenses')/lic
        if d.is_dir(): shutil.copytree(d,base/'licenses'/lic,symlinks=True)
    for entry in [base,*base.rglob('*')]:
        if not entry.is_symlink(): entry.chmod(0o755 if entry.is_dir() else 0o644)

def repack(w):
    check(os.environ.get('FAKEROOTKEY') or os.environ.get('FAKED_MODE') or os.environ.get('FAKEROOT_FD_BASE'),'Нужен fakeroot')
    os.umask(0o022)
    root=w/'tree'
    run('unsquashfs','-processors','2','-no-progress','-strict-errors','-d',root,w/'system.img')
    (w/'system.img').unlink()
    addtheme(root,w/'kit',w/'data')
    run('mksquashfs',root,w/'new.sfs','-noappend','-no-progress','-comp','zstd',
        '-processors','2','-mem','512M','-exit-on-error')

def confirm(original,modified):
    bad=[p for p,x in original.items() if modified.get(p)!=x]
    check(not bad,'Изменились исходные пути, права, владельцы или размеры файлов: '+repr(bad[:4]))
    for p in ['etc/xdg/autostart/kuban-steppe.desktop','opt/kuban/kuban.py','opt/kuban/first-login.sh',
              'opt/kuban/data/wallpapers/KubanSteppe.jpg','opt/kuban/data/color-schemes/KubanSteppe.colors']:
        check(p in modified and modified[p][1]=='0/0','Нет добавленного файла с владельцем root: '+p)
    say('Проверены исходные пути, режимы, владельцы и размеры обычных файлов. Тема найдена.')

def build(p,meta,entries,names,w,out):
    check(not meta['signs'],'Образ подписан внутри. Для замены корневой системы нужны исходный профиль и повторная подпись.')
    check(meta['vol'][3] and meta['boots'],'Не подтверждён загрузочный каталог BIOS/UEFI.')
    check(not any(n.lower().startswith('/kuban-theme/') for n in meta['names']),'В ISO уже есть каталог kuban-theme.')
    check('usr/bin/plasmashell' in names and 'usr/bin/kwriteconfig6' in names and 'usr/bin/plasma-apply-colorscheme' in names,
          'Не найдена готовая Plasma 6. Добавить только тему недостаточно, нужна сборка с KDE.')
    check('usr/bin/python3' in names or 'usr/bin/plasma-apply-wallpaperimage' in names,
          'Нет Python и утилиты настройки обоев.')
    extra=[s for s in meta['names'] if re.search(r'/(md5sum\.txt|sha(256|512)sums?(\.txt)?|checksums?\.txt|airootfs\.sfs\.(md5|sha256|sha512))$',s,re.I)]
    check(not extra,'Есть дополнительные манифесты. Нужно учесть их формат: '+repr(extra[:5]))
    kit=w/'kit';kit.mkdir(mode=0o755)
    (kit/'kuban.py').write_bytes(theme())
    (kit/'README.txt').write_text(HOW)
    for f in [kit,*kit.iterdir()]: f.chmod(0o755 if f.is_dir() else 0o644)
    run(sys.executable,'-I',kit/'kuban.py','--export',w/'data')
    say('Распаковываю и собираю копию SquashFS через fakeroot. Это самая долгая стадия…')
    run('fakeroot','--',sys.executable,'-I',Path(__file__).resolve(),'--internal-repack',w)
    new=w/'new.sfs'
    confirm(entries,contents(new))
    # Удаляем только временное дерево, созданное для этой сборки.
    shutil.rmtree(w/'tree')

    new_sha=sha(new,'sha512')
    sums=w/'airootfs.sha512'
    sums.write_text(new_sha+'  airootfs.sfs\n')
    sums.chmod(0o644);new.chmod(0o644)
    temp=w/'result.iso'
    say('Сохраняю загрузочную разметку xorriso и добавляю каталог /kuban-theme…')
    check(sha(p)==meta['hash'],'Исходный файл изменился за время сборки')
    xr(p,'-outdev',temp,'-overwrite','on','-map',new,meta['root'],'-map',sums,meta['checkfile'],
        '-map',kit,'/kuban-theme','-boot_image','any','replay','-volume_date','uuid',meta['vol'][1],'-commit','-end')
    check(temp.is_file(),'Не создан новый ISO')
    new.unlink()
    testdir=w/'verify';testdir.mkdir()
    newmeta=inspect_iso(temp,testdir)
    check(newmeta['vol']==meta['vol'] and newmeta['boots']==meta['boots'],'Изменились метка тома, время, GPT или загрузочные режимы')
    check(set(meta['names'])<=set(newmeta['names']),'Утеряны пути файлов ISO')
    check(sha(newmeta['img'],'sha512')==new_sha,'Записанный SquashFS отличается от собранного')
    extract(temp,'/kuban-theme/kuban.py',testdir/'theme.py')
    check(sha(testdir/'theme.py')==THEME_HASH,'Ошибка копии установщика в ISO')
    deep(newmeta['img'])
    # Не затираем существующие файлы, даже при параллельном запуске.
    os.link(temp,out)
    with Path(str(out)+'.sha256').open('x') as f: f.write(newmeta['hash']+'  '+out.name+'\n')
    say('Готова копия:',out.name,'| SHA-256:',newmeta['hash'])
    say('Проверь загрузку и установку на пустом виртуальном диске. Инструкция в /kuban-theme/README.txt.')


SOURCE='905d5c8c327e382c315460b24ebbce34fbb899b71d5cd60a587364452fa635ab'
def main():
    os.umask(0o077)
    if os.geteuid()==0 and not (len(sys.argv)==3 and sys.argv[1]=='--internal-repack' and os.getenv('FAKEROOTKEY')):
        sys.exit('Запускай без sudo из обычного сеанса Arch Linux.')
    if len(sys.argv)==3 and sys.argv[1]=='--internal-repack':
        repack(Path(sys.argv[2]));return 0
    parser=argparse.ArgumentParser(description='Kuban OS • пересборка проверенного образа 19.12.2026 с Plasma')
    parser.add_argument('iso',type=Path)
    opts=parser.parse_args()
    report=Path.cwd()/('Build-'+str(time.time_ns())+'.txt')
    out=Path.cwd()/'Kuban-OS-Plasma-2026.12.19.iso'
    try:
        for util in ['xorriso','unsquashfs','mksquashfs','fakeroot']:
            check(shutil.which(util),'Не установлена утилита '+util)
        for dest in [out,Path(str(out)+'.sha256')]:
            check(not os.path.lexists(dest),'Файл уже существует: '+dest.name)
        p=opts.iso.resolve()
        check(p.is_file(),'Нет исходного ISO.')
        with tempfile.TemporaryDirectory(prefix='.kuban-',dir=Path.cwd()) as work:
            w=Path(work)
            meta=inspect_iso(p,w,SOURCE)
            check(meta['root']=='/kuban/x86_64/airootfs.sfs','Неожиданная структура архива.')
            entries,names=audit(meta['img'])
            deep(meta['img'])
            build(p,meta,entries,names,w,out)
        return 0
    except (Exception,KeyboardInterrupt) as e:
        say('ОСТАНОВЛЕНО:',str(e) or type(e).__name__)
        return 1
    finally:
        with report.open('x',encoding='utf-8') as f:f.write(('\n'.join(LOG)+'\n').replace(str(Path.home()),'~'))
        print('Отчёт:',report)

THEME_HASH='546da96595c7be391accd1767dbf038231a1bca272cfa34f3c66c5dd157d5e6f'

if __name__=='__main__': sys.exit(main())
