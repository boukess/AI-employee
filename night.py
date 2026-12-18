"""Native drawing and controls for CareerDesk's night sky theme."""
import random
from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import (
    QBrush, QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath,
    QPalette, QPen, QPixmap, QRadialGradient
)
from PySide6.QtWidgets import QWidget, QPushButton, QComboBox

STYLE="""
QWidget {font: 14px 'Segoe UI';color:#edf0f7;background:transparent;selection-color:#ffffff;selection-background-color:#394f79}
QMainWindow,QDialog,QMessageBox {background:#080a11}
QFrame#header {background:#05060a;border-bottom:1px solid #20222d}
QFrame#sheet {background:#10131d;border:1px solid #2b3040;border-radius:12px}
QToolTip {background:#1c2130;color:white;padding:6px;border:1px solid #383e4d}
QLabel#sub {color:#a4aec4;font-size:13px}
QLabel#cap {color:#b4c9f8;font:bold 12px 'Segoe UI';letter-spacing:1.4px}
QLabel#title {font: 29px 'Arial'; letter-spacing:1.2px}
QLabel#job {font:600 21px 'Segoe UI';letter-spacing:-0.2px}
QLabel#company {font:600 15px 'Segoe UI';color:#d6dff5}
QLabel#tag {background:#1c2436;color:#c6d8ff;border-radius:6px;padding:8px 10px;font:500 13px 'Segoe UI'}
QLabel#warn {color:#d4bc94;font-size:13px}
QPushButton {background:#151923;border:1px solid #303646;border-radius:7px;padding:7px 13px;font-weight:500}
QPushButton:hover {background:#232b3d;border-color:#56627e}
QPushButton:pressed {background:#30394f}
QPushButton:focus {border-color:#98acd4}
QPushButton#primary,QPushButton#explore {background:#f2f4fa;color:#0b0d14;border:1px solid #f2f4fa;font-weight:600}
QPushButton#primary:hover,QPushButton#explore:hover,QPushButton#searchButton:hover {background:#ccddff;border-color:#ccddff}
QPushButton#explore {border-radius:2px;font:bold 12px 'Arial';letter-spacing:2px}
QPushButton:disabled,QPushButton#primary:disabled {background:#12141d;border-color:#222635;color:#727c90}
QPushButton#brand {border:0;background:transparent;letter-spacing:2px;font:bold 16px 'Arial';padding:0 7px 0 0}
QPushButton#brand:hover {color:#c3d7ff}
QPushButton#tool {background:#06070b;border:1px solid #252832;border-radius:11px;padding:0}
QPushButton#tool:hover {background:#1d2130}
QPushButton#searchButton {background:#f3f5fb;border:0;border-top-left-radius:0;border-bottom-left-radius:0;border-top-right-radius:20px;border-bottom-right-radius:20px;padding:0}
QPushButton#nav {background:transparent;color:#a5afc4;border:0;border-radius:0;border-bottom:2px solid transparent;padding:8px 10px 10px;font-size:13px}
QPushButton#nav:hover {color:white;background:#121624}
QPushButton#nav:checked {color:white;border-bottom:2px solid #cedeff}
QLineEdit,QComboBox,QPlainTextEdit,QTextEdit,QSpinBox {background:#131722;padding:7px 10px;border:1px solid #2c3140;border-radius:7px}
QLineEdit#query {background:#181b24;border:1px solid #303440;border-right:0;border-top-left-radius:20px;border-bottom-left-radius:20px;border-top-right-radius:0;border-bottom-right-radius:0;padding:0 16px;font-size:15px}
QLineEdit#query:focus {border-color:#697a9c}
QComboBox {padding-right:22px}
QComboBox::drop-down {width:23px;border:0}
QComboBox QAbstractItemView,QMenu {background:#131722;border:1px solid #353c51;selection-background-color:#33415f;selection-color:white;outline:0}
QMenu {padding:6px;border-radius:9px}
QMenu::item {padding:9px 26px 9px 14px;border-radius:5px}
QMenu::item:selected {background:#29334b}
QMenu::separator {height:1px;background:#2e3545;margin:5px}
QMenu::item:disabled {color:#8994a9}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border-color:#798caf}
QListWidget,QScrollArea {background:transparent;border:0;outline:0}
QListWidget#plain {background:#10141f;border-radius:8px;padding:4px}
QListWidget#plain::item {padding:6px}
QListWidget#plain::item:selected {background:#25314a;color:#eef1ff}
QCheckBox {spacing:8px}
QTabWidget::pane {border:0;border-top:1px solid #2b3040}
QTabBar::tab {color:#a3adc6;padding:9px 12px;border-bottom:2px solid transparent;font-weight:600}
QTabBar::tab:selected {color:#e5edff;border-color:#afc7fb}
QTextEdit#read {border:0;padding:5px 1px;background:transparent;color:#d4d9e7}
QScrollBar:vertical {width:7px;background:transparent}
QScrollBar::handle:vertical {background:#343c50;min-height:25px;border-radius:3px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QSplitter::handle {background:transparent}
"""

