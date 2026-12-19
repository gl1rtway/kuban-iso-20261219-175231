import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support

PlasmoidItem {
    id: root
    property int cpu: 0
    property int ram: 0
    property double totalPrev: 0
    property double idlePrev: 0
    preferredRepresentation: fullRepresentation
    Support.DataSource {
        engine: "executable"
        connectedSources: ["head -n 1 /proc/stat && head -n 3 /proc/meminfo"]
        interval: 4000
        onNewData: function(name, data) {
            const lines = (data.stdout || "").split("\n")
            if (lines.length<4) return
            const ticks=lines[0].trim().split(/\s+/).slice(1,9).map(Number)
            const total=ticks.reduce((a,b)=>a+b,0), idle=ticks[3]+ticks[4]
            if (root.totalPrev && total>root.totalPrev)
                root.cpu=Math.min(100,Math.max(0,Math.round(100*(1-(idle-root.idlePrev)/(total-root.totalPrev)))))
            root.totalPrev=total
            root.idlePrev=idle
            const all=/MemTotal:\s+(\d+)/.exec(data.stdout)
            const avail=/MemAvailable:\s+(\d+)/.exec(data.stdout)
            if (all && avail) root.ram=Math.round(100*(1-avail[1]/all[1]))
        }
    }
    fullRepresentation: Item {
        Layout.minimumWidth: 154
        Layout.preferredWidth: 154
        Layout.maximumWidth: 154
        Row {
            anchors.centerIn: parent; spacing: 13
            Repeater {
                model: 2
                delegate: Row {
                    required property int index
                    spacing: 6
                    property int amount: index===0 ? root.cpu : root.ram
                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter; width: 5; height: 16
                        radius: 2; color: "#465659"
                        Rectangle {
                            width: parent.width; anchors.bottom: parent.bottom
                            radius: 2; height: Math.max(3,parent.height*parent.parent.amount/100)
                            color: index===0 ? "#ff906b" : "#7ddac1"
                            Behavior on height { NumberAnimation { duration: 320 } }
                        }
                    }
                    Text {
                        font.family: "JetBrains Mono"; font.weight: Font.Medium; font.pixelSize: 12
                        text: (index===0 ? "CPU " : "RAM ") + parent.amount + "%"
                        color: "#f9ecda"; anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }
        }
    }
}
