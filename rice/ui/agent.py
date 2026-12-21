"""Run inside Ghostty. The only variable CLI input is hex-encoded UTF-8."""
import os
from pathlib import Path
import subprocess
import sys

def main():
    text = bytes.fromhex(sys.argv[1]).decode('utf-8') if len(sys.argv)>1 else ''
    if '\0' in text or len(text)>2048:
        raise ValueError('Недопустимый запрос')
    agent = '/usr/bin/opencode'
    project = Path(os.getenv('XDG_DATA_HOME') or Path.home()/'.local/share')/'kuban-plavni'/'opencode'
    project.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chdir(project)
    if not text:
        os.execv(agent,[agent])
    for args in ([],['mini']):
        help_text = subprocess.run([agent,*args,'--help'],capture_output=True,timeout=15,text=True)
        if help_text.returncode == 0 and '--prompt' in help_text.stdout:
            os.execv(agent,[agent,*args,'--prompt='+text])
    subprocess.run([agent,'run','--',text])
    input('\nEnter — закрыть окно')

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        print(exc)
        input('Enter — закрыть окно')
