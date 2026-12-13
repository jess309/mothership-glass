# SPDX-License-Identifier: GPL-3.0-only
"""A synthetic desktop preview. Never capture the user's desktop."""
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QFont, QLinearGradient, QRadialGradient
from PyQt6.QtWidgets import QWidget
from PyQt6.QtSvg import QSvgRenderer
from shelf import shelf
from pathlib import Path


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.setAccessibleName("Illustrative preview of app colors, panels and Control Center")
        self.values = {}
        self.shelf_key = None
        logo = Path(__file__).resolve().parents[2]/"icons/hicolor/scalable/apps/mothership-menu-symbolic.svg"
        self.logo = {}
        if logo.is_file():
            svg = logo.read_bytes()
            for ink in ("#ffffff", "#142438", "#f7faff"):
                self.logo[ink] = QSvgRenderer(svg.replace(b"currentColor", ink.encode()))

    def paintEvent(self, event):
        v = self.values
        if not v:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        mask = QPainterPath()
        mask.addRoundedRect(QRectF(0,0,w,h),14,14)
        p.setClipPath(mask)
        light = v["light"]
        ink = "#142438" if light else "#f7faff"

        def color(hexcode, a):
            c = QColor(hexcode)
            c.setAlphaF(min(1, max(0,a)))
            return c

        def box(x,y,b,d,r,tint,alpha=1,stroke=None):
            p.setPen(QPen(stroke,1) if stroke else Qt.PenStyle.NoPen)
            p.setBrush(color(tint,alpha))
            p.drawRoundedRect(QRectF(x,y,b,d),r,r)

        def label(x,y,text,size=11,fg=None,bold=False):
            font = QFont(self.font())
            font.setPixelSize(size)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(fg or ink))
            p.drawText(QPointF(x,y),text)

        def pane(x,y,b,d,r,trans):
            rim = (0.2 + v["RefractionStrength"]/46) if v["RimGlow"] else 0.12
            box(x,y+3,b,d,r,"#05112c",0.11)
            box(x,y,b,d,r,"#f2f8ff" if light else "#10263e",1-trans/100,color("#effaff",rim))

        sky = QLinearGradient(0,0,0,h)
        for pos,shade in [(0,"#1e447f"),(.38,"#868ed0"),(.69,"#ffc5a5"),(1,"#624778")]:
            sky.setColorAt(pos,QColor(shade))
        p.fillRect(self.rect(),sky)
        sun = QRadialGradient(w*.54,96,123)
        sun.setColorAt(0,QColor("#fff3bf"))
        sun.setColorAt(1,QColor("#00ffad76"))
        p.fillRect(self.rect(),sun)
        box(w*.54-20,76,40,40,20,"#fff8d6",.95)
        for i,shade in enumerate(["#7167a0","#454a88","#253866","#102d53"]):
            path=QPainterPath()
            path.moveTo(0,h)
            path.lineTo(0,45+i*24)
            path.cubicTo(w*.24,46+i*30,w*.45,158+i*12,w*.66,86+i*24)
            path.cubicTo(w*.82,30+i*30,w*.84,99+i*25,w,42+i*20)
            path.lineTo(w,h)
            p.fillPath(path,QColor(shade))

        bar=round(v["topheight"]*.58)
        if not v["clear"]:
            inset=5 if v["topfloating"] else 0
            pane(inset,inset,w-2*inset,bar,inset,v["panels"])
        fg="#ffffff" if v["clear"] else ink
        if fg in self.logo:
            self.logo[fg].render(p, QRectF(10,bar/2-8,16,16))
        label(32,bar/2+5,"Files     Edit     View",11,fg,True)
        clock=("Sat  12   " if v["showDate"] else "") + "9:41" + (":17" if v["showSeconds"]==2 else "")
        label(w/2-len(clock)*2.7,bar/2+5,clock,11,fg,True)
        if not v["integrateTray"]:
            label(w-97,bar/2+5,"◉   ◇   ◍",11,fg)
        for i in (0,1):
            box(w-31,bar/2-5+i*6,15,4,2,fg)
            box(w-29+i*8,bar/2-4.5+i*6,3,3,1.5,"#59768d")

        x,y=18, max(36,bar+10)
        b=min(244,w*.39)
        pane(x,y,b,99,10,v["windows"])
        for i,c in enumerate(["#ff675c","#ffbd47","#39c859"]):
            box(x+10+i*12,y+9,7,7,4,c)
        label(x+b/2-14,y+17,"Files",11,None,True)
        box(x+8,y+27,b*.32,63,5,ink,.07)
        for i in range(3):
            box(x+14,y+34+i*19,b*.22,5,2,ink,.3)
            a=x+b*.36+8
            box(a,y+31+i*19,15,12,3,"#50afff")
            box(a,y+29+i*19,7,4,2,"#79d2ff")
            box(a+22,y+34+i*19,b*(.3+i*.04),5,2,ink,.4)
        pane(x+b-35,y+30,91,58,7,v["menus"])
        for i,name in enumerate(("Open","Share","Get Info")):
            label(x+b-25,y+44+i*17,name,10)

        x=w-184
        y=max(30,bar+8)
        pane(x,y,171,116,12,v["popups"])
        label(x+10,y+17,"Control Center",11,None,True)
        for i,c in enumerate(("#248af9","#9868f2")):
            box(x+9+i*78,y+25,74,26,7,ink,.11)
            box(x+15+i*78,y+31,14,14,7,c)
            label(x+33+i*78,y+41,("Wi-Fi","Focus")[i],9)
        for i in range(2):
            box(x+10,y+58+i*15,151,9,4.5,"#31425b",.45)
            box(x+10,y+58+i*15,121-38*i,9,4.5,"#ffffff",.96)
        for i in range(v["trayColumns"]):
            a=x+10+i*(151/v["trayColumns"])
            box(a+3,y+90,12,12,4,["#3ba7fc","#eb7e65","#9377de"][i%3])
            if v["showLabels"]:
                box(a+2,y+105,14,2,1,ink,.5)
        d=min(40,max(22,v["dockheight"]*.5))
        y=h-d-(4 if v["dockfloating"] else 0)
        b=d*6.4
        snow = v["dockStyle"] == "snow"
        if snow:
            key = (v["dockGlass"], light)
            if key != self.shelf_key:
                self.shelf_renderer = QSvgRenderer(shelf(None, 1-key[0]/100, light).encode())
                self.shelf_key = key
            # Use the live artwork so bevel and opacity match both color modes.
            x = (w-b)/2
            for part, left, width in [("left", x, d/2), ("center", x+d/2, b-d), ("right", x+b-d/2, d/2)]:
                self.shelf_renderer.render(p, "south-"+part, QRectF(left, y, width, d))
        else:
            pane((w-b)/2,y,b,d,d*.3,v["dockGlass"])
        for i,c in enumerate(("#64b9fa","#f48851","#ae92ea","#62cac4","#fff4dc","#ee697d","#82a3df")):
            a=(w-b)/2+.22*d+i*d*.87
            top = y + d*(.08 if snow else .15)
            box(a,top,d*.7,d*.7,d*.18,c)
            box(a+.15*d,top+d*.17,d*.39,d*.3,d*.08,"#ffffff",.76)
            if snow:
                if getattr(self, "mirror", True):
                    reflection = QLinearGradient(0,y+d*.79,0,y+d*.94)
                    reflection.setColorAt(0,color(c,.56))
                    reflection.setColorAt(1,color(c,0))
                    p.setBrush(reflection)
                    p.drawRoundedRect(QRectF(a,y+d*.79,d*.7,d*.15),2,2)
                if i in (0,2,5):
                    box(a+.24*d,y+d*.86,d*.22,d*.09,2,"#67dfff",.8)
                    box(a+.29*d,y+d*.87,d*.12,d*.06,2,"#eeffff")
        p.end()
