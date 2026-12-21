# Sourced by session.sh inside a disposable KWin Wayland session.
window_action() {
    local id
    cat > "$HOME/$1.js" <<JS
const client = workspace.windowList().find(w => w.normalWindow && String(w.resourceClass).includes("konsole"))
if (client) { $2 }
JS
    id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$HOME/$1.js" "$1")
    qdbus6 org.kde.KWin /Scripting/Script"$id" org.kde.kwin.Script.run
    sleep 3
    capture "$1"
}
window_action maximized 'client.setMaximize(true,true)'
window_action fullscreen 'client.fullScreen=true'
window_action leavefull 'client.fullScreen=false'
window_action restored 'client.setMaximize(false,false)'
python - <<'PY'
import subprocess
def samples(name,x,y,w,h):
    return subprocess.check_output(['magick','/shots/'+name+'.jpg','-crop',f'{w}x{h}+{x}+{y}','+repage','-depth','8','rgb:-'])
def pixels(name,box):
    data=samples(name,*box)
    return zip(data[::3],data[1::3],data[2::3])
for name in ['terminal','maximized','fullscreen','leavefull','restored']:
    # The floating panel moves up when a window reaches the screen edge.
    # Look for its orange emblem and light title across both possible positions.
    logo=sum(r>175 and 55<g<190 and r-b>80 for r,g,b in pixels(name,(14,0,40,48)))
    title=sum(min(p)>155 for p in pixels(name,(55,0,80,48)))
    icons=sum(max(p)>150 for p in pixels(name,(400,830,800,65)))
    print(name,'panel emblem, title and dock pixels',logo,title,icons)
    assert logo>45 and title>80
    assert icons>1500 if name in ('terminal','restored') else icons<250
PY
