import QtQuick
import QtQuick.Layouts
import org.kde.kworkspace as KWorkspace
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Support
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.mpris as Mpris
import org.kde.plasma.private.volume as Audio
import org.kde.plasma.private.brightnesscontrolplugin as Light

PlasmoidItem {
    id: root
    property date now: new Date()
    readonly property var ru: Qt.locale("ru_RU")
    property int offset: 0
    preferredRepresentation: compactRepresentation

    KWorkspace.SessionManagement { id: session }
    readonly property int confirmMode: KWorkspace.SessionManagement.ConfirmationMode.ForcePrompt
    property bool powerOpen: false

    Mpris.Mpris2Model { id: media }
    readonly property var player: media.currentPlayer
    readonly property bool playing: player?.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property string title: player?.track || ""
    readonly property string artist: player?.artist || ""
    readonly property string song: title ? (artist ? artist+" · " : "") + title : ""
    readonly property var sink: Audio.PreferredDevice.sink
    readonly property bool hasAudio: !!sink && sink.name !== "auto_null"
    Light.ScreenBrightnessControl { id: light }
    Instantiator {
        id: screens
        model: light.displays
        delegate: QtObject {
            required property string displayName
            required property int brightness
            required property int maxBrightness
        }
    }
    readonly property var display: screens.count > 0 ? screens.objectAt(0) : null
    readonly property bool hasLight: !!display && display.maxBrightness>0

    function playPause() {
        if (playing && player?.canPause) player.Pause()
        else if (!playing && player?.canPlay) player.Play()
    }
    function changeTrack(direction) {
        if (direction<0 && player?.canGoPrevious) player.Previous()
        if (direction>0 && player?.canGoNext) player.Next()
    }
    function setLevel(isLight,value) {
        const amount = Math.min(1,Math.max(0,value))
        if (isLight && hasLight) {
            light.setBrightness(display.displayName, Math.max(1,Math.round(display.maxBrightness*amount)))
        } else if (!isLight && hasAudio) {
            sink.volume = Math.round(Audio.PulseAudio.NormalVolume*amount)
            if (amount>0 && sink.muted) sink.muted=false
        }
    }
    readonly property string agentCommand: @AGENT_CMD@
    function openAgent(prompt) {
        // Only hex digits enter the executable data source. No prompt interpolation.
        const encoded = encodeURIComponent(prompt.trim()).replace(/%([0-9a-fA-F]{2})|./g,
            function(c,hex) { return hex || c.charCodeAt(0).toString(16).padStart(2,"0") })
        if (!/^[0-9a-fA-F]*$/.test(encoded)) return
        control.connectSource(agentCommand+(encoded ? " "+encoded : ""))
        root.expanded=false
    }
    Support.DataSource {
        id: control
        engine: "executable"
        connectedSources: []
        onNewData: function(name,data) { disconnectSource(name) }
    }
    Timer {
        running: true; repeat: true; interval: root.expanded ? 1000 : 30000
        onTriggered: root.now = new Date()
    }
    onExpandedChanged: {
        root.powerOpen = false
        if (!root.expanded) return
        root.now = new Date()
        root.offset = 0
    }
    Dialogs.FileDialog {
        id: pick
        title: "Добавить мультимедиа"
        nameFilters: ["Мультимедиа (*.mp3 *.flac *.ogg *.oga *.opus *.m4a *.wav *.aac *.mp4 *.mkv *.webm *.mov)"]
        onAccepted: {
            const path = selectedFile.toString()
            if (/^file:\/\/\//i.test(path) && /\.(mp3|flac|ogg|oga|opus|m4a|wav|aac|mp4|mkv|webm|mov)$/i.test(path))
                Qt.openUrlExternally(selectedFile)
        }
    }

    component ActionButton: Rectangle {
        id: button
        property string icon
        property string label
        property bool primary: false
        signal clicked()
        width: 36; height: width; radius: width/2
        color: primary ? (hover.containsMouse ? "#ffb490" : "#ff946d") : (hover.containsMouse ? "#365358" : "transparent")
        opacity: enabled ? 1 : 0.4
        Accessible.role: Accessible.Button
        Accessible.name: label
        Accessible.onPressAction: clicked()
        Kirigami.Icon {
            anchors.centerIn: parent; width: 19; height: 19
            source: button.icon; isMask: true
            color: button.primary ? "#0b191e" : "#fff1db"
        }
        MouseArea {
            id: hover; anchors.fill: parent; hoverEnabled: true
            cursorShape: Qt.PointingHandCursor; onClicked: button.clicked()
        }
    }
    component HubButton: Controls.AbstractButton {
        id: tile
        required property string glyph
        property bool compact: false
        property bool warm: false
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        padding: 0
        opacity: enabled ? 1 : 0.46
        Accessible.name: text
        background: Rectangle {
            radius: tile.compact ? 18 : 13
            color: tile.warm ? (tile.hovered || tile.down ? "#744637" : "#4b322e")
                             : (tile.hovered || tile.down ? "#365358" : "#1d383c")
            border.color: tile.visualFocus ? "#85d9c2" : "transparent"
        }
        contentItem: Item {
            Kirigami.Icon {
                id: emblem
                x: tile.compact ? (parent.width-width)/2 : 12
                y: (parent.height-height)/2 - (tile.compact ? 9 : 0)
                width: tile.compact ? 22 : 20; height: width
                source: tile.glyph; isMask: true
                color: tile.warm ? "#ffad85" : "#8addc5"
            }
            Text {
                x: tile.compact ? 2 : 41
                width: parent.width-x-(tile.compact ? 2 : 6)
                y: tile.compact ? emblem.y+emblem.height+3 : (parent.height-height)/2
                text: tile.text; color: tile.warm ? "#ffb18c" : "#fff1db"
                horizontalAlignment: tile.compact ? Text.AlignHCenter : Text.AlignLeft
                font.family: "Fira Sans"; font.pixelSize: tile.compact ? 12 : 15
                fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10
                font.weight: Font.Medium
            }
        }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }
    component Level: Item {
        id: level
        property bool lightMode: false
        readonly property bool available: lightMode ? root.hasLight : root.hasAudio
        readonly property real value: !available ? 0 : lightMode ?
            root.display.brightness/root.display.maxBrightness :
            root.sink.muted ? 0 : Math.min(1,root.sink.volume/Audio.PulseAudio.NormalVolume)
        readonly property color tint: lightMode ? "#ffbc83" : "#85d9c2"
        readonly property string title: lightMode ? "Яркость" : "Громкость"
        readonly property int percent: Math.round(100*(drag.pressed ? drag.pending : value))
        Accessible.role: Accessible.Slider
        Accessible.name: title
        Accessible.onIncreaseAction: root.setLevel(lightMode,value+0.05)
        Accessible.onDecreaseAction: root.setLevel(lightMode,value-0.05)
        Rectangle {
            id: rail
            width: parent.width; height: parent.height; radius: 22
            color: "#1d383c"
            // Keep the same rounded outline even for very small fills. A plain
            // Item.clip cuts a rectangle, so clip the paint to the actual rail.
            Canvas {
                anchors.fill: parent
                property real fraction: Math.max(0,Math.min(1,level.percent/100))
                onFractionChanged: requestPaint()
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                onPaint: {
                    const ctx = getContext("2d")
                    ctx.clearRect(0,0,width,height)
                    const h = height*fraction
                    if (h<=0) return
                    const r = Math.min(rail.radius,width/2,height/2)
                    ctx.save()
                    ctx.beginPath()
                    ctx.roundedRect(0,0,width,height,r,r)
                    ctx.clip()
                    ctx.beginPath()
                    const cap = Math.min(r,h/2)
                    ctx.roundedRect(0,height-h,width,h,cap,cap)
                    ctx.fillStyle = level.tint
                    ctx.fill()
                    ctx.restore()
                }
            }
            Text {
                y: 10; anchors.horizontalCenter: parent.horizontalCenter
                text: level.available ? level.percent+"%" : "—"
                color: level.percent>80 ? "#0b191e" : "#fff1db"
                font.family: "Fira Sans"; font.pixelSize: 13; font.weight: Font.DemiBold
            }
            Kirigami.Icon {
                width: 24; height: 24; anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom; anchors.bottomMargin: 12
                source: level.lightMode ? "brightness-high-symbolic" : level.percent===0 ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"
                isMask: true; color: level.percent>14 ? "#0b191e" : "#fff1db"
            }
            MouseArea {
                id: drag
                anchors.fill: parent; hoverEnabled: true; preventStealing: true
                property real pending: 0
                cursorShape: level.available ? Qt.PointingHandCursor : Qt.ForbiddenCursor
                function moveTo(y) {
                    pending=Math.max(0,Math.min(1,1-y/height))
                    if (level.available) root.setLevel(level.lightMode,pending)
                }
                onPressed: function(e) { if (level.available) moveTo(e.y); else e.accepted=false }
                onPositionChanged: function(e) { if (pressed) moveTo(e.y) }
                onWheel: function(e) { if (level.available) root.setLevel(level.lightMode,level.value+0.05*Math.sign(e.angleDelta.y)) }
            }
            Controls.ToolTip.visible: drag.containsMouse && !drag.pressed
            Controls.ToolTip.delay: 500
            Controls.ToolTip.text: level.title+(level.available ? "" : " — недоступно")
        }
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
                        if (ev.button===Qt.LeftButton) root.playPause()
                        else root.changeTrack(ev.button===Qt.RightButton ? 1 : -1)
                    }
                }
            }
        }
    }
    fullRepresentation: Rectangle {
        id: popup
        Layout.preferredWidth: 510
        Layout.preferredHeight: 334
        Layout.minimumWidth: 425
        Layout.minimumHeight: 315
        color: "#102427"; radius: 15
        readonly property int split: Math.round(width * 0.445)
        function backToControls() {
            root.powerOpen=false
            powerTile.forceActiveFocus()
        }
        Keys.onEscapePressed: {
            if (root.powerOpen) backToControls()
            else root.expanded=false
        }
        Item {
            id: center
            visible: !root.powerOpen
            x: 12; y: 12; width: popup.split-24; height: popup.height-24
            Rectangle {
                id: card
                width: parent.width; height: 103; radius: 18; color: "#1b363a"
                Rectangle {
                    id: art
                    x: 11; y: 10; width: 40; height: width; radius: 12; color: "#2c5151"
                    Kirigami.Icon {
                        anchors.centerIn: parent; width: 23; height: width
                        source: root.player ? "audio-x-generic" : "list-add"
                        color: "#92dfc8"; isMask: true
                    }
                }
                Text {
                    x: 59; y: root.player ? 11 : 9; width: parent.width-x-8
                    height: root.player ? 20 : 42; verticalAlignment: Text.AlignVCenter
                    text: root.player ? (root.title || root.player.identity || "Мультимедиа") : "Добавить\nмультимедиа"
                    font.family: "Fira Sans"; font.pixelSize: 15; font.weight: Font.DemiBold
                    textFormat: Text.PlainText; elide: Text.ElideRight; color: "#fff1db"
                }
                Text {
                    x: 59; y: 31; width: parent.width-x-8; visible: !!root.player
                    text: root.artist || root.player?.identity || ""; textFormat: Text.PlainText
                    font.family: "Fira Sans"; font.pixelSize: 13; color: "#a2c8c1"; elide: Text.ElideRight
                }
                MouseArea {
                    width: parent.width; height: 53
                    cursorShape: Qt.PointingHandCursor
                    onClicked: pick.open()
                }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter; y: 56; spacing: Math.min(16,(card.width-116)/2)
                    ActionButton {
                        icon: "media-skip-backward-symbolic"; label: "Предыдущий трек"
                        enabled: root.player?.canGoPrevious ?? false
                        onClicked: root.changeTrack(-1)
                    }
                    ActionButton {
                        icon: root.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
                        label: root.playing ? "Пауза" : "Воспроизвести"
                        primary: true
                        enabled: !root.player || (root.playing ? root.player.canPause : root.player.canPlay)
                        onClicked: root.player ? root.playPause() : pick.open()
                    }
                    ActionButton {
                        icon: "media-skip-forward-symbolic"; label: "Следующий трек"
                        enabled: root.player?.canGoNext ?? false
                        onClicked: root.changeTrack(1)
                    }
                }
            }
            Row {
                y: 113; width: parent.width; height: parent.height-y-52; spacing: 9
                Level { lightMode: true; width: Math.floor((parent.width-18)/3); height: parent.height }
                Level { width: Math.floor((parent.width-18)/3); height: parent.height }
                Column {
                    width: Math.floor((parent.width-18)/3); height: parent.height; spacing: 9
                    HubButton {
                        width: parent.width; height: (parent.height-parent.spacing)/2
                        glyph: "edit-paste"; text: "Буфер"; compact: true
                        Accessible.name: "Буфер обмена"
                        onClicked: {
                            root.expanded=false
                            control.connectSource("qdbus6 org.kde.klipper /klipper org.kde.klipper.klipper.showKlipperPopupMenu")
                        }
                    }
                    HubButton {
                        id: powerTile
                        width: parent.width; height: (parent.height-parent.spacing)/2
                        glyph: "system-shutdown"; text: "Питание"; compact: true; warm: true
                        onClicked: {
                            root.powerOpen=true
                            backButton.forceActiveFocus()
                        }
                    }
                }
            }
            Rectangle {
                width: parent.width; height: 42; anchors.bottom: parent.bottom; radius: 14
                color: "#182f34"; border.width: 1; border.color: prompt.activeFocus ? "#86d9c1" : "#345357"
                Text {
                    x: 10; anchors.verticalCenter: parent.verticalCenter; text: ">_"
                    color: "#83daba"; font.family: "JetBrains Mono"; font.pixelSize: 14
                }
                Text {
                    anchors.fill: prompt; verticalAlignment: Text.AlignVCenter
                    text: "OpenCode"; color: "#cfddd6"; font.pixelSize: 14; font.family: "Fira Sans"
                    visible: !prompt.text && !prompt.preeditText
                }
                TextInput {
                    id: prompt
                    x: 34; width: parent.width-71; height: parent.height; clip: true
                    font.family: "Fira Sans"; font.pixelSize: 14; color: "#fff1db"
                    maximumLength: 2048; selectByMouse: true; verticalAlignment: Text.AlignVCenter
                    Accessible.name: "Запрос OpenCode"
                    onAccepted: { root.openAgent(text); clear() }
                }
                ActionButton {
                    width: 28; anchors.right: parent.right; anchors.rightMargin: 6
                    anchors.verticalCenter: parent.verticalCenter
                    primary: true; label: "Открыть OpenCode"; icon: "go-up"
                    onClicked: { root.openAgent(prompt.text); prompt.clear() }
                }
            }
        }
        Column {
            id: powerMenu
            anchors.fill: center
            visible: root.powerOpen
            spacing: 7
            readonly property real rowHeight: (height-40-5*spacing)/5
            Item {
                width: parent.width; height: 40
                ActionButton {
                    id: backButton
                    anchors.verticalCenter: parent.verticalCenter
                    icon: "go-previous"; label: "Назад"
                    activeFocusOnTab: true
                    Keys.onReturnPressed: clicked()
                    Keys.onSpacePressed: clicked()
                    onClicked: popup.backToControls()
                }
                Text {
                    anchors.centerIn: parent
                    text: "Питание"; color: "#fff1db"
                    font.family: "Fira Sans"; font.pixelSize: 18; font.weight: Font.DemiBold
                }
            }
            HubButton {
                width: parent.width; height: powerMenu.rowHeight
                glyph: "system-lock-screen"; text: "Заблокировать"
                enabled: session.canLock
                onClicked: { session.lock(); root.expanded=false }
            }
            HubButton {
                width: parent.width; height: powerMenu.rowHeight
                glyph: "system-suspend"; text: "Спящий режим"
                enabled: session.canSuspend
                onClicked: { session.suspend(); root.expanded=false }
            }
            HubButton {
                width: parent.width; height: powerMenu.rowHeight
                glyph: "system-log-out"; text: "Выйти из сеанса…"
                enabled: session.canLogout && root.confirmMode===1
                onClicked: { session.requestLogout(root.confirmMode); root.expanded=false }
            }
            HubButton {
                width: parent.width; height: powerMenu.rowHeight
                glyph: "system-reboot"; text: "Перезагрузить…"
                enabled: session.canReboot && root.confirmMode===1
                onClicked: { session.requestReboot(root.confirmMode); root.expanded=false }
            }
            HubButton {
                width: parent.width; height: powerMenu.rowHeight
                glyph: "system-shutdown"; text: "Выключить…"; warm: true
                enabled: session.canShutdown && root.confirmMode===1
                onClicked: { session.requestShutdown(root.confirmMode); root.expanded=false }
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
