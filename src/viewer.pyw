import sys, json, html, os
import copy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import PyQt5
from PyQt5.QtCore import QCoreApplication, Qt, QTimer, QPoint
# The wheel can encode its inferred path incorrectly on non-ASCII systems.
QCoreApplication.setLibraryPaths([str(Path(PyQt5.__file__).parent/'Qt5'/'plugins')])
from PyQt5.QtGui import QKeySequence, QTextOption, QColor, QPolygon, QPixmap, QPainter, QIcon
from PyQt5.QtWidgets import (QApplication, QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton,QLineEdit,QTreeWidget,QTreeWidgetItem,QScrollArea,QTextBrowser,QSizePolicy,
    QShortcut,QMessageBox,QSplitter,QAbstractItemView,QCheckBox)
from history import Library, flat, preview
import sidebar, sqlite3, equations, pictures
from PyQt5.QtCore import QRectF, QPointF
from PyQt5.QtGui import QTextDocument
from PyQt5.QtWidgets import QDialog
try:
    from markdown_it import MarkdownIt
    md=MarkdownIt('commonmark',{'html':False}).enable(['table','strikethrough'])
    equations.configure(md)
    pictures.configure(md)
    md.renderer.rules['link_close']=lambda *args: '</span>'
except ImportError:md=None

HERE=Path(__file__).resolve().parent
from paths import DATA
STATE=DATA/'bookmarks.json'
from garden import STYLE, Switch, Paper, CoastHeader, Note, PageNumber, icon, set_icon, TitleFill
import context_meter
from PyQt5.QtGui import QPen, QPalette
from PyQt5.QtCore import QSize

def layout(parent, cls=QVBoxLayout, margin=(0,0,0,0), gap=8):
    b=cls(parent)
    b.setContentsMargins(*margin)
    b.setSpacing(gap)
    return b
def row(box,gap=8):
    r=QHBoxLayout()
    r.setSpacing(gap)
    box.addLayout(r)
    return r
def label(s,name='meta'):
    w=QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    w.setText(s)
    return w
def button(s,fn,name='',toggle=False):
    w=QPushButton(s)
    w.setObjectName(name)
    w.setCursor(Qt.PointingHandCursor)
    w.setCheckable(toggle)
    w.clicked.connect(fn)
    return w

class Short(QLabel):
    def __init__(self,s,name,fn=None):
        super().__init__()
        self.full=flat(s)
        self.setObjectName(name)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.fn=fn
        if fn:self.setCursor(Qt.PointingHandCursor)
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.setText(self.fontMetrics().elidedText(self.full,Qt.ElideRight,max(1,self.contentsRect().width()-2)))
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.fn:self.fn()

