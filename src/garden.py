"""Dusk paper theme for the local conversation reader."""
from functools import lru_cache
from random import Random
from PyQt5.QtCore import Qt, QSize, QRectF, QByteArray, QPointF, QRect
from PyQt5.QtGui import QColor, QPixmap, QPainter, QIcon, QPen, QBrush
from PyQt5.QtWidgets import QWidget, QLabel, QCheckBox, QStyledItemDelegate, QStyle, QFrame
from PyQt5.QtGui import QPainterPath, QLinearGradient
from PyQt5.QtSvg import QSvgRenderer

STYLE="""
QWidget{font-family:"Microsoft YaHei UI","Microsoft YaHei","Segoe UI";font-size:14px;color:#29394b}
QScrollArea{background:#f5f1ea;border:none}
QWidget#stream,QWidget#left,QFrame#card{background:transparent;border:none}
QLabel#logo{font-family:"华文中宋","SimSun";font-size:22px;font-weight:600;color:#253b50;letter-spacing:1px}
QLabel#subtle{color:#657483;font-size:12px}
QLabel#title{font-family:"Georgia","华文中宋","SimSun";font-size:27px;font-weight:600;color:#233549;letter-spacing:0.5px}
QLabel#meta{color:#6e737a;font-size:12px}
QLabel#date{color:#77808a;font:12px "Segoe UI"}
QLabel#where{font-size:13px;color:#64788b}
QLabel#where:hover{color:#304a66}
QLineEdit{background:#fcfbf7;border:1px solid #d5d9db;border-radius:6px;padding:9px 7px;color:#253a50;font-size:13px;selection-background-color:#617b95}
QLineEdit:focus{border:1px solid #8f9fb0}
QTreeWidget{background:transparent;border:0;outline:0;color:#425264;font-size:13px;show-decoration-selected:1}
QTreeWidget::item{height:27px;padding-left:4px;border-radius:5px}
QTreeWidget::item:hover{background:#dee4e7}
QTreeWidget::item:selected{background:#cedce5;color:#1e384f}
QPushButton{border:1px solid transparent;border-radius:6px;background:transparent;color:#475f74;padding:6px 9px;font-size:13px}
QPushButton:hover{background:#e5e7e6;color:#233e57}
QPushButton:pressed{background:#dce2e7}
QPushButton:checked{background:#dce5ec;color:#26465e}
QPushButton#jump{background:#dce6eb;color:#2a4559;text-align:left;border:1px solid #cedce3;border-radius:6px;padding:8px 9px;font-size:13px}
QPushButton#jump:hover{background:#d2e1ea}
QPushButton#jump:disabled{color:#6a7580;background:#e6e8e7}
QPushButton#side{background:transparent;color:#41556a;border:none;padding:5px 7px}
QPushButton#side:hover,QPushButton#side:checked{background:#d6e0e7;color:#203b58}
QPushButton#refresh{padding:6px}
QPushButton#refresh:hover{background:#dde3e5}
QPushButton#mode{background:#fffcf6;border:1px solid #d9d6cd}
QPushButton#mode:hover{border-color:#b4bec7;background:#f5f7f7}
QPushButton#mode:checked{background:#dee7ed;border:1px solid #aec1ce;color:#314f6c}
QPushButton#expand{background:#435e76;color:#fffdf8;padding:6px 13px;border-bottom:2px solid #324c64}
QPushButton#expand:hover{background:#344f69}
QLabel#number{color:#4e6579;font:italic 16px "Georgia";background:transparent;padding:1px 4px}
QPushButton#star,QPushButton#action,QPushButton#plain{background:transparent;border:none;padding:4px;color:#526e85}
QPushButton#plain{font-size:12px;color:#647584;padding:5px 8px}
QPushButton#plain:checked{background:#edf1f3;color:#394f66}
QPushButton#star:hover,QPushButton#action:hover,QPushButton#plain:hover{background:#f0f2f2}
QLabel#question{font-weight:600;font-size:16px;color:#23374b}
QLabel#preview{color:#636e79;font-size:14px}
QFrame#line{background:#e7dfd5;border:none}
QTextBrowser{background:transparent;border:none;color:#334150;font-size:15px;selection-background-color:#516d85}
QScrollBar:vertical{width:7px;background:transparent;margin:0}
QScrollBar::handle:vertical{background:#c3ccd0;border-radius:3px;min-height:36px}
QScrollBar::handle:vertical:hover{background:#95a5b1}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent}
QSplitter::handle{background:#d4d7d6}
QToolTip{color:#fffdf9;background:#34485c;border:0;padding:5px}
"""

