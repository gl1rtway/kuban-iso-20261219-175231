import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: page
    property date now: new Date()
    readonly property real unit: Math.min(width / 1600, height / 900)
    Timer {
        interval: 1200; running: page.visible; repeat: true
        onTriggered: {
            const stamp = new Date()
            if (stamp.getMinutes() !== page.now.getMinutes() || stamp.getHours() !== page.now.getHours())
                page.now = stamp
        }
    }
    Rectangle { anchors.fill: parent; color: "#06272c" }
    Image {
        anchors.fill: parent
        source: "delta.jpg"
        fillMode: Image.PreserveAspectCrop
        smooth: true
    }
    Column {
        x: Math.round(page.width * 0.119)
        y: Math.round(page.height * 0.142)
        spacing: Math.round(page.unit * 6)
        Row {
            height: page.unit * 26
            spacing: page.unit * 12
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: page.unit*38; height: Math.max(2,3*page.unit); radius: 2; color: "#ff805c" }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: page.now.toLocaleDateString(Qt.locale("ru_RU"), "dddd").toLocaleUpperCase()
                font.family: "Montserrat"; font.weight: Font.DemiBold
                font.pixelSize: Math.max(10,page.unit*16); font.letterSpacing: page.unit*4
                color: "#ffe4bc"
            }
        }
        Text {
            height: page.unit * 113
            verticalAlignment: Text.AlignVCenter
            text: Qt.formatTime(page.now, "HH:mm")
            font.family: "Montserrat"; font.weight: Font.Medium
            font.letterSpacing: -5*page.unit
            font.pixelSize: Math.round(120 * page.unit)
            color: "#fff5e4"
        }
        Text {
            x: page.unit * 5
            text: page.now.toLocaleDateString(Qt.locale("ru_RU"), "d MMMM yyyy")
            font.family: "Fira Sans"; font.weight: Font.Normal
            font.pixelSize: Math.max(12, page.unit*23); font.letterSpacing: page.unit*1.0
            color: "#c7e4dc"
        }
    }
}