class Divider(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(10)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor('#8997a3'),2,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(QPointF(1,5),QPointF(9,5))
        p.drawLine(QPointF(24,5),QPointF(self.width()-2,5))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#64788a'))
        p.translate(16.5,5)
        p.rotate(45)
        p.drawRoundedRect(QRectF(-2.8,-2.8,5.6,5.6),.6,.6)
        p.end()


class Body(QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setOpenExternalLinks(False)
        self.setOpenLinks(False)
        self.setAcceptDrops(False)
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.document().setDocumentMargin(2)
        self.document().setIndentWidth(24)
        self.document().setDefaultStyleSheet('p,li{line-height:145%;margin:5px 0} h1,h2,h3{font-size:17px;margin:12px 0 6px} pre,code{font-family:Consolas;background-color:#eef1f3} th,td{padding:5px;border:1px solid #d4dadd} table{border-collapse:collapse} blockquote{color:#627487}')
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.document().documentLayout().documentSizeChanged.connect(self.fit)
        self.missing=set()
        self.pics={}
        self.resources={}
        self.items=[]
        self.formulas=[]
        self.wrap=QTimer(self,singleShot=True,interval=55)
        self.wrap.timeout.connect(self.typeset)
        self.setMouseTracking(True)
    def loadResource(self,kind,url):
        if kind==QTextDocument.ImageResource:return self.resources.get(url.toString())
        return None
    def fit(self,*args):
        h=int(self.document().size().height())+8
        if self.height()!=h:self.setFixedHeight(h)
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.document().setTextWidth(max(30,self.viewport().width()))
        if (self.formulas or self.items) and not self.missing and e.oldSize().width()!=e.size().width():
            self.wrap.start()
        self.fit()
    def wheelEvent(self,e):e.ignore()
    def display(self,s,raw,uploads=(),generated=()):
        self.wrap.stop()
        self.missing.clear()
        self.pics.clear()
        self.resources.clear()
        self.items=[]
        self.formulas=[]
        if raw or not md:self.setPlainText(s)
        else:
            try:
                env={}
                self.markup=md.render(s.replace('\x02','').replace('\x03',''),env).replace('<pre>', '<pre style="white-space:pre-wrap">')
                # Keep binary data separate from searchable text, Markdown and clipboard.
                for src in uploads:
                    slot=pictures.register(env,src,'提问配图')
                    if '〔图片〕' in self.markup:self.markup=self.markup.replace('〔图片〕',slot,1)
                    else:self.markup+=slot
                lead=[]
                for src,title in generated:
                    if title:lead.append('<p><b>'+html.escape(title)+'</b></p>')
                    lead.append(pictures.register(env,src,title))
                self.markup=''.join(lead)+self.markup
                self.items=env.get('pictures',[])
                # Bound the decoded thumbnails retained by a single text block.
                remaining=96*1024*1024
                for i,(src,title) in enumerate(self.items):
                    if remaining<=0:break
                    pic=pictures.read(src)
                    if pic is not None:
                        self.resources['pic:'+str(i)]=pic
                        remaining-=pic.byteCount()
                self.formulas=env.get('equations',[])
                self.missing=set(self.formulas)
                if self.missing:
                    equations.request(self)
                self.typeset()
            except Exception:
                self.formulas=[]
                self.missing.clear()
                self.setPlainText(s)
        self.fit()
    def receive(self,key,pic):
        if key in self.missing:
            self.pics[key]=pic
            self.missing.remove(key)
            if not self.missing:self.wrap.start(1)
    def typeset(self):
        available=max(60,self.viewport().width()-44)
        def tag(m):
            i=int(m[1])
            if i>=len(self.formulas):return ""
            key=self.formulas[i]
            src,block=key
            pic=self.pics.get(key)
            if pic is None:
                content='〔公式排版中…〕' if key in self.missing else '<code>'+html.escape(src).replace('\n','<br>')+'</code>' 
            else:
                width=min(available,pic.width()/2)
                h=width*pic.height()/pic.width()
                name='eq:'+str(i)
                self.resources[name]=pic
                content=f'<img src="{name}" width="{round(width)}" height="{max(1,round(h))}" style="vertical-align:middle" alt="{html.escape(src,quote=True)}"/>'
            return '<p align="center" style="margin:10px 0;line-height:110%">'+content+'</p>' if block else content
        def markup():
            text=equations.TOKEN.sub(tag,self.markup)
            return pictures.TOKEN.sub(lambda m:pictures.tag(m,self.items,self.resources,available),text)
        self.setHtml(markup())
        # Lists and table cells can be narrower than the viewport.
        for _ in range(2):
            overflow=self.horizontalScrollBar().maximum()
            if not self.resources or not overflow or available<=70:break
            available=max(70,available-overflow-4)
            self.setHtml(markup())
        self.fit()
    def picture_at(self,point):
        pos=self.document().documentLayout().hitTest(point+QPoint(0,self.verticalScrollBar().value()),Qt.ExactHit)
        if 0<=pos<self.document().characterCount()-1:
            cursor=self.textCursor()
            cursor.setPosition(pos+1)
            name=cursor.charFormat().toImageFormat().name()
            if name.startswith('pic:') and name in self.resources:return name
        return None
    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)
        self.viewport().setCursor(Qt.PointingHandCursor if self.picture_at(event.pos()) else Qt.IBeamCursor)
    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event)
        name=self.picture_at(event.pos())
        if name and event.button()==Qt.LeftButton and not self.textCursor().hasSelection():
            src,title=self.items[int(name[4:])]
            pictures.show(self,src,title,self.resources[name])
    def mouseDoubleClickEvent(self,event):
        pos=self.cursorForPosition(event.pos()).position()
        for n in (pos,pos+1):
            cursor=self.textCursor()
            if not 0<n<self.document().characterCount():continue
            cursor.setPosition(n)
            name=cursor.charFormat().toImageFormat().name()
            if name.startswith('eq:') and name in self.resources:
                pic=self.resources[name]
                dialog=QDialog(self)
                dialog.setWindowTitle('公式')
                area=QScrollArea()
                area.setStyleSheet('background:#fffefa;border:0')
                area.setAlignment(Qt.AlignCenter)
                view=QLabel()
                view.setPixmap(QPixmap.fromImage(pic))
                area.setWidget(view)
                box=layout(dialog,margin=(10,10,10,10))
                box.addWidget(area)
                size=self.screen().availableGeometry().size()
                dialog.resize(min(int(size.width()*.9),max(380,pic.width()+64)),min(int(size.height()*.8),max(150,pic.height()+68)))
                dialog.exec_()
                dialog.deleteLater()
                return
        super().mouseDoubleClickEvent(event)


