"""Offline check of theme files, backup round trip and failed-install recovery."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import xml.etree.ElementTree as xml
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import installer as i

def check(home):
    i.DATA=home/'data'
    i.CONF=home/'config'
    i.STATE=home/'state'
    i.ACTIVE=i.STATE/'active'
    payload=i.resources(i.DATA)
    for path,text in payload.items():
        assert not Path(path).is_absolute() and '..' not in Path(path).parts
        if path.endswith('.svg'): xml.fromstring(text)
        if path.endswith(('.json','.jsonc')): json.loads(text)
        if path.endswith('.qml'): assert '@APP_CMD@' not in text
    print('Verified',len(payload),'assets')
    base=i.CONF/'kdeglobals'
    i.atomic(base,'user settings',0o600)
    i.atomic(i.DATA/i.SKY,b'previous')
    i.atomic(i.CONF/'fastfetch/config.jsonc','{}')
    i.atomic(i.DATA/'unrelated','test')
    def state():
        return {p:(p.read_bytes(),p.stat().st_mode) for d in (i.DATA,i.CONF) for p in d.rglob('*') if p.is_file()}
    before=state()
    def changes():
        i.atomic(base,'Plavni')
        i.atomic(i.CONF/'plasmarc','new')
    with patch.dict(os.environ,DBUS_SESSION_BUS_ADDRESS='test'),patch.object(i.os,'geteuid',return_value=1000),\
         patch.object(i.shutil,'which',return_value='/usr/bin/pacman'),patch.object(i,'DEPS',[]),\
         patch.object(i,'run',return_value='active'),patch.object(i,'ready'),patch.object(i,'settings',changes),patch.object(i,'layout') as layout:
        layout.side_effect=RuntimeError('panel failure')
        try:
            i.install(False,True)
            raise AssertionError('Failure was not detected')
        except RuntimeError as e:
            assert str(e)=='panel failure'
        assert before==state() and not i.ACTIVE.exists()
        layout.side_effect=None
        layout.return_value={'top':1,'dock':2}
        i.install(False,True)
        assert base.read_text()=='Plavni' and i.ACTIVE.exists()
        i.install(True,True)
        assert before==state() and not i.ACTIVE.exists()
    print('Rollback and restore checks passed')

with TemporaryDirectory(prefix="Плавни тест '") as directory:
    check(Path(directory))
