"""Render the real reader with an in-memory fictional notebook. No desktop capture."""
import os, sys, runpy, tempfile, io
from pathlib import Path
from PIL import Image
from PyQt5.QtCore import QEventLoop, QTimer, QPoint, QSize, Qt, QBuffer, QIODevice
from PyQt5.QtGui import QPixmap, QColor, QPainter, QFont
from PyQt5.QtWidgets import QApplication

repo=Path(__file__).resolve().parents[1]
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else repo
out=repo/'docs/screenshots'
tmp=tempfile.TemporaryDirectory()
os.environ.update(CODEX_HOME=tmp.name+'/empty',LOCALAPPDATA=tmp.name,CODEX_READER_INITIAL_CHAT='')
sys.path.insert(0,str(root/'src'))
Reader=runpy.run_path(str(root/'src/viewer.pyw'))['Reader']
from history import Chat,Turn
import equations,sidebar
from context_meter import Reading
from sidebar import Node

def wait(ms):
    loop=QEventLoop()
    QTimer.singleShot(ms,loop.quit)
    loop.exec_()

def capture(widget):
    data=QBuffer()
    data.open(QIODevice.WriteOnly)
    widget.grab().save(data,'PNG')
    return Image.open(io.BytesIO(bytes(data.data()))).convert('RGB')

class Demo:
    errors=0
    segments={str(i):{'sample':Reading(n,1000)} for i,n in enumerate([700,1000,480,280,860,170,220,520,610])}
    def scan(self,*args):
        qa=[
            ('抛两枚公平硬币，至少有一枚正面的概率是多少？',
             r"""先看反面。两枚都是反面时，才会一次正面也没有。
\[
P(\text{at least one head}) = 1 - \left(\frac{1}{2}\right)^2 = \frac{3}{4}
\]
也可以把结果写成 **正正、正反、反正、反反**。前面三种都符合条件。"""),
            ('如果换成三枚硬币呢？','沿用同一个思路。三枚全是反面的概率是 1/8，所以至少有一枚正面的概率是 **7/8**。'),
            ('能把这个方法推广到任意次数吗？',r"""假设每次抛掷互相独立，单次出现正面的概率为 \(p\)。连续抛 \(n\) 次，有
\[
P(X\ge 1)=1-(1-p)^n
\]
当硬币公平时，代入 \(p=1/2\) 即可。"""),
            ('如何用 Python 验证这个结论？','用固定的随机种子重复抛掷，再统计出现过正面的组数。\n\n```python\nfrom random import Random\nrng = Random(42)\nhits = sum(any(rng.randrange(2) for _ in range(3)) for _ in range(10000))\nprint(hits / 10000)\n```'),
            ('把今天的思路整理成一句话。','遇到“至少一次”时，可以先计算“一次也没有”的概率，再用 1 减去它。')]
        titles=['硬币实验与补事件','抽样方法对比','条件概率练习','灯塔书签的构图','海边步行路线','蓝调时刻拍摄清单','整理照片文件名','读书笔记索引','周末菜单']
        self.chats=[Chat(str(i),title,'笔记',[Turn(str(i)+'-'+str(j),'2026-05-10 09:%02d'%(10+j*6),q,a,True)
                    for j,(q,a) in enumerate(qa)],'2026-05-10') for i,title in enumerate(titles)]
        self.chats[2].compact_count=2
        self.chats[2].last_compact='2026-05-10 08:30'
        self.chats[3].turns=[Turn('art','2026-05-10 10:30','这幅横版书签的视觉重心在哪里？',
            '视线会先落到发亮的灯室，再沿岩岸移向左侧的小浪花。右侧的留白适合写一句短诗。',True,
            generated=((str(root/'assets/harbor.png'),''),))]
        return True

def tree(data,chats,archive):
    def group(a,b):return [Node(c.uid,c.title,'thread',False,chat=c) for c in chats[a:b]]
    return [Node('study','学习笔记',children=[Node('math','概率入门','project',True,group(0,3))]),
            Node('life','沿海旅行',children=[Node('photo','海岸采风','project',True,group(3,6))]),
            Node('recent','最近对话',children=group(6,9))]