class Card(Note):
    def __init__(self,win,turn,no):
        super().__init__()
        self.win=win
        self.turn=turn
        self.body=None
        self.setObjectName('card')
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        box=self.box=layout(self,margin=(18,10,18,14),gap=3)
        top=row(box,9)
        self.num=PageNumber('%02d'%no)
        self.num.setAlignment(Qt.AlignCenter)
        top.addWidget(self.num)
        self.question_text=turn.q
        if turn.uploads and turn.q.startswith('# Files mentioned by the user'):
            self.question_text=turn.q.partition('# My request:')[-1].strip() or turn.q
        self.short_question=flat(equations.summary(self.question_text))
        self.q=Short(self.short_question,'question',self.toggle)
        top.addWidget(self.q,1)
        self.date=label(turn.when[5:].replace('-','/') if len(turn.when)==16 else turn.when,'date')
        self.date.setToolTip(turn.when)
        top.addWidget(self.date)
        self.star=button('',self.favorite,'star',True)
        self.star.setToolTip('收藏这一轮')
        self.star.setChecked(turn.key in win.stars)
        self.paint_star()
        top.addWidget(self.star)
        self.action=button('',self.toggle,'action')
        self.action.setIconSize(QSize(17,17))
        top.addWidget(self.action)
        self.qfull=label(turn.q,'question')
        self.qfull.setStyleSheet('font-size:15px;font-weight:400;color:#34465a;padding:4px 0px')
        self.qfull.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.qfull.setWordWrap(True)
        self.qfull.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        box.addWidget(self.qfull)
        self.mathquestion=None
        self.rich_question=bool(md and (turn.uploads or '![' in turn.q or equations.START.search(turn.q)))
        self.rule=Divider()
        box.addWidget(self.rule)
        prefix=f'〔{len(turn.generated)} 张图片〕 ' if turn.generated else ''
        excerpt=preview(equations.summary(turn.a)) if turn.a else ''
        self.peek=Short(prefix+excerpt or ('本轮没有最终回答' if turn.ended else '暂未读到最终回答'),'preview',self.toggle)
        self.peek.setContentsMargins(42,0,9,0)
        box.addWidget(self.peek)
        self.tools=QWidget()
        actions=layout(self.tools,QHBoxLayout,gap=4)
        self.copybtn=set_icon(button('复制回答',self.copy_answer,'plain'),'copy',size=15)
        actions.addWidget(self.copybtn)
        self.raw=set_icon(button('查看原文',self.render,'plain',True),'raw',size=15)
        actions.addWidget(self.raw)
        self.formula_tip=label('双击公式可放大','subtle')
        actions.addWidget(self.formula_tip)
        actions.addStretch()
        self.back=set_icon(button('收起本轮',self.fold_back,'plain'),'up',size=16)
        actions.addWidget(self.back)
        box.addWidget(self.tools)
        self.update_view()
    def copy_answer(self):
        QApplication.clipboard().setText(self.turn.a)
        self.copybtn.setText('已复制')
        self.copybtn.setIcon(icon('check'))
        QTimer.singleShot(1300,self.reset_copy)
    def reset_copy(self):
        self.copybtn.setText('复制回答')
        self.copybtn.setIcon(icon('copy'))
    def paint_star(self):
        saved=self.star.isChecked()
        self.star.setIcon(icon('star','#ba7c5f' if saved else '#96a4ad',18,'#e7ac85' if saved else 'none'))
        self.star.setIconSize(QSize(18,18))
        self.star.setAccessibleName('取消收藏' if saved else '收藏这一轮')
        self.star.setToolTip(self.star.accessibleName())
    def render(self):
        self.raw.setText('排版阅读' if self.raw.isChecked() else '查看原文')
        self.body.display(self.turn.a,self.raw.isChecked(),generated=self.turn.generated)
        if self.mathquestion:self.mathquestion.display(self.turn.q if self.raw.isChecked() else self.question_text,self.raw.isChecked(),uploads=self.turn.uploads)
        self.media_hint()
    def media_hint(self):
        widgets=[w for w in (self.mathquestion,self.body) if w]
        hints=[]
        if any(any(k.startswith('pic:') for k in w.resources) for w in widgets):hints.append('单击图片')
        if any(w.formulas for w in widgets):hints.append('双击公式')
        self.formula_tip.setText(' · '.join(hints)+'可放大')
        self.formula_tip.setVisible(bool(hints) and not self.raw.isChecked() and self.width()>520)
    def update_view(self):
        opened=self.turn.key in self.win.opened
        only=self.win.only.isChecked()
        detailed=opened and not only and bool(self.turn.a or self.turn.generated)
        self.q.setVisible(True)
        self.adjust_question()
        self.peek.setVisible(not only and not opened)
        self.back.setVisible(detailed and len(self.turn.a)>450)
        self.copybtn.setVisible(detailed and bool(self.turn.a))
        self.raw.setVisible(detailed and md is not None and bool(self.turn.a))
        self.action.setText('收起' if opened else '展开')
        self.action.setLayoutDirection(Qt.RightToLeft)
        self.action.setIcon(icon('up' if opened else 'down'))
        self.tools.setVisible(detailed)
        self.rule.setVisible(detailed or (not only and not opened))
        self.setProperty('open',opened)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()
        if detailed and self.body is None:
            self.body=Body()
            self.box.insertWidget(self.box.count()-1,self.body)
            self.render()
        if self.body:self.body.setVisible(detailed)
        if not opened:
            for attr in ('body','mathquestion'):
                widget=getattr(self,attr)
                if widget and any(k.startswith('pic:') for k in widget.resources):
                    self.box.removeWidget(widget)
                    widget.deleteLater()
                    setattr(self,attr,None)
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.date.setVisible(self.width()>530)
        if self.body:self.media_hint()
        self.adjust_question()
    def adjust_question(self):
        original=self.short_question
        full=self.turn.key in self.win.opened and (self.rich_question or '\n' in self.turn.q or self.win.only.isChecked() or self.q.fontMetrics().horizontalAdvance(original)>self.q.width()-5)
        if full and self.rich_question and self.mathquestion is None:
            self.mathquestion=Body()
            self.box.insertWidget(self.box.indexOf(self.rule),self.mathquestion)
            self.mathquestion.display(self.turn.q if self.raw.isChecked() else self.question_text,self.raw.isChecked(),uploads=self.turn.uploads)
        if self.mathquestion:self.mathquestion.setVisible(full)
        self.qfull.setVisible(full and not self.rich_question)
        self.q.full='你的提问' if full else original
        self.q.setText(self.q.fontMetrics().elidedText(self.q.full,Qt.ElideRight,max(1,self.q.width()-2)))
    def fold_back(self):
        self.toggle()
        pos=max(0,self.y()-10)
        QTimer.singleShot(10,lambda:self.win.scroll.verticalScrollBar().setValue(pos))
    def toggle(self):
        self.win.opened.symmetric_difference_update({self.turn.key})
        self.update_view()
    def favorite(self,yes):
        self.win.mark(self.turn.key,yes)
        self.star.setChecked(self.turn.key in self.win.stars)
        self.paint_star()

