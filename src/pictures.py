"""Local raster pictures in the conversation reader. No network requests."""
import base64, html, re, json
from pathlib import Path
from urllib.parse import unquote
from PyQt5.QtCore import Qt,QTimer
from PIL import Image
import ctypes, io, os
from paths import DATA
from PyQt5.QtGui import QImage,QPixmap
from PyQt5.QtWidgets import QDialog,QVBoxLayout,QLabel,QScrollArea,QPushButton

TOKEN=re.compile(r'\x02I(\d+)\x03')
EXT={'.png','.jpg','.jpeg','.webp','.gif','.bmp'}
LIMIT=48*1024*1024

def moved_files():
    # Exact, verified paths only. Original files always take precedence.
    try:
        data=json.loads((DATA/'image_paths.json').read_text(encoding='utf8'))
        return {Path(k):local(v) for k,v in data.items() if local(v)}
    except (OSError,ValueError,TypeError,AttributeError):
        return {}

def local(src):
    if not isinstance(src,str) or len(src)>32767:return None
    path=unquote(src).replace('\\','/')
    if path.lower().startswith('file:///'):path=path[8:]
    if any(ord(c)<32 for c in path):return None
    if not re.match(r'^/?[a-zA-Z]:/[^/]',path) or ':' in path.lstrip('/')[2:]:return None
    path=Path(path.lstrip('/'))
    if path.suffix.lower() not in EXT or '..' in path.parts or os.path.isreserved(path):return None
    # Never follow UNC paths, mapped network drives or reparse points.
    if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2,3):return None
    for part in [*reversed(path.parents),path]:
        if part.is_symlink() or part.is_junction():return None
    return path

MOVED=moved_files()

def register(env,src,title):
    items=env.setdefault('pictures',[])
    items.append((src,title))
    return '\x02I%d\x03'%(len(items)-1)

def configure(md):
    def image(tokens,i,options,env):
        tok=tokens[i]
        return register(env,tok.attrGet('src') or '',tok.content)
    def link(tokens,i,options,env):
        href=tokens[i].attrGet('href') or ''
        prefix=register(env,href,'') if local(href) else ''
        return prefix+'<span style="color:#395f84">'
    md.renderer.rules['image']=image
    md.renderer.rules['link_open']=link

def decode(src):
    if src.startswith('data:image/'):
        header,sep,data=src.partition(',')
        if not sep or ';base64' not in header or len(data)>LIMIT*4//3:return None
        raw=base64.b64decode(data,validate=True)
    else:
        path=local(src)
        if path in MOVED and not path.is_file():path=MOVED[path]
        if not path or not path.is_file() or path.stat().st_size>LIMIT:return None
        with path.open('rb') as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT or not raw.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff',b'GIF87a',b'GIF89a',b'RIFF',b'BM')):
        return None
    image=Image.open(io.BytesIO(raw),formats=('PNG','JPEG','GIF','BMP','WEBP'))
    if image.width*image.height>32_000_000:return None
    return image

DECODE_ERRORS=(OSError,ValueError,RuntimeError,SyntaxError,EOFError,IndexError,
               TypeError,OverflowError,Image.DecompressionBombError,MemoryError)

def frame(image,thumb=False):
    from PIL import ImageOps
    if image.width*image.height>32_000_000:raise ValueError('Frame too large')
    if thumb:image.thumbnail((1440,1080))
    rgba=ImageOps.exif_transpose(image).convert('RGBA')
    return QImage(rgba.tobytes(),rgba.width,rgba.height,QImage.Format_RGBA8888).copy()

def read(src,thumb=True):
    try:
        image=decode(src)
        if image is not None:
            with image:return frame(image,thumb)
    except DECODE_ERRORS:
        pass
    return None

def tag(match,items,resources,available):
    i=int(match[1])
    if i>=len(items):return ''
    src,title=items[i]
    name='pic:'+str(i)
    pic=resources.get(name)
    if pic is None:
        why='外链图片未自动加载' if src.startswith(('http:','https:')) else '图片未找到或无法读取'
        return '〔'+html.escape(title[:80]+' · ' if title else '')+why+'〕'
    scale=min(1,available/pic.width(),370/pic.height())
    w,h=max(1,round(pic.width()*scale)),max(1,round(pic.height()*scale))
    return f'<p align="center" style="line-height:100%;margin:8px 0"><img src="{name}" width="{w}" height="{h}" alt="图片" /></p>'

def show(parent,src,title,thumbnail):
    dialog=QDialog(parent)
    dialog.setWindowTitle((title or '图片')[:100])
    box=QVBoxLayout(dialog)
    area=QScrollArea()
    area.setAlignment(Qt.AlignCenter)
    area.setStyleSheet('background:#f5f1ea;border:0')
    view=QLabel()
    area.setWidget(view)
    box.addWidget(area)
    size=parent.screen().availableGeometry().size()
    dialog.resize(min(int(size.width()*.9),max(540,thumbnail.width()+58)),
                  min(int(size.height()*.86),max(360,thumbnail.height()+110)))
    button=QPushButton('查看原尺寸')
    box.addWidget(button,0,Qt.AlignCenter)
    pic=thumbnail
    image=None
    timer=QTimer(dialog)
    timer.setSingleShot(True)
    def paint():
        view.setPixmap(QPixmap.fromImage(pic).scaled(view.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def advance():
        nonlocal pic
        try:
            try:image.seek(image.tell()+1)
            except EOFError:image.seek(0)
            pic=frame(image)
            paint()
            timer.start(max(20,min(60000,int(image.info.get('duration',100)))))
        except DECODE_ERRORS:timer.stop()
    timer.timeout.connect(advance)
    try:
        image=decode(src)
        if image:
            pic=frame(image)
            if getattr(image,'is_animated',False):
                timer.start(max(20,min(60000,int(image.info.get('duration',100)))))
    except DECODE_ERRORS:pass
    def fit(original):
        target=pic.size()
        frame=area.maximumViewportSize()
        if not original and (target.width()>frame.width() or target.height()>frame.height()):
            target=target.scaled(frame,Qt.KeepAspectRatio)
        view.resize(target)
        paint()
        button.setText('适应窗口' if original else '查看原尺寸')
    button.setCheckable(True)
    button.toggled.connect(fit)
    dialog.show()
    fit(False)
    dialog.exec_()
    timer.stop()
    if image:image.close()
    dialog.deleteLater()