sidebar.build=tree
sidebar.current_id=lambda data:'0'
app=QApplication([])
win=Reader(Demo())
win.setAttribute(Qt.WA_DontShowOnScreen)
win.show()
win.timer.stop()
wait(180)
# Measure the painted pixels at a distance from text and the selection border.
from PIL import ImageChops
from unittest.mock import patch
canvas=win.list.viewport().grab().toImage()
for uid,ratio in [('0',.7),('1',1.),('4',.86)]:
    item=win.visible_items[uid]
    rect=win.list.visualItemRect(item)
    assert not rect.isEmpty()
    y=rect.top()+5
    tint=[x for x in range(rect.left(),rect.right()+1)
          if canvas.pixelColor(x,y).red()-canvas.pixelColor(x,y).blue()>10]
    observed=(max(tint)-rect.left()+1)/(rect.width()-1)
    assert abs(observed-ratio)<.02,(uid,observed)
    color=canvas.pixelColor(rect.center().x(),y)
    assert (color.green()>color.blue()+10)==(uid!='1')
item=win.visible_items['2']
rect=win.list.visualItemRect(item)
assert '压缩 2 次' in item.toolTip(0) and '08:30' in item.toolTip(0)
assert any(canvas.pixelColor(x,rect.center().y()).name()=='#b9accb' for x in range(rect.left(),rect.left()+14))

# Compare two phases of the same real artwork without touching the desktop.
coast=win.coast
coast.clock.stop()
coast.power=1.
coast.phase=0.
a=capture(coast)
coast.phase=.8
b=capture(coast)
coast.rest()
delta=ImageChops.difference(a,b)
width,height=a.size
def changed(x,y,w,h):
    return delta.crop((int(width*x),int(height*y),int(width*(x+w)),int(height*(y+h)))).getbbox()
assert changed(.24,.16,.15,.28) and changed(.46,.05,.12,.3)
assert not changed(0,.65,1,.35)
print('PASS progress pixels, stripe and tooltip, bird/light change, stationary waves')
win.cards[0].star.click()
win.list.setFocus()
frames=[]
for i in [None,0,1,0,None]:
    if i is None:win.expand(False)
    else:win.cards[i].action.click()
    wait(1250 if i==0 else 240)
    if len(frames)==1:
        assert win.cards[0].body.resources
        with patch.object(QApplication,'clipboard') as clipboard:
            win.cards[0].copybtn.click()
            clipboard.return_value.setText.assert_called_once_with(win.cards[0].turn.a)
        win.cards[0].reset_copy()
        bg=QPixmap(win.size()+QSize(68,60))
        bg.fill(QColor('#c8d3d8'))
        win.render(bg,QPoint(34,26))
        assert bg.save(str(out/'reader.png'))
        win.list.parent().grab().save(str(out/'context.png'))
        win.cards[0].grab().save(str(out/'formula.png'))
    frames.append(capture(win.scroll).crop((0,0,win.scroll.width(),min(515,win.scroll.height()))))
frames[0].save(out/'fold.gif',save_all=True,append_images=frames[1:],duration=[1350,2600,1900,1600,800],loop=0)
win.choose(next(i for i,(c,_) in enumerate(win.matches) if c.uid=='3'))
win.cards[0].action.click()
wait(300)
assert 'pic:0' in win.cards[0].body.resources
win.cards[0].grab().save(str(out/'image.png'))
win.close()
if equations._service:equations._service.stop()

banner=QPixmap(1480,324)
banner.fill(QColor('#faf5ea'))
p=QPainter(banner)
p.setRenderHint(QPainter.SmoothPixmapTransform)
p.drawPixmap(618,16,840,280,QPixmap(str(root/'assets/harbor.png')))
p.setPen(QColor('#2d465b'))
p.setFont(QFont('Georgia',39))
p.drawText(56,144,'Codex Lighthouse')
p.fillRect(60,174,74,5,QColor('#db8965'))
p.setFont(QFont('Microsoft YaHei UI',17))
p.drawText(58,235,'Codex 灯塔    /    本地对话阅读器')
p.end()
banner.save(str(out/'banner.png'))
if len(sys.argv)>2:
    # Illustrative borders only. Rendered button comes from ReviewButton.Render.
    graphic=QPixmap(730,230)
    graphic.fill(QColor('#e3e9e9'))
    p=QPainter(graphic)
    button=QPixmap(sys.argv[2])
    assert not button.isNull()
    for x,y in [(22,20),(407,48)]:
        p.fillRect(x,y,292,160,QColor('#fffdf8'))
        p.fillRect(x,y,292,28,QColor('#d0dce3'))
        p.setPen(QColor('#416076'))
        p.setFont(QFont('Microsoft YaHei UI',11))
        p.drawText(x+14,y+20,'Codex')
        p.drawPixmap(x+190,y+48,92,50,button)
    p.drawText(350,117,'→')
    p.end()
    graphic.save(str(out/'button.png'))
tmp.cleanup()
print('Demo rendered')
