"""Offline math typesetting. Only delimited math goes to the local MathJax worker."""
import json, re, os
from PyQt5.QtCore import QProcessEnvironment
from paths import ROOT
from collections import OrderedDict
from pathlib import Path
from weakref import ref
from PyQt5 import sip
from PyQt5.QtCore import QObject, QProcess, QTimer, Qt, QRectF
from PyQt5.QtGui import QPainter, QImage
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QApplication

START=re.compile(r'\\[([]|\$\$?|\\begin\{(align\*?|aligned|equation\*?|gather\*?|cases|[pbvBV]?matrix|split|multline\*?)\}')
PAIRS={r'\(':r'\)',r'\[':r'\]','$':'$','$$':'$$'}
TOKEN=re.compile(r'\x02M(\d+)\x03')
def delimiters(m):
    return (r'\end{'+m[1]+'}') if m[1] else PAIRS[m[0]]

def inline(state,silent):
    src=state.src
    m=START.match(src,state.pos)
    if not m:return False
    close=delimiters(m)
    if close=='$' and (m.end()==len(src) or src[m.end()].isspace()):return False
    end=src.find(close,m.end(),state.posMax)
    while end!=-1 and src[end-1]=='\\' and close.startswith('$'):
        end=src.find(close,end+1,state.posMax)
    if end<=m.end():return False
    if close=='$' and (src[end-1].isspace() or '\n' in src[m.end():end]):return False
    if not silent:
        tok=state.push('equation','',0)
        tok.content=src[state.pos:end+len(close)] if m[1] else src[m.end():end]
        tok.block=close not in (r'\)','$')
        tok.markup=src[state.pos:end+len(close)]
    state.pos=end+len(close)
    return True

def block(state,start,end,silent):
    first=state.bMarks[start]+state.tShift[start]
    m=START.match(state.src,first)
    if not m or m[0] in (r'\(','$'):return False
    close=delimiters(m)
    last=state.src.find(close,m.end(),state.eMarks[end-1])
    if last<0:return False
    line=start
    while line+1<end and state.eMarks[line]<last+len(close):line+=1
    if state.src[last+len(close):state.eMarks[line]].strip():return False
    if silent:return True
    tok=state.push('equation','',0)
    tok.map=[start,line+1]
    tok.markup=state.src[first:last+len(close)]
    tok.content=tok.markup if m[1] else state.src[m.end():last]
    state.line=line+1
    return True

def configure(md):
    md.inline.ruler.before('escape','equation',inline)
    md.block.ruler.before('paragraph','equation',block,{'alt':['paragraph']})
    fence=md.renderer.rules['fence']
    def emit(tokens,i,options,env):
        t=tokens[i]
        if t.type=='fence' and (t.info.strip().lower() not in ('math','latex','tex') or
                re.search(r'\\(?:documentclass|usepackage|(?:sub)*section|includegraphics|bibitem|upcite|ref|label|cite|newcommand|begin\{(?:document|figure|table|abstract)\})',t.content)):
            return fence(tokens,i,options,env)
        src=t.content.strip()
        if t.type=='fence':
            for left,right in PAIRS.items():
                if src.startswith(left) and src.endswith(right):
                    src=src[len(left):-len(right)].strip()
                    break
        formulas=env.setdefault('equations',[])
        formulas.append((src,t.block))
        return '\x02M%d\x03'%(len(formulas)-1)
    md.renderer.rules['equation']=emit
    md.renderer.rules['fence']=emit

def summary(text):
    # Avoid showing raw TeX commands in the one-line collapsed view.
    def brief(m):
        value=next(x for x in m.groups() if x is not None).strip()
        value=re.sub(r'\\sqrt\{([a-zA-Z0-9_]+)\}',r'√\1',value)
        value=re.sub(r'\\frac\{(\w+)\}\{(\w+)\}',r'\1/\2',value)
        value=re.sub(r'_([0123456789ijknxt])\b',lambda m:m[1].translate(str.maketrans('0123456789ijknxt','₀₁₂₃₄₅₆₇₈₉ᵢⱼₖₙₓₜ')),value)
        if len(value)>32 or re.search(r'\\[a-zA-Z]|[_^{}]',value):return '〔公式〕'
        return value
    return re.sub(r'\\\((.*?)\\\)|\\\[(.*?)\\\]|\$\$(.*?)\$\$|(?<!\\)\$(\S[^$\n]*?)\$',brief,text,flags=re.S)

