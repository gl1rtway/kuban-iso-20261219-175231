"""Drive the installed QML in the disposable CI session only."""
from pathlib import Path
import installer as i

def fixtures():
    for kind,terminal in [('gui','false'),('tty','true')]:
        file=i.DATA/'applications'/('plavni test '+kind+'.desktop')
        i.atomic(file,f'''[Desktop Entry]
Type=Application
Name=PlavniCheck{kind}
Exec=/usr/bin/touch {Path.home()}/launched-{kind}
Icon=utilities-terminal
Terminal={terminal}
Categories=Utility;
''')

def instrument(data):
    # Simulate devices on the virtual output. No fixture ships in the archive.
    track=data[i.TRACK_UI]
    a=track.index('        readonly property bool available:')
    b=track.index('        readonly property color tint:',a)
    data[i.TRACK_UI]=track[:a]+'''        readonly property bool available: true
        readonly property real value: root.ciPass===1 ? 1 : (lightMode ? 0.5 : 0.08)
'''+track[b:]
    data[i.TRACK_UI]=data[i.TRACK_UI].replace('    id: root\n','''    id: root
    property int ciPass: 0

''',1).replace("onExpandedChanged: if (root.expanded) {","onExpandedChanged: if (root.expanded) { ciPass++")
    data[i.LAUNCHER_UI]=data[i.LAUNCHER_UI].replace('    id: root\n','''    id: root
    property int ciPass: 0
''',1).replace('        root.errorText=""\n        root.refreshApps()', '''        root.ciPass++
        root.errorText=""
        root.refreshApps()''').replace('        id: menu\n','''        id: menu
        Timer {
            interval: 850
            running: root.expanded
            onTriggered: {
                console.log("Plavni menu", root.ciPass, list.count, catalog.count, entries.count, entries.model?.count, entries.objectAt(0)?.favoriteId)
                if (root.ciPass===1) return
                search.text=["","","plavnicheckgui","plavnichecktty","com.mitchellh.ghostty.desktop","org.kde.kate.desktop","org.kde.dolphin.desktop"][root.ciPass]
                submit.start()
            }
        }
        Timer {
            id: submit
            interval: 350
            onTriggered: {
                console.log("Plavni selection",search.text,list.count,menu.hits[0]?.uid)
                if (list.count!==1) return
                if (root.ciPass===2) root.launch(menu.hits[0])
                else search.accepted()
            }
        }
''')
