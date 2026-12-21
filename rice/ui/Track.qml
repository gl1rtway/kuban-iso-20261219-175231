import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    property string song: ""
    property date now: new Date()
    readonly property string catalogCommand: @APP_CMD@
    property var apps: []
    readonly property var ru: Qt.locale("ru_RU")
    property int offset: 0
    preferredRepresentation: compactRepresentation

    Timer {
        running: true; repeat: true; interval: root.expanded ? 1000 : 30000
        onTriggered: root.now = new Date()
    }
    onExpandedChanged: if (root.expanded) {
        root.now = new Date()
        root.offset = 0
        catalog.connectSource(root.catalogCommand)
    }
    Support.DataSource {
        id: catalog
        engine: "executable"
        connectedSources: []
        onNewData: function(name,data) {
            disconnectSource(name)
            if (name !== root.catalogCommand) return
            try { root.apps = JSON.parse(data.stdout) } catch (e) { root.apps = [] }
        }
    }
    function launch(uid) {
        if (!/^[a-zA-Z0-9_.+-]+\.desktop$/.test(uid)) return
        catalog.connectSource(root.catalogCommand + " " + uid)
        root.expanded = false
    }
    Support.DataSource {
        engine: "executable"
        connectedSources: ["playerctl metadata --format '{{artist}} · {{title}}'"]
        interval: 5000
        onNewData: function(name,data) { root.song=(data.stdout || "").trim().replace(/^·\s*|\s*·$/g,"") }
    }
    Support.DataSource {
        id: control
        engine: "executable"
        connectedSources: []
        onNewData: function(name,data) {disconnectSource(name)}
    }
    compactRepresentation: Item {
        Layout.minimumWidth: 112
        Layout.preferredWidth: root.song ? 248 : 182
        Layout.maximumWidth: 258
        Rectangle {
            width: Math.min(parent.width, text.implicitWidth+46); height: Math.min(28,parent.height)
            anchors.centerIn: parent
            radius: height/2; color: mouse.containsMouse || root.expanded ? "#385052" : "#23383b"
            Row {
                x: 12; anchors.verticalCenter: parent.verticalCenter
                spacing: 2
                Repeater {
                    model: [6,13,9,5]
                    Rectangle { required property int modelData; anchors.verticalCenter: parent.verticalCenter; width: 2; height: modelData; radius: 1; color: root.song ? "#ff9872" : "#89dbbc" }
                }
            }
            Text {
                id: text
                x: 33; width: parent.width-42; anchors.verticalCenter: parent.verticalCenter
                color: "#ffe9d0"; font.pixelSize: 13; font.family: "Fira Sans"
                elide: Text.ElideRight; textFormat: Text.PlainText
                text: root.song || root.now.toLocaleDateString(root.ru, "ddd, d MMMM")
            }
            MouseArea {
                id: mouse; anchors.fill: parent; hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                acceptedButtons: root.song ? Qt.LeftButton | Qt.RightButton | Qt.MiddleButton : Qt.LeftButton
                onClicked: function(ev) {
                    if (ev.button === Qt.LeftButton && (!root.song || ev.x >= 32)) {
                        root.expanded = !root.expanded
                    } else if (root.song) {
                        control.connectSource(ev.button===Qt.LeftButton ? "playerctl play-pause" : ev.button===Qt.RightButton ? "playerctl next" : "playerctl previous")
                    }
                }
            }
        }
    }
    fullRepresentation: Rectangle {
        id: popup
        Layout.preferredWidth: 446
        Layout.preferredHeight: 330
        Layout.minimumWidth: 360
        Layout.minimumHeight: 300
        color: "#102427"; radius: 15
        readonly property int split: Math.round(width * 0.38)
        Keys.onEscapePressed: root.expanded = false
        ListView {
            id: apps
            x: 9; y: 10; width: popup.split - 18; height: popup.height - 20
            model: root.apps
            spacing: 4
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            onVisibleChanged: if (visible) positionViewAtBeginning()
            delegate: Rectangle {
                required property var modelData
                width: apps.width; height: 35; radius: 9
                color: hit.containsMouse ? "#315254" : "#1b3438"
                Kirigami.Icon {
                    x: 9; width: 22; height: 22
                    anchors.verticalCenter: parent.verticalCenter
                    source: modelData.glyph
                }
                Text {
                    x: 39; width: parent.width-46
                    anchors.verticalCenter: parent.verticalCenter
                    color: "#fff1db"; text: modelData.label; textFormat: Text.PlainText
                    elide: Text.ElideRight; font.pixelSize: 14; font.family: "Fira Sans"
                }
                MouseArea {
                    id: hit; anchors.fill: parent; hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.launch(parent.modelData.uid)
                }
            }
        }
        Rectangle { x: popup.split; y: 11; width: 1; height: popup.height-22; color: "#2a484b" }
        Item {
            id: cal
            x: popup.split+12; width: popup.width-x-12; height: popup.height
            readonly property date first: new Date(root.now.getFullYear(),root.now.getMonth()+root.offset,1,12)
            readonly property int start: (first.getDay()+6)%7
            readonly property int days: new Date(first.getFullYear(),first.getMonth()+1,0,12).getDate()
            readonly property string month: root.ru.standaloneMonthName(first.getMonth()) + " " + first.getFullYear()
            Text {
                y: 10; anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(root.now,"HH:mm"); color: "#fff1db"
                font.family: "Montserrat"; font.pixelSize: 34; font.weight: Font.Medium
            }
            Text {
                y: 55; width: parent.width; horizontalAlignment: Text.AlignHCenter
                text: root.now.toLocaleDateString(root.ru,"dddd, d MMMM yyyy")
                font.family: "Fira Sans"; font.pixelSize: 14
                minimumPixelSize: 11; fontSizeMode: Text.HorizontalFit
                color: "#a1dcca"
            }
            Text {
                y: 88; anchors.horizontalCenter: parent.horizontalCenter
                text: cal.month.charAt(0).toUpperCase()+cal.month.slice(1)
                font.family: "Fira Sans"; font.pixelSize: 16; font.weight: Font.DemiBold
                color: "#fff1db"
            }
            Repeater {
                model: 2
                delegate: Rectangle {
                    required property int index
                    x: index ? cal.width-32 : 0; y: 82; width: 32; height: 30
                    color: nav.containsMouse ? "#28464a" : "transparent"
                    radius: 9
                    Text { anchors.centerIn: parent; text: parent.index ? "›" : "‹"; font.pixelSize: 24; color: "#83daba" }
                    MouseArea {
                        id: nav; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.offset += parent.index ? 1 : -1
                    }
                }
            }
            Grid {
                y: 115; columns: 7
                Repeater {
                    model: ["Пн","Вт","Ср","Чт","Пт","Сб","Вс"]
                    delegate: Text {
                        required property string modelData
                        width: cal.width/7; height: 24
                        text: modelData; font.family: "Fira Sans"; font.pixelSize: 12; color: "#96c6bf"
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }
                }
                Repeater {
                    model: 42
                    delegate: Item {
                        required property int index
                        readonly property int day: index-cal.start+1
                        readonly property bool today: root.offset===0 && day===root.now.getDate()
                        width: cal.width/7; height: (cal.height-149)/6
                        Rectangle {
                            anchors.centerIn: parent; width: Math.min(parent.height-2,parent.width-2); height: width
                            visible: parent.today; radius: width/2; color: "#ff946d"
                        }
                        Text {
                            anchors.centerIn: parent
                            text: parent.day>=1 && parent.day<=cal.days ? parent.day : ""
                            font.family: "Fira Sans"; font.pixelSize: 14
                            font.weight: parent.today ? Font.Bold : Font.Normal
                            color: parent.today ? "#0b191e" : parent.index%7>=5 ? "#ffc1a1" : "#fff1db"
                        }
                    }
                }
            }
        }
    }
}
