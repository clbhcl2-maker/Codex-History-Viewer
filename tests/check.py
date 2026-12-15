"""Run with Python 3.13 on Windows. Never use a real Codex profile."""
import base64, hashlib, json, os, runpy, sqlite3, sys, tempfile, time
from pathlib import Path
from contextlib import closing
import zstandard
from PIL import Image
from PyQt5.QtCore import Qt, QTimer, QEventLoop, QPoint, QEvent
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QApplication, QPushButton, QLabel

if not __debug__:raise RuntimeError('Tests require assertions')
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
tmp=tempfile.TemporaryDirectory(prefix='灯塔 QA ')
base=Path(tmp.name)/'sample'
os.environ.update(CODEX_HOME=str(base),LOCALAPPDATA=tmp.name,CODEX_READER_INITIAL_CHAT='')
sys.path.insert(0,str(root/'src'))
mod=runpy.run_path(str(root/'src/viewer.pyw'))
import pictures, equations, history, sidebar, context_meter
app=QApplication([])
app.setQuitOnLastWindowClosed(False)

def wait(ms):
    loop=QEventLoop()
    QTimer.singleShot(ms,loop.quit)
    loop.exec_()

def until(check,seconds=6):
    end=time.monotonic()+seconds
    while not check() and time.monotonic()<end:wait(50)
    assert check()

def event(kind,**data):
    return json.dumps(dict(timestamp='2026-03-01T07:30:00Z',type=kind,payload=data),separators=(',',':'))+'\n'

def log(i):
    return (event('session_meta',id=str(i))+
        event('response_item',type='message',role='user',content=[dict(type='input_text',text='练习题 '+str(i))])+
        event('response_item',type='message',role='assistant',phase='final_answer',
              content=[dict(type='output_text',text='**三角形**\n\n$$a^2+b^2=c^2$$\n\n'+('勾股定理。'*1800 if i==0 else '示例'))])+
        event('compacted')+event('event_msg',type='context_compacted')+
        event('event_msg',type='token_count',info=dict(model_context_window=10000,last_token_usage=dict(total_tokens=7000))))

def snapshot():
    return {p.relative_to(base):(p.stat().st_mtime_ns,hashlib.sha256(p.read_bytes()).digest())
            for p in base.rglob('*') if p.is_file()}

def window():
    w=mod['Reader']()
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.show()
    wait(120)
    return w