PATHS={
'folio':'<g stroke="none"><circle cx="12" cy="7" r="4.6" fill="#e6a17b"/><path d="M1 9Q5 9 12 14Q18 9 23 9V18Q17 18 12 22Q7 18 1 18Z" fill="#425c72"/><path d="M1 6Q6 6 12 11Q18 6 23 6V15Q17 15 12 19Q7 15 1 15Z" fill="#8ca7b8" stroke="#edf0f1" stroke-width=".85"/><path d="M1 6Q8 7 12 11Q18 6 23 6V10Q16 10 12 15Q7 11 1 10Z" fill="#fff9eb" stroke="#526b80" stroke-width=".85"/><path d="M12 11V19" stroke="#526b80" stroke-width=".9"/></g>',
'folder':'<path d="M3 7V5.5A1.5 1.5 0 0 1 4.5 4H10l2.5 3h7A1.5 1.5 0 0 1 21 8.5v10a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5V7Zm0 3h18"/>',
'star':'<path d="M12 2.6l3 6.1 6.7 1-4.85 4.7 1.15 6.7-6-3.2-6 3.2 1.15-6.7-4.85-4.7 6.7-1Z"/>',
'refresh':'<path d="M20.5 10A8.5 8.5 0 1 0 20 16M20.5 4v6h-6"/>',
'search':'<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>',
'down':'<path d="m6 9 6 6 6-6"/>','up':'<path d="m6 15 6-6 6 6"/>',
'last':'<path d="M12 3v13M6 10l6 6 6-6M5 21h14"/>',
'copy':'<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
'raw':'<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>',
'question':'<path d="M6 18H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-9l-5 3zM7 9h10M7 13h6"/>',
'collapse':'<path d="m7 3 5 5 5-5M7 21l5-5 5 5"/>',
'expand':'<path d="m7 8 5-5 5 5M7 16l5 5 5-5"/>',
'check':'<path d="m4 12 5 5L20 6"/>',
'shield':'<path d="M12 2l8 3v6c0 5-3 8.5-8 11-5-2.5-8-6-8-11V5zM8.5 12l2.5 2.5 5-5"/>',
'right':'<path d="m9 6 6 6-6 6"/>'
}
@lru_cache(maxsize=64)
def icon(name,color='#526d83',size=16,fill='none'):
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%s" stroke="%s" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">%s</svg>'%(fill,color,PATHS[name])
    pix=QPixmap(size*3,size*3)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    renderer=QSvgRenderer(QByteArray(svg.encode()))
    if name=='folio':
        p.save()
        p.translate(1,3)
        p.setOpacity(.18)
        renderer.render(p)
        p.restore()
    renderer.render(p)
    p.end()
    pix.setDevicePixelRatio(3)
    out=QIcon()
    for m in (QIcon.Normal,QIcon.Active,QIcon.Selected):
        out.addPixmap(pix,m)
    return out

def set_icon(widget,name,color='#526d83',size=16):
    widget.setIcon(icon(name,color,size))
    widget.setIconSize(QSize(size,size))
    return widget

class Switch(QCheckBox):
    def __init__(self,text):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        font=self.font()
        font.setPixelSize(12)
        self.setFont(font)
    def sizeHint(self):
        return QSize(len(self.text())*13+37,23)
    def minimumSizeHint(self):return self.sizeHint()
    def hitButton(self,pos):return self.rect().contains(pos)
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        y=(self.height()-16)/2
        p.setBrush(QColor('#536e84' if self.isChecked() else '#bdc9d0'))
        p.drawRoundedRect(QRectF(0,y,28,16),8,8)
        p.setBrush(QColor('white'))
        p.drawEllipse(QRectF(14 if self.isChecked() else 2,y+2,12,12))
        f=self.font()
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(QColor('#384c63' if self.isChecked() or self.hasFocus() else '#556779'))
        p.drawText(self.rect().adjusted(35,0,0,0),Qt.AlignVCenter|Qt.AlignLeft,self.text())
        p.end()

@lru_cache(maxsize=20)
def stock(color):
    """Small repeatable paper grain. No disk writes or per-frame randomization."""
    pix=QPixmap(230,230)
    pix.fill(QColor(color))
    rng=Random(3417)
    p=QPainter(pix)
    for alpha in ((3,5,7) if color=="#fffefa" else (4,7,10)):
        p.setPen(QColor(109,88,67,alpha))
        for _ in range(1850):
            p.drawPoint(rng.randrange(230),rng.randrange(230))
    p.setRenderHint(QPainter.Antialiasing)
    for i in range(130):
        x,y=rng.randrange(230),rng.randrange(230)
        p.setPen(QPen(QColor(114,90,71,rng.randrange(6,19)),.54))
        p.drawLine(QPointF(x,y),QPointF(x+rng.uniform(-2.4,2.4),y+rng.uniform(-2.2,2.2)))
    p.end()
    return QBrush(pix)

class Paper(QWidget):
    def __init__(self,color):
        super().__init__()
        self.color=color
    def paintEvent(self,e):
        p=QPainter(self)
        p.fillRect(e.rect(),stock(self.color))
        p.end()

class CoastHeader(Paper):
    def __init__(self):
        super().__init__('#f5f1ea')
        self.setFixedHeight(124)

    def paintEvent(self,e):
        super().paintEvent(e)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        stroke=QPainterPath(QPointF(32,96))
        stroke.cubicTo(44,95,63,95.2,81,96)
        stroke.quadTo(66,98.6,32,98.4)
        stroke.closeSubpath()
        p.fillPath(stroke,QColor('#cb8c72'))
        p.end()


