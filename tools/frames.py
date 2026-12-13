"""Mothership Glass. Generate native KSvg frames for Plasma Shell."""
from pathlib import Path
from xml.etree import ElementTree as ET

def make_frame(file, variants):
    defs, elements = [], []
    def group(name, tag, tr=''):
        if tr: tag=f'<g transform="{tr}">{tag}</g>'
        elements.append(f'<g id="{name}">{tag}</g>')
    def rect(w,h,fill,alpha=1):
        return f'<rect width="{w}" height="{h}" fill="{fill}" fill-opacity="{alpha}"/>'
    def gradient(id, stops, radial=False):
        obj='radialGradient' if radial else 'linearGradient'
        xy='cx="1" cy="1" r="1" fx="1" fy="1"' if radial else 'x1="0" y1="0" x2="0" y2="1"'
        defs.append(f'<{obj} {xy} id="{id}">'+''.join(f'<stop offset="{pos:.6f}" stop-color="{color}" stop-opacity="{alpha}"/>' for pos,color,alpha in stops)+f'</{obj}>')
        return f'url(#{id})'
    def hints(prefix,margin,inset):
        for e in ['top','bottom','right','left']:
            for k,n in [('margin',margin),('inset',inset)]:
                w,h=(n,4) if e in ['left','right'] else (4,n)
                group(prefix+'hint-'+e+'-'+k,rect(w,h,'#ff40a0'))
        group(prefix+'hint-stretch-borders',rect(2,2,'#40c0ff'))
    edges=['top','bottom','left','right']
    corners=['topleft','topright','bottomleft','bottomright']
    def transforms(r):
        return ['',f'translate(0 {r}) scale(1 -1)','matrix(0 1 1 0 0 0)',f'matrix(0 1 -1 0 {r} 0)']
    def corner_tr(r):
        return ['',f'translate({r} 0) scale(-1 1)',f'translate(0 {r}) scale(1 -1)',f'translate({r} {r}) scale(-1 -1)']
    for prefix,r,color,alpha,light,margin,inset in variants:
        # KSvg looks for mask- before the selected frame prefix. Only the
        # bottom panel needs a separate mask from its antialiased artwork.
        dock = prefix == 'south-'
        mask = 'mask-south-' if dock else prefix+'mask-'
        shadow=prefix+'shadow-'
        hints(prefix,margin,inset)
        group(prefix+'center',rect(20,20,color,alpha))
        group(mask+'center',rect(20,20,'#000000'))
        # Gently curved optical bevel. Long edges and adjoining caps share the same cross-section.
        def rim(key,level,radial=False):
            stops=[(0,'#f6ffff',.42*level),(.65,'#dcf6ff',.30*level),(1.12,'#a0cbff',.10*level),
                (1.7,'#728aae',.035*level),(2.6,'#a4d1ff',.07*level),(5,'#95c6ff',.022*level),(min(r,8),'#6ca2df',0)]
            if radial: return gradient(key,[(1-p/r,c,a) for p,c,a in reversed(stops)],True)
            return gradient(key,[(p/r,c,a) for p,c,a in stops])
        def quadrant(fill,opacity=1):
            return f'<path d="M0 {r} A{r} {r} 0 0 1 {r} 0 V{r} Z" fill="{fill}" fill-opacity="{opacity}"/>'
        for edge,tr,f in zip(edges,transforms(r),[1,.48,.68,.64]):
            spec=rim(prefix+'rim-'+edge,light*f)
            group(prefix+edge,rect(20,r,color,alpha)+rect(20,r,spec),tr)
            group(mask+edge,rect(20,r,'#000000'),tr)
        for corner,tr,f in zip(corners,corner_tr(r),[1,.78,.59,.68]):
            spec=rim(prefix+'rim-'+corner,light*f,True)
            # Short, opposing glints at 45 degrees fade to the continuous rim.
            glint=''
            if corner in ('topleft','bottomright'):
                gl='#dcfdff' if corner=='topleft' else '#d1c9ff'
                for deg,opacity in [(24,.12),(12,.14)]:
                    import math
                    def p(a): return round(r-(r-.63)*math.cos(math.radians(a)),4)
                    a,b=p(45-deg),p(45+deg)
                    glint+=f'<path d="M{a} {b} A{r-.63} {r-.63} 0 0 1 {b} {a}" stroke="{gl}" stroke-opacity="{opacity*light}" stroke-width="1.05" stroke-linecap="round" fill="none"/>'
            group(prefix+corner,quadrant(color,alpha)+quadrant(spec)+glint,tr)
            clip = quadrant('#000000')
            if dock:
                # The compositor takes a whole-pixel region. Tuck its edge under
                # the bevel by ~1 logical px on the diagonal, easing to 0.6 at
                # the joins. The transparent square keeps KSvg from stretching
                # the inset arc back to the original slice bounds.
                arc = r + .5
                clip = rect(r,r,'#000000',0) + (
                    f'<path d="M0.6 {r} A{arc} {arc} 0 0 1 {r} 0.6 V{r} Z" '
                    'fill="#000000" fill-opacity="1"/>')
            group(mask+corner,clip,tr)
        # Shadows are separate from both fill and blur mask. Keep the interior clear.
        s=r+12
        hints(shadow,12,12)
        group(shadow+'center',rect(20,20,'#000000',0))
        penumbra=[(0,0),(2,.014),(5,.055),(8,.12),(10,.19),(11.5,.27),(12,.28),(12.12,0),(s,0)]
        for name,tr,f in zip(edges,transforms(s),[.7,1.12,.85,.85]):
            fill=gradient(shadow+'fade-'+name,[(p/s,'#000510',a*f) for p,a in penumbra])
            group(shadow+name,rect(20,s,fill),tr)
        for name,tr,f in zip(corners,corner_tr(s),[.76,.76,1,1]):
            fill=gradient(shadow+'fade-'+name,[(1-p/s,'#000510',a*f) for p,a in reversed(penumbra)],True)
            group(shadow+name,rect(s,s,fill),tr)
    # Space out slices for viewing in a vector editor. ID rendering discards the parent position.
    rows=[]
    for i,el in enumerate(elements):
        rows.append(f'<g transform="translate({i%16*40} {i//16*40})">{el}</g>')
    data=('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="'+str((len(rows)+15)//16*40)+'"><defs>\n'+'\n'.join(defs)+'</defs>\n'+'\n'.join(rows)+'</svg>').encode()
    tree=ET.fromstring(data)
    ids=[x.get('id') for x in tree.iter() if x.get('id')]
    assert len(set(ids))==len(ids)
    file.write_bytes(data + b"\n")

def draw(root):
    make_frame(root/'widgets/panel-background.svg',[
        ('',14,'#243449',.42,1,8,8),
        ('north-',10,'#1b2639',.47,.81,8,8),
        ('south-',20,'#354863',.35,1.15,8,8),
        ('thick-',16,'#263950',.43,1,8,8)])
    make_frame(root/'dialogs/background.svg',[('',16,'#152235',.59,.95,8,.2)])
    make_frame(root/'widgets/tooltip.svg',[('',10,'#19263b',.71,.84,8,.2)])

if __name__ == "__main__":
    draw(Path(__file__).resolve().parents[1]/"share/plasma/desktoptheme/MothershipGlass")
