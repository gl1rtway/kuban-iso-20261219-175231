import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    readonly property string catalogCommand: @APP_CMD@
    property var apps: []
    property bool loaded: false
    property string errorText: ""
    Plasmoid.icon: "plavni-sun"
    preferredRepresentation: compactRepresentation

    function launch(uid) {
        if (!/^[a-zA-Z0-9_.+-]+\.desktop$/.test(uid)) return
        engine.connectSource(catalogCommand + " " + uid)
        root.expanded=false
    }

    Support.DataSource {
        id: engine
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            disconnectSource(sourceName)
            if (sourceName !== root.catalogCommand) return
            try {
                root.apps=JSON.parse(data.stdout)
                root.errorText=""
            } catch(e) {
                root.errorText="Не удалось прочитать приложения. Проверь python-gobject."
            }
            root.loaded=true
        }
    }
    onExpandedChanged: if (root.expanded) engine.connectSource(catalogCommand)
    compactRepresentation: Rectangle {
        id: badge
        Layout.minimumWidth: 108
        Layout.preferredWidth: 108
        Layout.maximumWidth: 108
        radius: 10
        color: hit.containsMouse || root.expanded ? "#30484a" : "transparent"
        Row {
            spacing: 8; anchors.centerIn: parent
            Image { width: 26; height: 26; source: "sun.svg"; anchors.verticalCenter: parent.verticalCenter }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "КУБАНЬ"; font.family: "Montserrat"; font.weight: Font.Bold
                font.pixelSize: 12; font.letterSpacing: 1.3; color: "#ffebd0"
            }
        }
        MouseArea {
            id: hit; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onClicked: root.expanded=!root.expanded
        }
    }

    fullRepresentation: Rectangle {
        id: menu
        Layout.preferredWidth: 470
        Layout.preferredHeight: 500
        Layout.minimumWidth: 325
        Layout.minimumHeight: 290
        radius: 18; color: "#102427"; clip: true
        readonly property string needle: search.text.trim().toLowerCase()
        readonly property var hits: root.apps.filter(a => (a.label+" "+a.tags).toLowerCase().indexOf(needle) >= 0)
        onVisibleChanged: if (visible) {search.text=""; Qt.callLater(function(){search.forceActiveFocus()})}
        Component.onCompleted: Qt.callLater(function(){search.forceActiveFocus()})
        Connections {
            target: root
            function onExpandedChanged(){
                if (root.expanded) {
                    search.text=""; list.currentIndex=0
                    Qt.callLater(function(){search.forceActiveFocus()})
                }
            }
        }
        Row {
            x: 21; y: 18; spacing: 11
            Image { width: 32; height: 32; source: "sun.svg" }
            Text {
                text: "Плавни"; color: "#fff2db"; font.family: "Montserrat"; font.pixelSize: 22; font.weight: Font.DemiBold
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        Text {
            anchors.right: parent.right; anchors.rightMargin: 20; y: 27
            text: "KUBAN  /  OS"; font.pixelSize: 12; font.letterSpacing: 2; font.weight: Font.DemiBold; color: "#80cebc"
        }
        Rectangle {
            id: box; x: 18; y: 68; width: parent.width-36; height: 46; color: "#20393b"
            radius: 13; border.width: 1; border.color: search.activeFocus ? "#64968b" : "#395456"
            Kirigami.Icon { x: 14; anchors.verticalCenter: parent.verticalCenter; source: "search"; width: 18; height: 18 }
            Text {
                anchors.fill: search; verticalAlignment: Text.AlignVCenter
                text: "Поиск приложений"; color: "#a6beba"; visible: !search.text && !search.preeditText
                font.pixelSize: 16
            }
            TextInput {
                id: search; x: 44; width: parent.width-58; height: parent.height
                focus: true; font.pixelSize: 16; color: "#fff6e9"; selectByMouse: true; clip: true
                verticalAlignment: TextInput.AlignVCenter
                onTextChanged: list.currentIndex=0
                onAccepted: if (list.count) root.launch(menu.hits[Math.max(0,list.currentIndex)].uid)
                Keys.onEscapePressed: root.expanded=false
                Keys.onDownPressed: list.incrementCurrentIndex()
                Keys.onUpPressed: list.decrementCurrentIndex()
            }
        }
        Text {
            x: 22; y: 130
            text: (menu.needle ? "НАЙДЕНО" : "ПРИЛОЖЕНИЯ")+"   /   "+list.count
            color: "#ff986f"; font.pixelSize: 11; font.letterSpacing: 1.6; font.weight: Font.DemiBold
        }
        ListView {
            id: list
            x: 12; y: 153; width: parent.width-24; height: parent.height-y-12
            clip: true; spacing: 2; keyNavigationWraps: true
            boundsBehavior: Flickable.StopAtBounds
            model: menu.hits
            delegate: Rectangle {
                required property var modelData
                required property int index
                width: list.width; height: 48; radius: 12
                color: hover.containsMouse || ListView.isCurrentItem ? "#244448" : "transparent"
                Kirigami.Icon {
                    source: modelData.glyph; width: 30; height: 30; x: 12
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    x: 56; anchors.verticalCenter: parent.verticalCenter; width: parent.width-95
                    color: "#fcf0dc"; text: modelData.label; elide: Text.ElideRight; textFormat: Text.PlainText
                    font.pixelSize: 16; font.family: "Fira Sans"
                }
                Text { visible: parent.ListView.isCurrentItem; text: "↵"; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; color: "#ffa27c"; font.pixelSize: 20 }
                MouseArea { id: hover; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.launch(parent.modelData.uid) }
            }
        }
        Text {
            anchors.centerIn: parent; width: parent.width-36; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
            visible: !list.count; color: "#a6beba"; font.pixelSize: 15
            text: root.errorText || (root.loaded ? "Ничего не найдено" : "Загрузка…")
        }
    }
}
