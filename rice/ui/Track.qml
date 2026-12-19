import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support

PlasmoidItem {
    id: root
    property string song: ""
    property date now: new Date()
    preferredRepresentation: fullRepresentation
    Timer { running: true; repeat: true; interval: 30000; onTriggered: root.now=new Date() }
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
    fullRepresentation: Item {
        Layout.minimumWidth: 112
        Layout.preferredWidth: root.song ? 248 : 182
        Layout.maximumWidth: 258
        Rectangle {
            width: Math.min(parent.width, text.implicitWidth+46); height: Math.min(28,parent.height)
            anchors.centerIn: parent
            radius: height/2; color: mouse.containsMouse && root.song ? "#385052" : "#23383b"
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
                text: root.song || root.now.toLocaleDateString(Qt.locale("ru_RU"), "ddd, d MMMM")
            }
            MouseArea {
                id: mouse; anchors.fill: parent; enabled: !!root.song; hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                onClicked: function(ev) { control.connectSource(ev.button===Qt.LeftButton ? "playerctl play-pause" : ev.button===Qt.RightButton ? "playerctl next" : "playerctl previous") }
            }
        }
    }
}
