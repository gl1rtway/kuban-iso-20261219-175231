"""Rebuild the portable Python archive from a checkout, without third-party tools."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
root=Path(__file__).resolve().parent
with ZipFile(root.parent/'Plavni.zip','w') as archive:
    def append(path, name):
        info=ZipInfo(name)
        info.external_attr=0o100644 << 16
        archive.writestr(info,path.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
    append(root/'installer.py','__main__.py')
    for name in ('__init__.py','apps.py','agent.py','colors.py','icons.py','Launcher.qml','Pulse.qml',
                 'Splash.qml','Track.qml','Wallpaper.qml','delta.jpg','layout.js','terminal.js','ghostty.conf','dock.js','fullscreen.js','sun.svg'):
        append(root/'ui'/name,'ui/'+name)
