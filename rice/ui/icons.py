"""Original Kuban glyphs. A dark enamel tile, coloured silhouettes and one accent."""
from math import cos,sin,pi
def svg(payload,size=64):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">{payload}</svg>'

def tile(color,draw):
    return svg(f"""<defs><linearGradient id="enamel" x1="0" y1="0" x2=".35" y2="1">
<stop stop-color="{color}"/><stop offset="1" stop-color="#172b31"/></linearGradient></defs>
<rect x="3" y="4" width="58" height="58" rx="18" fill="#061114"/>
<rect x="3" y="2" width="58" height="58" rx="18" fill="url(#enamel)" stroke="{color}" stroke-width="1.6"/>
<rect x="4" y="3" width="56" height="56" rx="17" fill="#081b22" opacity=".79"/>
<g fill="{color}" stroke-linejoin="round" stroke-linecap="round">{draw}</g>""")

folder=tile('#ffb36a','<path d="M11 19Q11 16 15 16H26L32 22H48Q52 22 52 26V43Q52 48 47 48H16Q11 48 11 43Z" fill="#e67450"/><path d="M15 25H49V42H15Z" fill="#ffe3ad"/><path d="M10 30Q10 28 14 28H51Q54 28 53 31L51 45Q50 48 46 48H16Q13 48 12 45Z"/><path stroke="#893e35" stroke-width="2.5" d="M38 35H45"/>')
shell=tile('#87e0c4','<path d="m16 20 13 11-13 11M33 43h14" fill="none" stroke="#87e0c4" stroke-width="5"/><circle cx="46" cy="19" r="3" fill="#ff9664"/>')
web=tile('#ff8864','<circle cx="32" cy="31" r="18" stroke="#ff916a" stroke-width="3.5" fill="none"/><path d="M43 19 36 36 21 43 28 27Z" fill="#fce8cc"/><path d="m43 19-7 17-8-9z"/>')
system=tile('#93ccff','<path stroke="#9bddff" stroke-width="3.5" d="M17 15v32M32 15v32M47 15v32"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="5.8" stroke="#172f3a" stroke-width="2"/>' for x,y in [(17,26),(32,38),(47,21)]))
note=tile('#ffdb96','<path d="M16 13H39L48 22V49H16Z"/><path fill="#e68956" d="M38 13V23H48Z"/><path stroke="#76502e" stroke-width="3" d="M23 29H41M23 36H41M23 43H32"/>')
music=tile('#ef97ae','<path d="M24 20 47 15V38H43V24L28 28V42H24Z"/><ellipse cx="21" cy="42" rx="7" ry="5.5"/><ellipse cx="40" cy="38" rx="7" ry="5.5"/>')
photo=tile('#91dac8','<circle cx="39" cy="22" r="7" fill="#ffb361"/><path d="M10 46 24 22 38 46Z"/><path d="m24 46 16-15 13 15Z" fill="#6bb1c0"/>')
paper=tile('#81cfe9','<path d="M11 31 52 14 43 48 29 37 22 43 23 34 44 21 19 34Z" stroke="#81cfe9" stroke-width="2"/>')
shop=tile('#ffa77b','<path d="M16 23H48L51 48H13Z"/><path stroke="#ffddb5" stroke-width="3" d="M24 25V21A8 8 0 0 1 40 21V25" fill="none"/><path stroke-width="3" stroke="#823f3d" d="M32 30V42M26 36H38"/>')
grid=tile('#ffb39a',''.join(f'<rect rx="4" width="14" height="14" x="{x}" y="{y}"/>' for x in (15,35) for y in (14,34)))
monitor=tile('#76e6cd','<path d="M12 33H20L27 18L36 46L42 28L46 33H52" stroke="#85e7ce" stroke-width="4" fill="none"/>')
ghost=tile('#83DABA','<path d="M14 45V30a18 18 0 0 1 36 0v15q0 7-6 3l-5-4-7 6-7-6-5 4q-6 4-6-3z"/><path d="m23 24 6 6-6 6m10 0h8" fill="none" stroke="#103133" stroke-width="3.5"/><circle cx="39" cy="24" r="3.5" fill="#eb7048"/>')
icons=[(ghost,'com.mitchellh.ghostty'),(folder,'org.kde.dolphin dolphin system-file-manager'),(shell,'org.kde.konsole konsole utilities-terminal'),
(web,'firefox firefox-developer-edition org.mozilla.firefox chromium chromium-browser google-chrome brave-browser web-browser librewolf'),
(system,'systemsettings systemsettings5 preferences-system org.kde.systemsettings'),
(note,'org.kde.kate org.kde.kwrite kate kwrite accessories-text-editor'),(shop,'plasmadiscover org.kde.discover org.kde.plasmadiscover'),
(music,'org.kde.elisa elisa spotify com.spotify.Client'),(photo,'org.kde.gwenview gwenview'),(paper,'telegram-desktop org.telegram.desktop'),
(grid,'view-app-grid'),(monitor,'utilities-system-monitor org.kde.plasma-systemmonitor plasma-systemmonitor')]
index="""[Icon Theme]
Name=Plavni
Comment=Kuban OS • Плавни
Inherits=Tela-circle-orange-dark,breeze-dark,breeze,hicolor
Directories=scalable/apps,scalable/places

[scalable/apps]
Size=64
Type=Scalable
MinSize=16
MaxSize=512
Context=Applications

[scalable/places]
Size=64
Type=Scalable
MinSize=16
MaxSize=512
Context=Places
"""
def icon_files(sun):
    out={'index.theme':index,'scalable/apps/plavni-sun.svg':sun}
    for art,names in icons:
        for name in names.split():out['scalable/apps/'+name+'.svg']=art
    for name in ['folder','folder-open','folder-documents','folder-downloads','folder-desktop','folder-pictures','folder-videos','folder-music']:
        out['scalable/places/'+name+'.svg']=folder
    return {'icons/Plavni/'+k:v for k,v in out.items()}