def theme(app):
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyle("Fusion")
    palette=app.palette()
    for role,color in [(QPalette.Window,"#090b13"),(QPalette.WindowText,"#f3f5fc"),
                       (QPalette.Text,"#ecf1ff"),(QPalette.Base,"#131722"),
                       (QPalette.Button,"#151923"),(QPalette.ButtonText,"#f3f5fb"),
                       (QPalette.Highlight,"#3e5176"),(QPalette.PlaceholderText,"#959baa")]:
        palette.setColor(role,QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)

def stroke(color,width=1.5):
    return QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin)

class Choice(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(stroke("#a5b0c9",1.3))
        x,y=self.width()-15,self.height()/2
        p.drawLine(QPointF(x-3.5,y-1.5),QPointF(x,y+2))
        p.drawLine(QPointF(x,y+2),QPointF(x+3.5,y-1.5))
        p.end()

def glyph(kind,size=20):
    pix=QPixmap(size*2,size*2)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size/12,size/12)
    p.setPen(stroke("#111522" if kind=="search" else "#f4f5fa",1.65))
    if kind=="search":
        p.drawEllipse(QPointF(10.5,10.5),5.9,5.9)
        p.drawLine(QPointF(15,15),QPointF(20,20))
    elif kind=="saved":
        p.drawPolygon([QPointF(x,y) for x,y in [(5.5,3),(18.5,3),(18.5,21),(12,16),(5.5,21)]])
    elif kind=="menu":
        for y in (6,12,18): p.drawLine(4,y,20,y)
    elif kind=="brand":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0a0d17"))
        p.drawRoundedRect(QRectF(0,0,24,24),5,5)
        points=[(3,16),(7,6),(12,13),(17,5),(21,17)]
        p.setPen(stroke("#cddfff",1.05))
        p.drawPolyline([QPointF(x,y) for x,y in points])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("white"))
        for x,y in points: p.drawEllipse(QPointF(x,y),1.5,1.5)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix

def sky(p,w,h,full):
    p.setRenderHint(QPainter.Antialiasing)
    p.fillRect(QRectF(0,0,w,h),QColor("#05060a"))
    # A curved atmospheric limb with a narrow light rim and a diffuse outer halo.
    y=h*.76 if full else h*.38
    drop=min(w*.107,h*.185)
    curve=QPainterPath()
    curve.moveTo(-1,y+drop)
    curve.quadTo(w/2,y-drop,w+1,y+drop)
    # A one-pixel vertical gradient strip follows the arc at every x coordinate.
    # Rendering at device resolution avoids visible rings on a large monitor.
    halo=min(84,h*.111)
    if full:
        ratio=p.device().devicePixelRatioF()
        strip=QPixmap(1,round((halo+3)*ratio))
        strip.fill(Qt.transparent)
        band=QPainter(strip)
        falloff=QLinearGradient(0,0,0,halo*ratio)
        for stop,a in [(0,0),(.20,2),(.43,8),(.65,20),(.85,39),(1,60)]:
            falloff.setColorAt(stop,QColor(126,157,222,a))
        band.fillRect(strip.rect(),falloff)
        band.end()
        p.save()
        p.scale(1/ratio,1/ratio)
        for u in range(round(w*ratio)):
            rim=y+drop*((2*u/ratio-w)/(w+2))**2
            p.drawPixmap(u,round((rim-halo)*ratio),strip)
        p.restore()
    planet=QPainterPath(curve)
    planet.lineTo(w+1,h+1)
    planet.lineTo(-1,h+1)
    planet.closeSubpath()
    g=QRadialGradient(QPointF(w/2,y-8),w*.505)
    for pos,hexcode in [(0,"#536995"),(.28,"#374663"),(.58,"#1a2030"),(.84,"#0c0f18"),(1,"#06070c")]:
        g.setColorAt(pos,QColor(hexcode))
    p.fillPath(planet,g)
    shade=QLinearGradient(0,y,0,h)
    shade.setColorAt(0,QColor(4,6,12,0))
    shade.setColorAt(1,QColor(4,6,12,112))
    p.fillPath(planet,shade)
    p.setPen(stroke(QColor(195,212,248,148),.88))
    p.drawPath(curve)
    rng=random.Random(474)
    p.setPen(Qt.NoPen)
    for _ in range(round(w*h/1380)):
        x,z=rng.random()*w,rng.random()*h
        r=.52+rng.random()**3*.84
        a=rng.randint(60,218)
        p.setBrush(QColor(192,208,241,a))
        p.drawEllipse(QPointF(x,z),r*.89,r)
    if not full:
        p.fillRect(QRectF(0,0,w,h),QColor(7,9,16,164))

