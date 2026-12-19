import QtQuick

Rectangle {
    id: screen
    property int stage: 0
    color: "#091b20"
    Column {
        anchors.centerIn: parent
        spacing: 26
        Image {
            width: 96; height: 96
            sourceSize: Qt.size(192,192)
            source: "sun.svg"
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Text {
            text: "КУБАНЬ"
            font.family: "Montserrat"; font.letterSpacing: 9
            font.weight: Font.DemiBold; font.pixelSize: 27
            color: "#ffe7c6"
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Rectangle {
            width: 169; height: 3; radius: 1.5; color: "#27474c"
            anchors.horizontalCenter: parent.horizontalCenter
            Rectangle {
                height: parent.height; radius: 1.5; color: "#85dfc5"
                width: parent.width * Math.min(1,(screen.stage+1)/6)
                Behavior on width { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
            }
        }
    }
}
