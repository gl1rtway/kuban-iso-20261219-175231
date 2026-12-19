"""A local GIO application catalogue. No search string is executed or sent anywhere."""
import json
import re
import sys
from gi.repository import Gio

def valid(name):
    return bool(re.fullmatch(r'[a-zA-Z0-9._+-]+\.desktop',name or ''))

def catalog():
    out=[]
    for a in Gio.AppInfo.get_all():
        if not valid(a.get_id()) or not a.should_show():continue
        icon=a.get_icon()
        out.append(dict(uid=a.get_id(),label=a.get_display_name() or a.get_name(),
            glyph=icon.get_names()[0] if isinstance(icon,Gio.ThemedIcon) and icon.get_names() else 'application-x-executable',
            tags=' '.join([a.get_name(),a.get_id(),a.get_executable() or ''])))
    return sorted(out,key=lambda x:x['label'].casefold())

if __name__=='__main__':
    if len(sys.argv)==1:
        print(json.dumps(catalog(),ensure_ascii=False))
    elif len(sys.argv)==2 and valid(sys.argv[1]):
        a=Gio.DesktopAppInfo.new(sys.argv[1])
        if not a or not a.should_show():sys.exit(1)
        a.launch([],None)