def image(svg,display):
    if not svg:return None
    renderer=QSvgRenderer(svg.encode('utf8'))
    box=renderer.viewBoxF()
    if not renderer.isValid() or box.isEmpty():return None
    unit=(19 if display else 17)/1000
    width,height=round(box.width()*unit),round(box.height()*unit)
    if width<1 or height<1 or width>8000 or height>1600 or width*height>1600000:return None
    pic=QImage(2*width+8,2*height+8,QImage.Format_ARGB32_Premultiplied)
    pic.fill(Qt.transparent)
    p=QPainter(pic)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p,QRectF(4,4,2*width,2*height))
    p.end()
    return pic

class Typesetter(QObject):
    """One asynchronous worker shared across cards. Cache only in memory."""
    def __init__(self):
        super().__init__(QApplication.instance())
        self.proc=QProcess(self)
        self.proc.readyReadStandardOutput.connect(self.read)
        self.proc.errorOccurred.connect(self.failed)
        self.proc.finished.connect(self.failed)
        self.limit=QTimer(self,singleShot=True,interval=10000)
        self.limit.timeout.connect(self.failed)
        self.cache=OrderedDict()
        self.waiting=OrderedDict()
        self.busy=[]
        self.disabled=False
        self.bytes=0
        QApplication.instance().aboutToQuit.connect(self.stop)

    def stop(self,*args):
        self.disabled=True
        self.limit.stop()
        if self.proc.state()!=QProcess.NotRunning:
            self.proc.kill()
            self.proc.waitForFinished(1000)

    def failed(self,*args):
        if self.disabled:return
        self.stop()
        self.busy=[]
        for key in list(self.waiting):self.deliver(key,None)

    def request(self,body):
        for key in body.missing.copy():
            if key in self.cache:
                self.cache.move_to_end(key)
                body.receive(key,self.cache[key])
            elif self.disabled:
                body.receive(key,None)
            else:self.waiting.setdefault(key,[]).append(ref(body))
        if self.waiting and not self.busy:self.send()

    def send(self):
        if self.disabled or not self.waiting:return
        if self.proc.state()==QProcess.NotRunning:
            node=ROOT/'runtime'/'node.exe'
            if not node.is_file() and not (ROOT/'runtime'/'python313._pth').exists():
                node=Path(os.getenv('LIGHTHOUSE_NODE',''))
            if not node.is_absolute() or not node.is_file():
                return self.failed()
            env=QProcessEnvironment.systemEnvironment()
            for name in env.keys():
                if name.upper().startswith(('NODE_', 'NPM_')):env.remove(name)
            self.proc.setProcessEnvironment(env)
            self.proc.setWorkingDirectory(str(ROOT/'src'))
            self.proc.start(str(node),['--no-addons','--max-old-space-size=160',str(ROOT/'src'/'typeset.cjs')])
        self.busy=list(self.waiting)[:12]
        self.proc.write(json.dumps(self.busy).encode()+b'\n')
        self.limit.start()

    def deliver(self,key,pic):
        self.cache[key]=pic
        if pic is not None:self.bytes+=pic.byteCount()
        while self.bytes>48*1024*1024 or len(self.cache)>1200:
            _,old=self.cache.popitem(last=False)
            if old is not None:self.bytes-=old.byteCount()
        for r in self.waiting.pop(key,[]):
            body=r()
            if body is not None and not sip.isdeleted(body):body.receive(key,pic)

    def read(self):
        if not self.proc.canReadLine() or self.disabled:return
        self.limit.stop()
        try:results=json.loads(bytes(self.proc.readLine()))
        except ValueError:results=[]
        for i,key in enumerate(self.busy):
            self.deliver(key,image(results[i],key[1]) if i<len(results) else None)
        self.busy=[]
        self.send()

_service=None
def request(body):
    global _service
    if _service is None:_service=Typesetter()
    _service.request(body)
