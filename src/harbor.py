"""Frameless reader window with a paper coastline and fixed window controls."""
from math import cos, sin, exp
from time import perf_counter
from pathlib import Path
from PyQt5.QtCore import Qt, QEvent, QPoint, QPointF, QRect, QRectF, QTimer
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap, QPainterPath, QCursor, QRadialGradient
from PyQt5.QtWidgets import (QWidget, QAbstractButton, QGraphicsDropShadowEffect,
                             QApplication, QLabel)


class CaptionButton(QAbstractButton):
    def __init__(self, parent, action, callback):
        super().__init__(parent)
        self.action = action
        self.clicked.connect(callback)
        self.setCursor(Qt.ArrowCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.rename(action)

    def rename(self, text):
        self.setAccessibleName(text)
        self.setToolTip(text)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width()/2, self.height()/2)
        active = self.underMouse() or self.hasFocus() or self.isDown()
        close = self.action == '关闭'
        if active:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#e4a08b' if close else '#c9dce6'))
            w = self.width()-3
            p.drawRoundedRect(QRectF(-w/2,-14,w,28),7,7)
        p.setPen(QPen(QColor('#612f29' if close and active else '#233f55'),1.7,
                      Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        if self.isDown():
            p.translate(0,1)
        if close:
            p.drawLine(-5,-5,5,5)
            p.drawLine(-5,5,5,-5)
        elif self.action == '最小化':
            p.drawLine(-6,0,6,0)
        elif self.window().isMaximized():
            p.drawRect(QRectF(-6,-3,9,9))
            p.drawPolyline(QPoint(-3,-5),QPoint(-3,-6),QPoint(6,-6),QPoint(6,3),QPoint(5,3))
        else:
            p.drawRoundedRect(QRectF(-5.5,-5.5,11,11),1,1)
        p.end()

    def enterEvent(self,event):
        self.update()

    def leaveEvent(self,event):
        self.update()


class Coast(QWidget):
    """Hover animates independent paper elements. Caption buttons are siblings."""
    def __init__(self,parent):
        super().__init__(parent)
        self.source = QPixmap(str(Path(__file__).resolve().parents[1]/'assets'/'harbor.png'))
        self.scaled = QPixmap()
        self.motion = QPointF()
        self.power = 0.
        self.phase = 0.
        self.last = 0.
        self.clock = QTimer(self)
        self.clock.setTimerType(Qt.PreciseTimer)
        self.clock.timeout.connect(self.step)
        self.setMouseTracking(True)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setColor(QColor(49,36,29,92))
        shadow.setOffset(1,5)
        shadow.setBlurRadius(12)
        self.setGraphicsEffect(shadow)

    def wake(self):
        if self.clock.isActive() or self.source.isNull():
            return
        self.last = perf_counter()
        hz = self.screen().refreshRate() or 60
        self.clock.start(round(1000/min(144,max(60,hz))))

    def enterEvent(self,event):
        self.wake()

    def mouseMoveEvent(self,event):
        self.wake()

    def leaveEvent(self,event):
        self.wake()

    def hideEvent(self,event):
        self.rest()

    def rest(self):
        self.clock.stop()
        self.power = self.phase = 0.
        self.motion = QPointF()

    def step(self):
        if not self.isVisible() or self.window().isMinimized():
            self.rest()
            return
        pos = self.mapFromGlobal(QCursor.pos())
        now = perf_counter()
        dt = min(.05,max(0.,now-self.last))
        self.last = now
        inside = self.rect().contains(pos) and (self.window().isActiveWindow() or self.window().testAttribute(Qt.WA_DontShowOnScreen))
        target = QPointF()
        if inside:
            target = QPointF(pos.x()/self.width()*2-1,pos.y()/self.height()*2-1)
        self.motion += (target-self.motion)*(1-exp(-dt*7))
        self.power += (float(inside)-self.power)*(1-exp(-dt*(6 if inside else 5)))
        self.phase += dt
        if not inside and self.power<.003:
            self.rest()
        self.update()

    def draw_bird(self,p,box,joint,t,offset):
        # Independent wing rotations share a shoulder; the two gulls glide
        # at different heights and slightly different frequencies.
        x,y = joint
        p.save()
        p.translate(self.power*(21*sin(1.45*t+offset)+18*self.motion.x()),
                    self.power*(9*sin(2.35*t+offset)-8+9*self.motion.y()))
        angle = self.power*(9*sin(4.3*t+offset)+2.5*sin(8.6*t+offset))
        for side in (-1,1):
            p.save()
            p.translate(x,y)
            p.rotate(side*angle)
            p.translate(-x,-y)
            clip = QRectF(box)
            if side==-1:
                clip.setRight(x+1)
            else:
                clip.setLeft(x-1)
            p.drawPixmap(clip,self.source,clip)
            p.restore()
        p.restore()

    def draw_light(self,p,t):
        # Warm light falls off before it reaches the roof and the cliff.
        flicker = .5+.5*cos(2.6*t)
        center = QPointF(1139+28*sin(2.25*t),153)
        glow = QRadialGradient(center,92+25*flicker)
        glow.setColorAt(0,QColor(255,255,222,215))
        glow.setColorAt(.45,QColor(255,209,106,100))
        glow.setColorAt(1,QColor(255,180,76,0))
        p.setOpacity(self.power*(.35+.65*flicker))
        p.fillRect(QRectF(992,31,295,240),glow)
        p.setOpacity(1)

    def paintEvent(self,event):
        p = QPainter(self)
        w = self.width()-12
        pixels = round(w*self.devicePixelRatioF())
        if self.source.isNull():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#fff9ed'))
            p.drawRoundedRect(QRectF(6+w*.761-max(48,w*.135),4+w*.239-19,
                                     max(96,w*.27),38),14,14)
            p.end()
            return
        if self.scaled.width()!=pixels:
            self.scaled = self.source.scaledToWidth(pixels,Qt.SmoothTransformation)
        p.translate(6,4)
        p.scale(w/2172,w/2172)
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        field = QRectF(0,0,2172,724)
        body = QPainterPath()
        body.addRect(field)
        body.addRect(QRectF(579,223,167,74))
        body.addRect(QRectF(684,146,160,74))
        p.save()
        p.setClipPath(body)
        p.drawPixmap(field,self.scaled,QRectF(self.scaled.rect()))
        p.restore()
        t = self.phase
        self.draw_bird(p,QRectF(579,223,167,74),(668,272),t,0)
        self.draw_bird(p,QRectF(684,146,160,74),(771,195),t*.83,1.65)
        if self.power:
            self.draw_light(p,t)
        p.end()


class Grip(QWidget):
    def __init__(self,parent,edges,cursor):
        super().__init__(parent)
        self.edges = edges
        self.setCursor(cursor)
        self.anchor = None

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            win = self.window()
            if not win.windowHandle().startSystemResize(self.edges):
                self.anchor = (event.globalPos(),win.geometry())

    def mouseReleaseEvent(self,event):
        self.anchor = None

    def mouseMoveEvent(self,event):
        if self.anchor is None or not event.buttons() & Qt.LeftButton:
            return
        start,old = self.anchor
        d = event.globalPos()-start
        r = QRect(old)
        win = self.window()
        if self.edges & Qt.LeftEdge:
            r.setLeft(min(old.left()+d.x(),old.right()-win.minimumWidth()+1))
        if self.edges & Qt.RightEdge:
            r.setRight(old.right()+d.x())
        if self.edges & Qt.TopEdge:
            r.setTop(min(old.top()+d.y(),old.bottom()-win.minimumHeight()+1))
        if self.edges & Qt.BottomEdge:
            r.setBottom(old.bottom()+d.y())
        win.setGeometry(r)


class HarborWindow(QWidget):
    def __init__(self):
        super().__init__(None,Qt.Window|Qt.FramelessWindowHint|Qt.WindowSystemMenuHint|
                         Qt.WindowMinMaxButtonsHint|Qt.WindowCloseButtonHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.banner = None
        self.drag = None

    def attach_coast(self,banner,split,side):
        self.split = split
        self.coast = Coast(self)
        self.caption = [CaptionButton(self,'最小化',self.showMinimized),
                        CaptionButton(self,'最大化',self.toggle_size),
                        CaptionButton(self,'关闭',self.close)]
        L,R,T,B = Qt.LeftEdge,Qt.RightEdge,Qt.TopEdge,Qt.BottomEdge
        self.grips = [Grip(self,edge,cursor) for edge,cursor in (
            (L,Qt.SizeHorCursor),(R,Qt.SizeHorCursor),(T,Qt.SizeVerCursor),(B,Qt.SizeVerCursor),
            (T|L,Qt.SizeFDiagCursor),(T|R,Qt.SizeBDiagCursor),
            (B|L,Qt.SizeBDiagCursor),(B|R,Qt.SizeFDiagCursor))]
        for button in self.caption:
            button.raise_()
            button.installEventFilter(self)
        self.banner = banner
        for item in [banner,self.title,self.coast,side]+side.findChildren(QLabel):
            item.installEventFilter(self)
        split.splitterMoved.connect(self.position_coast)
        self.arrange()

    def toggle_size(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def eventFilter(self,obj,event):
        t = event.type()
        if isinstance(obj,CaptionButton):
            if t==QEvent.Enter:self.coast.wake()
            return False
        if obj is self.banner and t==QEvent.Resize:
            self.position_coast()
        if t==QEvent.MouseButtonDblClick and event.button()==Qt.LeftButton:
            self.drag = None
            self.toggle_size()
            return True
        if t==QEvent.MouseButtonPress and event.button()==Qt.LeftButton:
            self.drag = event.globalPos()-self.pos()
            return True
        if t==QEvent.MouseButtonRelease:
            self.drag = None
        if t==QEvent.MouseMove and self.drag is not None and event.buttons() & Qt.LeftButton:
            pos = event.globalPos()
            if (pos-self.pos()-self.drag).manhattanLength()<QApplication.startDragDistance():
                return True
            if self.isMaximized():
                fraction = self.drag.x()/self.width()
                self.showNormal()
                self.drag = QPoint(round(self.width()*fraction),self.layout().contentsMargins().top()+29)
                self.move(pos-self.drag)
            if self.windowHandle().startSystemMove():
                self.drag = None
            else:
                self.move(pos-self.drag)
            return True
        return super().eventFilter(obj,event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.arrange()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange:
            self.arrange()

    def moveEvent(self,event):
        super().moveEvent(event)
        if self.banner and self.isVisible():
            self.position_coast()

    def arrange(self):
        if not self.banner:
            return
        full = self.isMaximized()
        extra = 0 if full else min(1,max(0,(self.width()-790)/470),max(0,(self.height()-500)/235))
        top,right = round(78*extra),round(152*extra)
        self.layout().setContentsMargins(0,top,right,0)
        self.layout().activate()
        self.caption[1].rename('还原' if full else '最大化')
        self.position_coast()

    def position_coast(self,*args):
        margins = self.layout().contentsMargins()
        top,right = margins.top(),margins.right()
        w,h = self.width()-right,self.height()-top
        for grip,rect in zip(self.grips,(
            (0,top,5,h),(w-5,top,5,h),(0,top,w,5),(0,top+h-5,w,5),
            (0,top,10,10),(w-10,top,10,10),(0,top+h-10,10,10),(w-10,top+h-10,10,10))):
            grip.setGeometry(*rect)
            grip.setVisible(not self.isMaximized())
        # Account for the work area if the window is dragged partially off screen.
        screen = QApplication.screenAt(self.geometry().center()) or self.screen()
        area = screen.availableGeometry()
        edge = max(0,min(right,24+self.geometry().right()-area.right()))
        above = max(0,min(top,20+area.top()-self.y()))
        available = self.banner.width()+right-edge
        width = max(315,min(552,349+round((top-above)*2.6),available-180))
        x = self.width()-edge-width-6
        y = max(above,top+108-round(width/3)-4)
        self.coast.setGeometry(x,y,width+12,round(width/3)+8)
        pitch = max(28,round(width*.078))
        center = x+6+round(width*.761)
        cy = y+4+round(width*.239)
        for i,btn in enumerate(self.caption):
            btn.setGeometry(center+(i-1)*pitch-pitch//2,cy-16,pitch,32)
        reserve = max(134,width-right+edge-11)
        self.banner.layout().setContentsMargins(31,13,reserve,25)