def constellation(p,x,y,w,h):
    """The MB monogram is plotted from individual stars in normalized coordinates."""
    paths=[
        [(0,.98),(.047,.65),(.092,.06),(.175,.56),(.295,.04),(.327,.48),(.364,.96)],
        [(.454,.5),(.568,.5)],
        [(.644,.96),(.681,.50),(.72,.035),(.865,.035),(.925,.16),(.907,.355),(.829,.49),(.681,.50)],
        [(.829,.49),(.975,.57),(1,.76),(.916,.96),(.644,.96)]
    ]
    p.save()
    p.translate(x,y)
    lines=QPainterPath()
    nodes=set()
    for path in paths:
        line=[QPointF(i*w,j*h) for i,j in path]
        nodes.update(path)
        lines.moveTo(line[0])
        for point in line[1:]: lines.lineTo(point)
    p.setBrush(Qt.NoBrush)
    for width,a in [(13,4),(9,5),(6,8),(3,16),(1.15,215)]:
        p.setPen(stroke(QColor(208,222,255,a),width))
        p.drawPath(lines)
    p.setPen(Qt.NoPen)
    for i,j in sorted(nodes):
        dot=QPointF(i*w,j*h)
        radius=2.15 if j in (.035,.98,.04,.96,.06,.56) else 1.85
        glow=QRadialGradient(dot,12)
        glow.setColorAt(0,QColor(255,255,255,220))
        glow.setColorAt(.23,QColor(208,225,255,78))
        glow.setColorAt(.55,QColor(149,176,236,23))
        glow.setColorAt(1,QColor(119,157,239,0))
        p.setBrush(glow)
        p.drawEllipse(dot,12,12)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(dot,radius,radius)
    p.restore()

class Sky(QWidget):
    def __init__(self,full=False):
        super().__init__()
        self.full=full
        self.cache=None
    def paintEvent(self,event):
        w,h=self.width(),self.height()
        ratio=self.devicePixelRatioF()
        key=(w,h,ratio)
        if self.cache!=key:
            self.bitmap=QPixmap(round(w*ratio),round(h*ratio))
            self.bitmap.setDevicePixelRatio(ratio)
            p=QPainter(self.bitmap)
            sky(p,w,h,self.full)
            p.end()
            self.cache=key
        p=QPainter(self)
        p.drawPixmap(0,0,self.bitmap)
        if self.full: self.draw_content(p,w,h)
        p.end()

class Landing(Sky):
    explore=Signal()
    def __init__(self):
        super().__init__(True)
        self.count=0
        self.cta=QPushButton("EXPLORE JOBS",self)
        self.cta.setObjectName("explore")
        self.cta.setCursor(Qt.PointingHandCursor)
        self.cta.clicked.connect(self.explore.emit)
        self.cta.setFixedSize(250,52)
    def resizeEvent(self,event):
        self.cta.move((self.width()-self.cta.width())//2,round(self.height()*.91-self.cta.height()/2))
    def wheelEvent(self,event):
        if event.angleDelta().y()<0: self.explore.emit()
    def set_count(self,n):
        self.count=n
        self.setAccessibleName(f"CareerDesk. {n} remote matches.")
        self.update()
    def draw_content(self,p,w,h):
        p.setRenderHint(QPainter.Antialiasing)
        span=min(1210,w*.883)
        left=(w-span)/2
        font=QFont("Arial")
        size=round(min(span*.046,h*.09))
        font.setPixelSize(size)
        font.setLetterSpacing(QFont.AbsoluteSpacing,.4)
        p.setFont(font)
        p.setPen(QColor("#f0f1f6"))
        for i,s in enumerate(("YOUR NEXT","ROLE IS","OUT THERE")):
            p.drawText(QPointF(left,h*.079+size*(.81+1.04*i)),s)
        for i,s in enumerate((f"{self.count:,}","REMOTE","MATCH" if self.count==1 else "MATCHES")):
            p.drawText(QPointF(w-left-p.fontMetrics().horizontalAdvance(s),h*.81-size*(2-i)*1.04),s)
        width=span*.427
        height=min(width*.33,h*.27)
        constellation(p,(w-width)/2,h*.355-height/2,width,height)

