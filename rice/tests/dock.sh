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
def delta(a,b,box):
    first,second=[samples(n,*box) for n in (a,b)]
    return sum(abs(x-y) for x,y in zip(first,second))/len(first)
for name in ['maximized','fullscreen','leavefull','restored']:
    top=delta('terminal',name,(18,9,106,28))
    bottom=delta('terminal',name,(400,830,800,65))
    print(name,'top and dock changes',top,bottom)
    assert top<18 and (bottom<10 if name=='restored' else bottom>14)
PY
