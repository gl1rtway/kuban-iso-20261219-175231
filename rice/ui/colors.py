import json
THEME="Plavni"
soil, window, raised = "#0B191E", "#11262B", "#20393E"
cream, muted, wheat = "#FFF1DB", "#BBC4B4", "#FF946D"
clay, sky, leaf, wine, pink = "#FFC572", "#8BDBDE", "#83DABA", "#712D42", "#FFA0AA"

def rgb(color):
    return ",".join(map(str,bytes.fromhex(color[1:])))

def scheme():
    lines = ["[General]", "Name=Plavni", "ColorScheme="+THEME, "shadeSortColumn=true",
             "", "[KDE]", "contrast=4", "", "[ColorEffects:Inactive]", "Enable=false",
             "ChangeSelectionColor=false", "", "[ColorEffects:Disabled]", "Enable=true",
             "Color=56,56,56", "ColorAmount=0", "ColorEffect=0", "ContrastAmount=0.60",
             "ContrastEffect=1", "IntensityAmount=0.1", "IntensityEffect=2"]
    groups = {"Window":(window,raised),"View":(soil,window),"Button":(raised,window),
              "Selection":(wheat,"#E9A64B"),"Tooltip":(raised,window),
              "Complementary":("#163036",window),"Header":("#163036",wine),
              "Header][Inactive":(window,raised)}
    for name,(bg,alt) in groups.items():
        sel = name=="Selection"
        values = dict(BackgroundNormal=bg, BackgroundAlternate=alt,
            ForegroundNormal=soil if sel else cream, ForegroundInactive="#473723" if sel else muted,
            ForegroundActive=wine if sel else wheat, ForegroundLink="#143845" if sel else sky,
            ForegroundVisited=wine if sel else "#DEACD2", ForegroundPositive="#173C21" if sel else leaf,
            ForegroundNeutral="#523018" if sel else clay, ForegroundNegative="#64152B" if sel else pink,
            DecorationFocus=wine if sel else wheat, DecorationHover=soil if sel else clay)
        lines += ["","[Colors:"+name+"]"]+[k+"="+rgb(v) for k,v in values.items()]
    lines += ["","[WM]", "activeBackground="+rgb("#163036"),"activeForeground="+rgb(cream),
              "inactiveBackground="+rgb(window),"inactiveForeground="+rgb(muted),
              "activeBlend="+rgb(wine),"inactiveBlend="+rgb(raised)]
    return "\n".join(lines)+"\n"

def terminal():
    normal = ["#52635B",pink,leaf,wheat,sky,"#DAA3D0","#78CDC0",cream]
    bright = ["#82988A","#FFB6AE","#B6E4A2","#FFDB87","#AFE5F8","#EEC0E0","#ABEEE0","#FFFBF0"]
    lines = ["[General]","Description=Plavni","Opacity=1","Blur=false"]
    for suffix,palette in [("",normal),("Intense",bright),("Faint",normal)]:
        for key,c in [("Background",soil),("Foreground",cream)]+[("Color"+str(i),v) for i,v in enumerate(palette)]:
            lines += ["","["+key+suffix+"]","Color="+rgb(c)]
    return "\n".join(lines)+"\n"

PROFILE = """[General]
Name=Plavni
Command=@SHELL@
Parent=FALLBACK/

[Appearance]
ColorScheme=Plavni
Font=JetBrains Mono,11,-1,5,50,0,0,0,0,0
"""

def fetch():
    art = r"""$1         .-.
$1     .-. /|\ .-.
$1    (   ' | '   )
$1  .--.  $2.:::.  $1.--.
$1 (---- $2:@@@@@: $1----)
$1  '--'  $2':::'  $1'--'
$1    (   . | .   )
$1     '-' \|/ '-'
$3          |
$3     .--. |  .--.
$3      '--\|/--'
$3          |"""
    obj = {"logo":{"type":"data","source":art,"color":{"1":wheat,"2":clay,"3":leaf},"padding":{"right":3}},
           "display":{"separator":"  ","color":{"keys":wheat,"output":cream,"title":sky}},
           "modules":["title","separator",{"type":"os","key":"Система"},{"type":"kernel","key":"Ядро"},
                      {"type":"de","key":"Среда","keyColor":sky},{"type":"wm","key":"Окна","keyColor":sky},
                      {"type":"terminal","key":"Терминал"},{"type":"cpu","key":"CPU","keyColor":leaf},
                      {"type":"gpu","key":"GPU","keyColor":leaf},{"type":"memory","key":"Память","keyColor":leaf},
                      {"type":"uptime","key":"В работе","keyColor":clay},"colors"]}
    return json.dumps(obj,ensure_ascii=False,indent=2)+"\n"