class Note(QFrame):
    """An uncoated sheet with an angled fold and a fine contact shadow."""
    def paintEvent(self,e):
        w,h=self.width()-4,self.height()-5
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        opened=bool(self.property('open'))
        r=5
        fold=13
        shape=QPainterPath(QPointF(3,1+r))
        shape.quadTo(3,1,3+r,1)
        shape.lineTo(w-r,1)
        shape.quadTo(w,1,w,1+r)
        shape.lineTo(w,h-fold)
        shape.lineTo(w-fold,h)
        shape.lineTo(3+r,h)
        shape.quadTo(3,h,3,h-r)
        shape.closeSubpath()
        for dy,a in [(4.0,11),(2.8,17),(1.5,22),(.7,12)]:
            p.fillPath(shape.translated(0,dy),QColor(69,54,36,a))
        p.fillPath(shape,stock('#fffefa'))
        p.setPen(QPen(QColor('#acbac5' if opened else '#e1dacf'),.9))
        p.drawPath(shape)
        p.setPen(Qt.NoPen)
        flap=QPainterPath(QPointF(w-fold,h))
        flap.lineTo(w-fold,h-fold+3)
        flap.quadTo(w-fold,h-fold,w-fold+3,h-fold)
        flap.lineTo(w,h-fold)
        flap.closeSubpath()
        p.fillPath(flap.translated(-.7,-.6),QColor(106,88,66,32))
        p.fillPath(flap,QColor('#d5dfe5' if opened else '#ebe4d9'))
        p.end()

class PageNumber(QLabel):
    def __init__(self,text):
        super().__init__(text)
        self.setObjectName('number')
        self.setFixedSize(33 if len(text)<3 else 41,27)
        self.setAlignment(Qt.AlignCenter)
    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        w=self.width()
        stroke=QPainterPath(QPointF(1,8))
        stroke.lineTo(w-3,6)
        stroke.lineTo(w-1,19)
        stroke.lineTo(2,21)
        stroke.closeSubpath()
        p.fillPath(stroke,QColor('#e4ebee'))
        p.end()
        super().paintEvent(e)

class TitleFill(QStyledItemDelegate):
    """Fill the title's existing row, without adding another column or badge."""
    UsageRole=Qt.UserRole+2
    CompactedRole=Qt.UserRole+3
    colors=(('#f3e3b9','#f6ebce'),('#efcfd0','#f5dede'))
    @staticmethod
    def fill_width(width,tenths):
        if tenths<700:return 0
        if tenths>=1000:return width
        return max(0,min(width-1,round(width*tenths/1000)))

    def paint(self,painter,option,index):
        n=index.data(self.UsageRole)
        marked=bool(index.data(self.CompactedRole))
        warning=n is not None and n>=700
        if not warning and not marked:
            return super().paint(painter,option,index)
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing)
            selected=bool(option.state & QStyle.State_Selected)
            hovered=bool(option.state & QStyle.State_MouseOver)
            full=warning and n>=1000
            rect=option.rect.adjusted(0,1,-1,-1)
            frame=QRectF(rect).adjusted(.5,.5,-.5,-.5)
            painter.fillRect(option.rect,QColor('#edf0f1'))
            path=QPainterPath()
            path.addRoundedRect(frame,6,6)
            if warning:
                painter.fillPath(path,QColor('#f8f9f8'))
                fill=QRectF(frame)
                fill.setWidth(self.fill_width(rect.width(),n)-1)
                tint=QLinearGradient(fill.topLeft(),fill.topRight())
                left,right=self.colors[int(full)]
                tint.setColorAt(0,QColor(left))
                tint.setColorAt(1,QColor(right))
                shade=QPainterPath()
                shade.addRoundedRect(fill,6,6)
                painter.fillPath(shade,tint)
                if selected or hovered:
                    painter.setBrush(Qt.NoBrush)
                    painter.setPen(QPen(QColor('#748ea3' if selected else '#a8b7c3'),1.3 if selected else 1))
                    painter.drawPath(path)
            elif selected or hovered:
                painter.fillPath(path,QColor('#cedce5' if selected else '#dee4e7'))
            if marked:
                painter.setPen(Qt.NoPen)
                stripe=QRectF(frame.left()+4,frame.center().y()-8,4,16)
                painter.setBrush(QColor('#B9ACCB'))
                painter.drawRoundedRect(stripe,2,2)
            label=rect.adjusted(13 if marked else 7,0,-5,0)
            symbol=index.data(Qt.DecorationRole)
            if isinstance(symbol,QIcon) and not symbol.isNull():
                symbol.paint(painter,label.left(),label.center().y()-8,16,16)
                label.adjust(19,0,0,0)
            painter.setFont(option.font)
            painter.setPen(QColor('#354457'))
            shown=option.fontMetrics.elidedText(index.data(Qt.DisplayRole) or '',Qt.ElideRight,max(1,label.width()))
            painter.drawText(label,Qt.AlignLeft|Qt.AlignVCenter|Qt.TextSingleLine,shown)
        finally:
            painter.restore()
