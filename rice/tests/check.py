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

def check_widget_update(home):
    from subprocess import TimeoutExpired
    from unittest.mock import call
    i.DATA=home
    paths=[home/i.TRACK_UI,home/i.LAUNCHER_UI]
    probe=call('systemctl','--user','is-active',i.SERVICE,check=False,timeout=5)
    with patch.object(i.os,'geteuid',return_value=1000),patch.object(i,'ready'),patch.object(i,'ensure_packages'):
        for status in ['inactive','failed','',FileNotFoundError(),TimeoutExpired('systemctl',5)]:
            for p in paths: i.atomic(p,b'previous',0o640)
            with patch.object(i,'run',side_effect=[status,status]) as run:
                i.update_calendar(True)
                i.update_calendar(True)
                assert run.call_args_list==[probe,probe]
                for p in paths:
                    assert p.read_text()==i.resources(home)[str(p.relative_to(home))]
                    assert p.stat().st_mode & 0o777 == 0o640
        for p in paths: i.atomic(p,b'previous')
        with patch.object(i,'run',side_effect=['active',RuntimeError('restart'),None]):
            try: i.update_calendar(True)
            except RuntimeError as e: assert str(e)=='restart'
            else: raise AssertionError('Restart failure ignored')
            assert all(p.read_bytes()==b'previous' for p in paths)
        with patch.object(i,'run',side_effect=['active',None]) as run:
            i.update_calendar()
            assert run.call_args_list==[probe,call('systemctl','--user','restart',i.SERVICE)]
            assert paths[1].read_bytes()==b'previous'
    print('Widget update and service fallback checks passed')

with TemporaryDirectory() as directory:
    check_widget_update(Path(directory))
