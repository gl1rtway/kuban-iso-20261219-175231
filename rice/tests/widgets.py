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

    # Test actual menu handlers on a recorder. Never power down the runner.
    track=data[i.TRACK_UI]
    native="KWorkspace.SessionManagement { id: session }"
    assert track.count(native)==1
    track=track.replace(native,'''KWorkspace.SessionManagement { id: nativeProbe }
    QtObject {
        id: session
        property bool canLock: true
        property bool canSuspend: true
        property bool canLogout: true
        property bool canReboot: true
        property bool canShutdown: true
        property string seen: ""
        function lock() { seen+="lock " }
        function suspend() { seen+="sleep " }
        function requestLogout(mode) { seen+="logout"+mode+" " }
        function requestReboot(mode) { seen+="reboot"+mode+" " }
        function requestShutdown(mode) { seen+="off"+mode }
    }''')
    start=track.index('            id: powerMenu')
    end=track.index('        Rectangle { x: popup.split;',start)
    menu=track[start:end]
    assert menu.count('; root.expanded=false')==5
    track=track[:start]+menu.replace('; root.expanded=false','')+track[end:]
    data[i.TRACK_UI]=track.replace('        id: popup\n','''        id: popup
        Timer {
            interval: 550
            running: root.expanded && root.ciPass===3
            onTriggered: {
                powerTile.clicked()
                if (!powerMenu.visible || center.visible || session.seen!=="") return
                backButton.clicked()
                if (powerMenu.visible || !center.visible) return
                powerTile.clicked()
                console.log("Plavni power actions",powerMenu.children.length,root.confirmMode)
                session.canShutdown=false
                if (powerMenu.children[5].enabled) return
                session.canShutdown=true
                for (let j=1;j<=5;j++) {
                    const button=powerMenu.children[j]
                    if (!button.enabled) return
                    button.clicked()
                }
                console.log("Plavni power recorder",session.seen)
            }
        }
''')
