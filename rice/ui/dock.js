// Update the existing pair in place. Do not replace panels or touch pinned apps.
(function () {
    const all = panels()
    const bars = all.filter(p => p.location === "top" &&
        p.widgets().some(w => w.type === "os.kuban.plavni.launcher"))
    if (bars.length !== 1) throw Error("Не найдена единственная верхняя панель Плавней")
    const top = bars[0]
    const docks = all.filter(p => p.screen === top.screen && p.location === "bottom" &&
        p.lengthMode === "fit" && p.widgets().some(w => w.type === "org.kde.plasma.icontasks"))
    if (docks.length !== 1) throw Error("Не найден единственный нижний док Плавней")
    const dock = docks[0]
    @UPDATE@
    print("PLAVNI=" + JSON.stringify({top: top.id, dock: dock.id, upper: top.hiding, lower: dock.hiding}))
})()