def frames(prefix,bg,r,shift,opacity=1,margin=6):
    result=[]
    for i,k in enumerate(('topleft','top','topright','left','center','right','bottomleft','bottom','bottomright')):
        x=i%3;y=i//3;side=r+1
        radius=r
        fill=f'fill="{bg}" fill-opacity="{opacity}"'
        attr=f'id="{prefix}{k}" transform="translate({shift+x*side} {y*side})"'
        if x==1 or y==1 or r<2:
            result.append(f'<rect {attr} {fill} width="{r}" height="{r}"/>')
        else:
            result.append(f'<g {attr}><path {fill} transform="rotate({{(x,y):0}})" d="M0 {r} Q0 0 {r} 0 V{r}Z"/></g>'.replace('{(x,y):0}',str({(0,0):0,(2,0):90,(2,2):180,(0,2):270}[x,y])+f' {r/2} {r/2}'))
    for i,edge in enumerate(['top','left','bottom','right']):
        result.append(f'<rect id="{prefix}hint-{edge}-margin" fill="#ed2884" x="{shift+i*12}" y="70" width="{margin}" height="{margin}"/>')
    return ''.join(result)
def panel():
    return svg(frames('','#0b1c20',15,0,.94,5)+frames('mask-','#000000',15,60,1,5)+frames('floating-','#0b1c20',18,120,.95,6)+frames('floating-mask-','#000000',18,180,1,6),250)

def deco():
    base='aurorae/themes/Plavni/'
    files={'Plavnirc':"""[General]
ActiveTextColor=255,240,213
InactiveTextColor=168,183,182
TextShadow=false
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=130

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=2
TitleEdgeTop=5
TitleEdgeBottom=5
TitleEdgeLeft=10
TitleEdgeRight=10
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=3
TitleEdgeLeftMaximized=6
TitleEdgeRightMaximized=6
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight=26
ButtonWidth=20
ButtonHeight=20
ButtonSpacing=4
ButtonMarginTop=3
ExplicitButtonSpacer=8
PaddingTop=0
PaddingBottom=0
PaddingLeft=0
PaddingRight=0
""",'metadata.desktop':"""[Desktop Entry]
Name=Plavni
Comment=Kuban OS
X-KDE-PluginInfo-Name=Plavni
X-KDE-PluginInfo-Version=1.0
Type=Service
""",'decoration.svg':svg(frames('decoration-','#163036',9,0)+frames('decoration-inactive-','#19282d',9,60),120)}
    for name,tint,path in [('close','#ff825f','M7 7L13 13M7 13L13 7'),('minimize','#f4c374','M6 10H14'),('maximize','#7cdbbb','M6 10H14M10 6V14'),('restore','#7cdbbb','M6 8H12V14H6ZM9 6H14V11')]:
        bits=[]
        for i,state in enumerate(['active','inactive','hover','pressed','deactivated','hover-inactive','pressed-inactive']):
            c=tint if state!='inactive' else '#799294'
            mark='' if i<2 else f'<path fill="none" stroke="#0b1c20" stroke-width="1.6" d="{path}"/>'
            bits.append(f'<g id="{state}-center" transform="translate({i*22} 0)"><rect width="20" height="20" fill="transparent"/><circle cx="10" cy="10" r="7" fill="{c}"/>{mark}</g>')
        files[name+'.svg']=svg(''.join(bits),160)
    return {base+k:v for k,v in files.items()}