def active_icon():
    pix=QPixmap(32,32)
    pix.fill(Qt.transparent)
    painter=QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor('#449677'))
    painter.drawEllipse(6,6,20,20)
    painter.end()
    pix.setDevicePixelRatio(2)
    icon=QIcon()
    for mode in (QIcon.Normal,QIcon.Active,QIcon.Selected):
        icon.addPixmap(pix,mode)
    return icon

class JumpButton(QPushButton):
    def __init__(self):
        super().__init__()
        self.setObjectName('jump')
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.full=''
    def fit(self):
        text=self.fontMetrics().elidedText(self.full,Qt.ElideRight,max(1,self.width()-46))
        self.setText(text.replace('&','&&'))
    def resizeEvent(self,e):
        super().resizeEvent(e)
        self.fit()

class Tree(QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setHeaderHidden(True)
        self.setIndentation(16)
        self.setAnimated(False)
        self.setExpandsOnDoubleClick(False)
        self.setUniformRowHeights(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setTextElideMode(Qt.ElideRight)
        self.setCursor(Qt.PointingHandCursor)
    def drawBranches(self,painter,rect,index):
        if not self.model().hasChildren(index):return
        x,y=rect.right()-7,rect.center().y()
        offsets=[(-4,-2),(0,2),(4,-2)] if self.isExpanded(index) else [(-2,-4),(2,0),(-2,4)]
        painter.save()
        painter.setRenderHint(painter.Antialiasing)
        painter.setPen(QPen(QColor('#708597'),1.45,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        painter.drawPolyline(QPolygon([QPoint(x+dx,y+dy) for dx,dy in offsets]))
        painter.restore()
    def mousePressEvent(self,e):
        item=self.itemAt(e.pos())
        if item and e.button()==Qt.LeftButton and item.data(0,Qt.UserRole) is None:
            item.setExpanded(not item.isExpanded())
            return
        super().mousePressEvent(e)

from harbor import HarborWindow

def scan_reader(lib,archive,force):
    changed=lib.scan(archive,force)
    try:
        nav=sidebar.settings(lib.base) if hasattr(lib,'base') else None
        return changed,nav,False
    except (sqlite3.Error,OSError,ValueError,TypeError,RecursionError):
        return changed,None,True


class Reader(HarborWindow):
    def __init__(self,lib=None,state=STATE):
        super().__init__()
        self.lib=lib or Library()
        self.state=state
        self.opened=set()
        self.stars=self.read_stars()
        self.selected=os.getenv('CODEX_READER_INITIAL_CHAT','')
        self.cards=[]
        self.matches=[]
        self.readings={}
        self.nav=None
        self.active=''
        self.dot=active_icon()
        self.branch_parents={}
        self.route_failed=False
        self.user_folds={}
        self.visible_items={}
        self.parents={}
        self.filtering=False
        self.current_index=-1
        self.setObjectName('root')
        self.setWindowTitle('Codex Lighthouse · Codex 灯塔')
        self.setWindowIcon(QIcon(str(APP_ICON)))
        self.setStyleSheet(STYLE)
        self.resize(1322,888)
        self.setMinimumSize(790,500)
        main=layout(self,QHBoxLayout)
        split=QSplitter()
        main.addWidget(split)
        split.setHandleWidth(1)
        left=Paper('#edf0f1')
        left.setObjectName('left')
        left.setMinimumWidth(240)
        side=layout(left,margin=(17,21,17,15),gap=10)
        name=row(side,8)
        logo=label('')
        logo.setPixmap(icon('folio',size=28).pixmap(28,28))
        name.addWidget(logo)
        name.addWidget(label('对话回顾','logo'),1)
        reload=set_icon(button('',lambda:self.refresh(True),'refresh'),'refresh',size=17)
        reload.setAccessibleName('刷新')
        reload.setToolTip('刷新  F5')
        name.addWidget(reload)
        side.addSpacing(2)
        self.search=QLineEdit()
        self.search.setPlaceholderText('搜索分区、项目或对话')
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon('search','#8094a3',16),QLineEdit.LeadingPosition)
        palette=self.search.palette()
        palette.setColor(QPalette.PlaceholderText,QColor('#768796'))
        self.search.setPalette(palette)
        side.addWidget(self.search)
        self.jump=JumpButton()
        self.jump.clicked.connect(self.jump_current)
        side.addWidget(self.jump)
        self.counter=Short('','subtle')
        self.counter.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        opts=row(side,4)
        opts.addWidget(self.counter,1)
        self.favorites=set_icon(button('只看收藏',self.filter,'side',True),'star',size=16)
        opts.addWidget(self.favorites)
        self.branches=Switch('显示分支')
        self.branches.setToolTip('显示主对话下的分支。搜索和收藏会单独查找分支。')
        self.branches.clicked.connect(self.toggle_branches)
        self.list=Tree()
        self.list.setItemDelegate(TitleFill(self.list))
        self.list.setIconSize(QSize(16,16))
        self.list.itemExpanded.connect(lambda it:self.save_fold(it,True))
        self.list.itemCollapsed.connect(lambda it:self.save_fold(it,False))
        self.list.currentItemChanged.connect(self.on_pick)
        side.addWidget(self.list,1)
        bottom=row(side)
        bottom.addWidget(self.branches)
        bottom.addStretch()
        self.archive=Switch('包含归档')
        self.archive.setToolTip('包含已归档对话')
        bottom.addWidget(self.archive)
        divider=QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet('background:#d3d9dc')
        side.addWidget(divider)
        foot=row(side,5)
        seal=label('')
        seal.setPixmap(icon('shield','#6b7f91').pixmap(16,16))
        foot.addWidget(seal)
        self.status=label('正在读取…','subtle')
        foot.addWidget(self.status,1)
        split.addWidget(left)
        right=Paper('#f5f1ea')
        content=layout(right,gap=0)
        banner=CoastHeader()
        heading=layout(banner,margin=(30,22,15,15),gap=5)
        heading.addStretch(1)
        self.where=Short('','where',self.reveal)
        heading.addWidget(self.where)
        self.title=Short('','title')
        heading.addWidget(self.title)
        heading.addStretch(1)
        content.addWidget(banner)
        controls=row(content,6)
        controls.setContentsMargins(31,2,27,14)
        self.count=label('')
        self.count.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        controls.addWidget(self.count,1)
        self.only=set_icon(button('只看提问',self.questions_only,'mode',True),'question')
        controls.addWidget(self.only)
        controls.addWidget(set_icon(button('全部收起',lambda:self.expand(False)),'collapse'))
        controls.addWidget(set_icon(button('全部展开',lambda:self.expand(True),'expand'),'expand','#ffffff'))
        end=set_icon(button('',self.bottom),'last',size=17)
        end.setToolTip('到末尾  Ctrl + End')
        end.setAccessibleName('到末尾')
        controls.addWidget(end)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        content.addWidget(self.scroll,1)
        split.addWidget(right)
        split.setSizes([311,859])
        split.setStretchFactor(0,0)
        split.setStretchFactor(1,1)
        split.setCollapsible(0,False)
        split.setCollapsible(1,False)
        self.archive.clicked.connect(lambda:self.refresh(True))
        self.delay=QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.filter)
        self.search.textChanged.connect(lambda:self.delay.start(160))
        self.search.returnPressed.connect(self.filter)
        QShortcut(QKeySequence.Find,self,activated=self.focus_search)
        QShortcut(QKeySequence('Escape'),self,activated=self.search.clear)
        QShortcut(QKeySequence('F5'),self,activated=lambda:self.refresh(True))
        QShortcut(QKeySequence('Ctrl+End'),self,activated=self.bottom)
        self.timer=QTimer(self)
        self.scan_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='reader')
        self.pending_scan=None
        self.timer.timeout.connect(self.periodic_refresh)
        self.refresh(True)
        self.attach_coast(banner,split,left)
        self.timer.start(5000)
    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()
    def bottom(self):
        b=self.scroll.verticalScrollBar()
        b.setValue(b.maximum())
    def read_stars(self):
        try:
            entries=json.loads(self.state.read_text(encoding='utf8'))
            return {key for key in entries if isinstance(key,str)} if isinstance(entries,list) else set()
        except (OSError,ValueError,TypeError,RecursionError):return set()
    def mark(self,key,yes):
        saved=self.read_stars()
        if yes:saved.add(key)
        else:saved.discard(key)
        try:
            self.state.parent.mkdir(parents=True,exist_ok=True)
            temp=self.state.with_suffix('.tmp')
            temp.write_text(json.dumps(sorted(saved)),encoding='utf8')
            temp.replace(self.state)
            self.stars=saved
            if self.favorites.isChecked():QTimer.singleShot(0,self.filter)
        except OSError:QMessageBox.warning(self,'收藏失败','无法写入本地用户数据目录。')
    def periodic_refresh(self):
        if self.pending_scan is not None:
            return
        if type(self.lib) is not Library:
            self.refresh()
            return
        # scan() replaces the lists but updates cache in place.
        snapshot=copy.copy(self.lib)
        snapshot.cache=self.lib.cache.copy()
        job=self.scan_pool.submit(scan_reader,snapshot,self.archive.isChecked(),False)
        self.pending_scan=(job,snapshot)
        QTimer.singleShot(25,self.finish_scan)

    def finish_scan(self):
        if self.pending_scan is None:
            return
        job,snapshot=self.pending_scan
        if not job.done():
            QTimer.singleShot(25,self.finish_scan)
            return
        self.pending_scan=None
        try:
            data=job.result()
        except (OSError,ValueError,sqlite3.Error):
            data=None
        else:
            self.lib=snapshot
        self.apply_refresh(data)

    def closeEvent(self,event):
        self.timer.stop()
        self.pending_scan=None
        self.scan_pool.shutdown(wait=False,cancel_futures=True)
        super().closeEvent(event)

    def refresh(self,force=False):
        # A direct user action supersedes any outstanding periodic snapshot.
        self.pending_scan=None
        try:
            data=scan_reader(self.lib,self.archive.isChecked(),force)
        except OSError:
            data=None
        self.apply_refresh(data)

    def apply_refresh(self,data):
        if data is None:
            self.status.setText('读取失败，稍后自动重试')
            return
        changed,nav,problem=data
        saved=self.read_stars()
        if saved!=self.stars:
            self.stars=saved
            changed=True
        if not problem and nav!=self.nav:
            self.nav=nav
            changed=True
        if problem!=self.route_failed:
            self.route_failed=problem
            changed=True
        if changed:self.filter(keep=True)
        message='本机只读   ·   每 5 秒更新'
        if problem:message='分区读取失败，稍后自动重试'
        elif self.lib.errors:message='有 %s 个文件暂时无法读取'%self.lib.errors
        self.status.setText(message)
    def toggle_branches(self,checked):
        if not checked and not self.filtering:
            self.selected=self.branch_parents.get(self.selected,self.selected)
        for uid in self.branch_parents.values():
            self.user_folds.pop(uid,None)
        self.filter(keep=True)
    def mark_active(self,roots):
        uid=sidebar.current_id(self.nav) if not self.route_failed else ''
        self.branch_parents={}
        current=None
        for node,path in sidebar.walk(roots):
            if not node.chat:continue
            if path and path[-1].chat:
                self.branch_parents[node.key]=next(n.key for n in path if n.chat)
            if uid==node.key:current=node
        self.active=uid if current else ''
        self.jump.setEnabled(bool(current))
        self.jump.setIcon(self.dot if current else QIcon())
        self.jump.full='当前  ·  '+current.title if current else '未识别到当前本地对话'
        self.jump.fit()
        self.jump.setToolTip(('Codex 最近打开的对话 · '+html.escape(current.title)+'\n点击定位，必要时清除筛选并显示对应分支。') if current else '未找到匹配的本地对话，暂不显示绿点。')
        if not self.selected and current:
            self.selected=self.branch_parents.get(uid,uid)
    def jump_current(self):
        self.refresh()
        uid=self.active
        if not uid:return
        self.search.clear()
        self.favorites.setChecked(False)
        if uid in self.branch_parents:
            self.branches.setChecked(True)
            for parent in self.branch_parents.values():self.user_folds.setdefault(parent,False)
        self.filter(keep=True)
        item=self.visible_items.get(uid)
        if item is None:return
        self.list.setCurrentItem(item)
        self.reveal()
        self.list.setFocus()
    def on_pick(self,item,previous):
        if item is not None:
            i=item.data(0,Qt.UserRole)
            if i is not None and i!=self.current_index:self.choose(i)
    def save_fold(self,item,opened):
        if not self.filtering:self.user_folds[item.data(0,Qt.UserRole+1)]=opened
    def reveal(self):
        item=self.visible_items.get(self.selected)
        if item:
            parent=item.parent()
            while parent:
                parent.setExpanded(True)
                parent=parent.parent()
            self.list.scrollToItem(item)
    def set_path(self,path):
        self.where.full=path
        self.where.setText(self.where.fontMetrics().elidedText(path,Qt.ElideMiddle,max(1,self.where.width()-2)))
        self.where.setToolTip(html.escape(path)+'  ·  点击定位到侧边栏')
    def filter(self,*args,keep=False):
        self.delay.stop()
        terms=self.search.text().casefold().split()
        self.filtering=bool(terms or self.favorites.isChecked())
        try:
            roots=sidebar.build(self.nav,self.lib.chats,self.archive.isChecked())
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError):
            self.nav=None
            self.route_failed=True
            roots=sidebar.build(None,self.lib.chats)
        self.mark_active(roots)
        self.readings=context_meter.by_thread(getattr(self.lib,'segments',{}),self.nav)
        project_chats={n.key for n,parents in sidebar.walk(roots) if n.chat and any(p.kind=='project' for p in parents)}
        show_branches=self.branches.isChecked() or self.filtering
        matches=[]
        self.parents={}
        self.visible_items={}
        old=self.matches
        oldrow=self.current_index
        self.list.blockSignals(True)
        self.list.setUpdatesEnabled(False)
        self.list.setAutoScroll(False)
        pos=self.list.verticalScrollBar().value()
        self.list.clear()
        pick=None
        nodes_by_key={}
        def add(node,parent,path):
            nonlocal pick
            chat=node.chat
            index=None
            if chat:
                common=(' '.join(path)+' '+chat.title+' '+chat.project).casefold()
                need=[t for t in terms if t not in common]
                turns=[(n,t) for n,t in enumerate(chat.turns,1)
                       if (not self.favorites.isChecked() or t.key in self.stars)
                       and (not need or all(x in (t.when+' '+t.q+' '+t.a).casefold() for x in need))]
                if turns or (not chat.turns and not need and not self.favorites.isChecked()):
                    index=len(matches)
                    matches.append((chat,turns))
                    self.parents[chat.uid]='  /  '.join(path)
                    if chat.uid==self.selected:pick=index
            item=QTreeWidgetItem()
            item.setData(0,Qt.UserRole+1,node.key)
            if index is not None:
                item.setData(0,Qt.UserRole,index)
                self.visible_items[chat.uid]=item
            if not chat or show_branches:
                for child in node.children:add(child,item,path+[node.title])
            if index is None and not item.childCount() and self.filtering:return
            parent.addChild(item)
            nodes_by_key[node.key]=item
            title=node.title
            if not chat:
                font=item.font(0)
                font.setBold(node.kind=='section')
                font.setPixelSize(14 if node.kind=='section' else 13)
                item.setFont(0,font)
                item.setForeground(0,QColor('#2f465b' if node.kind=='section' else '#4b6579'))
                if node.kind=='project':item.setIcon(0,icon('folder','#718ca1'))
                if node.kind=='project':title+='  ·  '+str(item.childCount())
            elif index is None or not chat.turns:
                item.setForeground(0,QColor('#74828c'))
                if not chat.turns:title+='  ·  暂无正文'
            item.setText(0,title)
            hint=' / '.join(path+[node.title])
            if chat and chat.turns:hint+='  ·  '+str(len(chat.turns))+' 轮'
            if chat and item.childCount():hint+='  ·  点击左侧箭头查看分支'
            if chat and node.key==self.active:
                item.setIcon(0,self.dot)
                hint+='  ·  Codex 最近打开'
            if chat:
                reading=self.readings.get(chat.uid)
                if reading:
                    item.setData(0,TitleFill.UsageRole,reading.tenths)
                    usage=reading.detail(chat.uid in project_chats)
                else:usage='上下文用量暂无数据'
                if chat.compact_count:
                    item.setData(0,TitleFill.CompactedRole,True)
                    usage+=f'\n上下文已压缩 {chat.compact_count} 次'
                    if chat.last_compact:usage+=f'  ·  最近一次 {chat.last_compact}'
                item.setData(0,Qt.AccessibleDescriptionRole,usage)
                hint+='\n'+usage
            item.setToolTip(0,'<qt>'+html.escape(hint).replace('\n','<br>')+'</qt>')
            return item
        root=self.list.invisibleRootItem()
        for n in roots:add(n,root,[])
        self.matches=matches
        if matches:
            if pick is None:
                pick=max(range(len(matches)),key=lambda i:matches[i][0].modified)
            item=self.visible_items[matches[pick][0].uid]
            self.list.setCurrentItem(item)
        for node,_ in sidebar.walk(roots):
            item=nodes_by_key.get(node.key)
            if item and item.childCount():
                item.setExpanded(self.filtering or self.user_folds.get(node.key,True if node.chat else node.expanded))
        self.list.doItemsLayout()
        self.list.verticalScrollBar().setValue(pos if keep and old else 0)
        self.list.setAutoScroll(True)
        self.list.setUpdatesEnabled(True)
        self.list.blockSignals(False)
        if not old:QTimer.singleShot(0,self.list.scrollToTop)
        total=len(matches)
        branches=sum(1 for n,parents in sidebar.walk(roots) if parents and parents[-1].chat and n.key in self.visible_items)
        self.counter.full=('%d 对话 · %d 分支'%(total-branches,branches)) if show_branches else '%d 个主对话'%total
        self.counter.setToolTip(self.counter.full)
        self.counter.setText(self.counter.fontMetrics().elidedText(self.counter.full,Qt.ElideRight,max(1,self.counter.width()-2)))
        if keep and matches and 0<=oldrow<len(old) and old[oldrow]==matches[pick]:
            self.current_index=pick
            self.set_path(self.parents[self.selected])
            return
        self.choose(pick if matches else -1,keep)
    def choose(self,i,keep=False):
        self.current_index=i
        y=self.scroll.verticalScrollBar().value()
        stream=Paper('#f5f1ea')
        stream.setObjectName('stream')
        box=layout(stream,margin=(26,0,22,28),gap=6)
        self.cards=[]
        if i<0:
            self.set_path('对话回顾')
            self.title.full='没有匹配的对话'
            self.count.setText('0 轮')
            box.addWidget(label('请调整搜索词或筛选条件。' if self.lib.chats else '尚未找到本地对话。'))
        else:
            c,turns=self.matches[i]
            keep=keep and self.selected==c.uid
            self.selected=c.uid
            self.set_path(self.parents[c.uid])
            self.title.full=c.title
            if not turns:
                box.addWidget(label('本地仅有对话标题，暂未读到提问和回答。'))
            self.count.setText('%d 轮提问'%len(turns))
            for no,t in turns:
                card=Card(self,t,no)
                box.addWidget(card)
                self.cards.append(card)
        self.title.setToolTip('<qt>'+html.escape(self.title.full)+'</qt>')
        self.title.setText(self.title.fontMetrics().elidedText(self.title.full,Qt.ElideRight,max(1,self.title.width()-2)))
        box.addStretch(1)
        self.scroll.setWidget(stream)
        if keep:QTimer.singleShot(50,lambda:self.scroll.verticalScrollBar().setValue(y))
    def questions_only(self):
        self.expand(False)
    def expand(self,yes):
        for card in self.cards:
            if yes:self.opened.add(card.turn.key)
            else:self.opened.discard(card.turn.key)
            card.update_view()

APP_ICON = HERE.parent/'assets'/'lighthouse.ico'

def main():
    # Give the Qt window its own taskbar identity before creating any HWND.
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            'CodexLighthouse.Reader.Desktop')

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps,True)
    app=QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(APP_ICON)))
    app.setApplicationName('Codex Lighthouse')
    app.setApplicationVersion('1.0.0')
    win=Reader()
    area=app.primaryScreen().availableGeometry()
    win.resize(min(area.width()-36,1322),min(area.height()-36,888))
    win.move(area.center()-win.rect().center())
    win.show()
    if '--smoke' in sys.argv:QTimer.singleShot(800,win.close)
    return app.exec_()

if __name__=='__main__':sys.exit(main())


