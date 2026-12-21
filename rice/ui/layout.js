(function () {
    const old = panels().filter(p => p.screen === 0)
    const space = desktopsForActivity(currentActivity()).filter(d => d.screen === 0)[0]
    if (!space) throw Error("No desktop on screen 0")
    function bar(location, height, length) {
        const p = new Panel
        p.screen = 0
        p.location = location
        p.height = height
        p.alignment = "center"
        p.floating = true
        p.lengthMode = length
        return p
    }
    function add(panel, name) {
        const a = panel.addWidget(name)
        if (!a || a.type !== name) throw Error("Missing widget " + name)
        a.currentConfigGroup = ["General"]
        return a
    }
    const upper = bar("top", 40, "fill")
    upper.hiding = "none"
    const menu = add(upper, "os.kuban.plavni.launcher")
    add(upper, "org.kde.plasma.pager")
    add(upper, "org.kde.plasma.panelspacer")
    add(upper, "os.kuban.plavni.track")
    add(upper, "org.kde.plasma.panelspacer")
    add(upper, "os.kuban.plavni.pulse")
    add(upper, "org.kde.plasma.systemtray")
    const clock = add(upper, "org.kde.plasma.digitalclock")
    clock.writeConfig("showDate", false)
    clock.writeConfig("use24hFormat", 2)
    const dock = bar("bottom", 66, "fit")
    dock.hiding = "dodgewindows"
    const icons = add(dock, "org.kde.plasma.icontasks")
    icons.writeConfig("launchers", @PINS@)
    icons.writeConfig("showOnlyCurrentDesktop", true)
    icons.writeConfig("showOnlyCurrentScreen", true)
    space.wallpaperPlugin = "os.kuban.plavni.sky"
    old.forEach(p => p.remove())
    print("PLAVNI=" + JSON.stringify({top: upper.id, dock: dock.id, menu: menu.id}))
})()