def main():
    w=window()
    assert not w.cards and not base.exists()
    w.close()
    folder=base/'sessions'
    folder.mkdir(parents=True)
    for i in range(1000):(folder/('rollout-%s.jsonl'%i)).write_text(log(i),encoding='utf8')
    (folder/'rollout-bad.jsonl').write_bytes(b'bad')
    (folder/'rollout-2.jsonl').write_bytes(log(2).encode()+b'{"type":"message"')
    archive=base/'archived_sessions'
    archive.mkdir()
    (archive/'rollout-past.jsonl.zst').write_bytes(zstandard.ZstdCompressor().compress(log('past').encode()))
    lib=history.Library()
    assert lib.scan() and len(lib.chats)==1000 and lib.errors==1
    assert not lib.scan()
    assert lib.scan(True) and len(lib.chats)==1001
    c=next(c for c in lib.chats if c.uid=='0')
    assert c.compact_count==1 and c.last_compact
    assert [context_meter.Reading(n,10000).tenths for n in [6999,7000,9999,10000,11200]]==[699,700,999,1000,1000]
    assert context_meter.advance(context_meter.Reading(10,10),'context_compacted',{}) is None
    print('PASS empty, 1000 logs, damaged records, archive Zstd, cache, thresholds, compaction')
    with closing(sqlite3.connect(base/'state_5.sqlite')) as db:
        db.executescript("""CREATE TABLE projects(id,name);
          INSERT INTO projects VALUES('math','几何入门');
          CREATE TABLE threads(id,name,rollout_path,title,archived,attached_thread_parent_id,project_id,
          thread_section_id,is_pinned,creator_account_id,recency_at_ms,updated_at_ms,created_at_ms,source,agent_role);""")
        for uid,parent in [('0',None),('1','0'),('past',None)]:
            db.execute('INSERT INTO threads VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (uid,'例题 '+uid,'rollout-'+uid+'.jsonl','',int(uid=='past'),parent,'math',None,0,'demo',2,1,1,'desktop',None))
        db.commit()
    with closing(sqlite3.connect(base/'.codex-global-state.sqlite')) as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('CREATE TABLE settings(key,value)')
        for key,value in [('desktop-last-route-v1',{'route':'/local/0'}),
            ('sidebar-project-expanded-v1-codex:math',True),
            ('sidebar-custom-sections-v3',{'demo':{'sections':[dict(id='notes',name='笔记',itemKeys=['codex:project:math'])]}})]:
            db.execute('INSERT INTO settings VALUES(?,?)',(key,json.dumps(value)))
        db.commit()
        before=snapshot()
        nav=sidebar.settings(base)
        tree=sidebar.build(nav,lib.chats,True)
        parents={n.key:[a.title for a in path] for n,path in sidebar.walk(tree)}
        assert parents['1']==['笔记','几何入门','例题 0'] and parents['past']==['已归档']
        assert sidebar.current_id(nav)=='0' and before==snapshot()
        w=window()
        assert w.active=='0' and w.readings['0'].tenths==700
        w.jump.click()
        w.search.setText('勾股定理')
        until(lambda:len(w.matches)==1)
        w.cards[0].star.click()
        assert w.stars and w.read_stars()==w.stars
        w.favorites.click()
        w.search.clear()
        wait(260)
        assert len(w.matches)==1
        card=w.cards[0]
        card.action.click()
        until(lambda:bool(card.body.resources))
        assert not card.body.isHidden() and card.back.isVisible() and '**' not in card.body.toPlainText()
        assert card.rule.isVisible()
        print('PASS WAL, project, section, branch, route, search, star, Markdown, math, long answer')
        # Find the actual formula and dispatch a double click to its position.
        body=card.body
        pos=next(i for i in range(1,body.document().characterCount()) if is_math(body,i))
        cursor=body.textCursor()
        cursor.setPosition(pos-1)
        point=body.cursorRect(cursor).center()
        zoom=[]
        def inspect():
            dlg=app.activeModalWidget()
            if dlg:
                zoom.append(dlg.windowTitle())
                dlg.accept()
        QTimer.singleShot(90,inspect)
        body.mouseDoubleClickEvent(QMouseEvent(QEvent.MouseButtonDblClick,point,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier))
        assert zoom==['公式']
        card.raw.click()
        assert body.toPlainText()==card.turn.a
        w.expand(False)
        assert body.isHidden()
        w.expand(True)
        assert not body.isHidden()
        w.only.click()
        assert body.isHidden()
        w.only.click()
        for width,height in [(800,600),(1280,800),(1670,950)]:
            w.resize(width,height)
            w.move(width//10,height//10)
            wait(90)
            assert w.width()==width and w.pos()==QPoint(width//10,height//10)
        w.toggle_size()
        assert w.isMaximized()
        w.showMinimized()
        assert w.isMinimized()
        w.showNormal()
        print('PASS zoom, raw, folding, question mode, move, window states, DPR',w.devicePixelRatioF())
        assert snapshot()==before
        # Only this fixture writer changes the input. The reader must pick it up on its own.
        (folder/'rollout-new.jsonl').write_text(log('new'),encoding='utf8')
        after=snapshot()
        until(lambda:any(c.uid=='new' for c in w.lib.chats),10)
        assert snapshot()==after
        w.close()
    test_media()
    if equations._service:
        equations._service.stop()
        assert equations._service.proc.state()==0
    print('PASS five-second update, source hashes and mtimes, local images, animation, exit')

def is_math(body,i):
    cur=body.textCursor()
    cur.setPosition(i)
    return cur.charFormat().toImageFormat().name().startswith('eq:')

def test_media():
    for src in ['https://example.invalid/a.png',r'\\host\share\file.png','file://host/x.png',
                'data:image/png;base64,!!',str(base/'missing.png'),str(base/'state_5.sqlite')]:
        assert pictures.read(src) is None
    body=mod['Body']()
    body.display('<img src="file:///private"> ![link](https://example.invalid/test.png)',False)
    assert not body.resources and '外链图片未自动加载' in body.toPlainText()
    frames=[Image.new('RGB',(42,32),color) for color in ('red','blue')]
    for ext in ['png','jpg','bmp','webp','gif']:
        path=base/('旅行 图.'+ext)
        if ext in ('gif','webp'):frames[0].save(path,save_all=True,append_images=frames[1:],duration=200,loop=0)
        else:frames[0].save(path)
        pic=pictures.read(str(path))
        assert pic and pic.width()==42 and pictures.read('data:image/'+ext+';base64,'+base64.b64encode(path.read_bytes()).decode())
        if ext in ('gif','webp'):
            results=[]
            def inspect():
                dlg=next((w for w in app.topLevelWidgets() if w.isVisible() and w.windowTitle()=='图'),None)
                if not dlg:return
                label=dlg.findChild(QLabel)
                color=label.pixmap().toImage().pixelColor(10,10)
                dlg.findChild(QPushButton).click()
                results.append((color.blue()>color.red(),dlg.findChild(QPushButton).isChecked()))
                dlg.accept()
            QTimer.singleShot(290,inspect)
            print('Inspect',ext)
            # Prevent a missing modal from leaving unattended runs blocked.
            def timeout():
                for top in app.topLevelWidgets():
                    if top.windowTitle()=='图':top.close()
            guard=QTimer(singleShot=True,interval=3000)
            guard.timeout.connect(timeout)
            guard.start()
            pictures.show(body,str(path),'图',pic)
            guard.stop()
            assert results==[(True,True)],(ext,results)

try:main()
finally:
    if equations._service:equations._service.stop()
    tmp.cleanup()


