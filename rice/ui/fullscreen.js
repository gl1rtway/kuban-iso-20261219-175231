// A fullscreen client keeps its fullscreen state and gets the space below the
// Plavni bar. Don't change maximization, decorations or keyboard shortcuts.
const pending = new Set()
const timer = new QTimer()
timer.singleShot = true
timer.interval = 90

function fit(win) {
    if (!win || win.deleted || !win.fullScreen || !win.normalWindow) return
    const full = workspace.clientArea(KWin.FullScreenArea, win)
    const area = workspace.clientArea(KWin.MaximizeArea, win)
    const reserved = area.y - full.y
    if (reserved <= 0 || reserved > full.height / 4) return
    const hasBar = workspace.windowList().some(p => {
        if (!p.dock || p.deleted || p.output !== win.output || !String(p.resourceClass).includes("plasmashell")) return false
        const g = p.frameGeometry
        return g.width > full.width / 2 && g.y >= full.y - 1 && g.y < area.y
    })
    if (!hasBar) return
    const target = workspace.clientArea(KWin.FullScreenArea, win)
    target.y = area.y
    target.height = full.height - reserved
    win.frameGeometry = target
}

timer.timeout.connect(function () {
    const batch = Array.from(pending)
    pending.clear()
    for (const w of batch) fit(w)
})
function watch(win) {
    if (!win.normalWindow) return
    function schedule() {
        if (win.fullScreen) {
            pending.add(win)
            timer.start()
        } else {
            pending.delete(win)
        }
    }
    win.fullScreenChanged.connect(schedule)
    win.outputChanged.connect(schedule)
    schedule()
}
workspace.windowAdded.connect(watch)
workspace.windowRemoved.connect(w => pending.delete(w))
workspace.windowList().forEach(watch)
