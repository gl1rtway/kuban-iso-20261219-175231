    const tasks = dock.widgets().filter(w => w.type === "org.kde.plasma.icontasks")
    if (tasks.length !== 1) throw Error("Не найден единственный список задач")
    const task = tasks[0]
    task.currentConfigGroup = ["General"]
    const raw = task.readConfig("launchers", [])
    const old = Array.isArray(raw) ? raw.map(String) : String(raw || "").split(",").filter(Boolean)
    const app = "applications:com.mitchellh.ghostty.desktop"
    const matches = (url, name) => url === "applications:"+name+".desktop" ||
        url.endsWith("/applications/"+name+".desktop")
    const pins = old.slice()
    if (!old.some(x=>matches(x, "com.mitchellh.ghostty"))) {
        const index = old.findIndex(x=>matches(x, "org.kde.konsole"))
        if (index >= 0) pins[index] = app
        else pins.push(app)
        task.writeConfig("launchers",pins)
    }
    print("PINS="+JSON.stringify({before:old, after:pins}))
    return
