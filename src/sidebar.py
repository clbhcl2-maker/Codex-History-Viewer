"""Build the local Codex navigation tree. Only reads settings and thread metadata."""
import json
import sqlite3
from contextlib import contextmanager
import tempfile, shutil
from dataclasses import dataclass, field, replace
from pathlib import Path
from history import Chat, flat

@dataclass
class Node:
    key:str
    title:str
    kind:str='section'
    expanded:bool=True
    children:list=field(default_factory=list)
    chat:object=None

@contextmanager
def readonly(path):
    # Even mode=ro can create shared-memory files next to an active WAL.
    # Replay it in a private snapshot. Never ask SQLite to lock the live DB.
    if path.is_symlink():
        raise OSError('Unexpected database link')
    wal = Path(str(path)+'-wal')
    with tempfile.TemporaryDirectory(prefix='lighthouse-') as tmp:
        if wal.is_file():
            if wal.is_symlink():
                raise OSError('Unexpected WAL link')
            target = Path(tmp)/'snapshot.db'
            before = (path.stat().st_mtime_ns, wal.stat().st_mtime_ns)
            shutil.copyfile(path,target)
            shutil.copyfile(wal,str(target)+'-wal')
            if before != (path.stat().st_mtime_ns, wal.stat().st_mtime_ns):
                raise OSError('Retry changing snapshot')
            uri = target.as_uri()+'?mode=ro'
        else:
            uri = path.as_uri()+'?mode=ro&immutable=1'
        db=sqlite3.connect(uri,uri=True,timeout=.2)
        try:
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('PRAGMA query_only=ON')
            yield db
        finally:
            db.close()

def latest(base):
    candidates=[p for p in base.glob('state_*.sqlite') if p.stem[6:].isdigit()]
    return max(candidates,key=lambda p:int(p.stem[6:]),default=None)

def settings(base):
    path=base/'.codex-global-state.sqlite'
    state=latest(base)
    if not state or not path.exists():return None
    keys=['desktop-last-route-v1','local-projects','thread-project-assignments','project-order','sidebar-custom-sections-v3',
          'sidebar-collapsed-sections-v1','unified-sidebar-pinned-order-v1',
          'flat-project-sidebar-preferences-v1','sidebar-project-thread-orders',
          'app-server-project-id-by-legacy-project-id-by-host']
    query='SELECT key,value FROM settings WHERE key IN ('+','.join('?'*len(keys))+") OR key LIKE 'sidebar-project-expanded-v1-codex:%'"
    with readonly(path) as db:
        prefs={k:json.loads(v) for k,v in db.execute(query,keys)}
    with readonly(state) as db:
        db.row_factory=sqlite3.Row
        rows=[dict(row) for row in db.execute("""SELECT id, name, rollout_path, substr(title,1,180) AS title, archived,
              attached_thread_parent_id AS parent, project_id, thread_section_id AS section, is_pinned,
              creator_account_id AS account, recency_at_ms,updated_at_ms,created_at_ms
              FROM threads WHERE source NOT LIKE '%subagent%' AND agent_role IS NULL
              ORDER BY coalesce(recency_at_ms,updated_at_ms) DESC""")]
        dbnames=dict(db.execute("SELECT id,name FROM projects"))
    return prefs,rows,dbnames

def current_id(data):
    """Match only an explicit local route. Never infer activity from chat order."""
    if not data:return ''
    record=data[0].get('desktop-last-route-v1')
    route=record.get('route') if isinstance(record,dict) else None
    if not isinstance(route,str):return ''
    path=route.partition('?')[0].partition('#')[0].rstrip('/')
    parts=path.split('/')
    if len(parts)!=3 or parts[:2]!=['','local']:return ''
    return parts[2]

def build(data,chats,archive=False):
    byid={c.uid:c for c in chats}
    if not data:
        return [Node('chats','最近对话',children=[Node(c.uid,c.title,'thread',False,chat=c) for c in chats])]
    prefs,rows,dbnames=data
    choices=prefs.get('sidebar-custom-sections-v3',{})
    account=next((r['account'] for r in rows if r['account'] in choices),None)
    custom=choices.get(account,{}) if account else next(iter(choices.values()),{}) if len(choices)==1 else {}
    sections={x['id']:x for x in custom.get('sections',[])}
    closed=set(custom.get('collapsedSectionIds',[]))
    folds=prefs.get('sidebar-collapsed-sections-v1',{})
    refs=prefs.get('thread-project-assignments',{})
    names={k:v.get('name') or k for k,v in prefs.get('local-projects',{}).items()}
    aliases={server:old for mapping in prefs.get('app-server-project-id-by-legacy-project-id-by-host',{}).values()
             for old,server in mapping.items() if server in dbnames}
    for server,name in dbnames.items():
        names.setdefault(aliases.get(server,server),name)
    project_order=prefs.get('project-order',[])
    ordering=prefs.get('flat-project-sidebar-preferences-v1',{}).get('chatSortMode')
    if ordering=='created_at':rows=sorted(rows,key=lambda r:r['created_at_ms'] or 0,reverse=True)
    ids={r['id'] for r in rows}
    records={r['id']:r for r in rows if (archive or not r['archived']) and
             (not account or not r['account'] or r['account']==account)}
    def makechat(uid,r):
        c=byid.get(uid)
        title=flat(r.get('name') or (c.title if c else '') or r.get('title') or '未命名对话')
        return replace(c,title=title) if c else Chat(uid,title,'')
    threads={uid:Node(uid,c.title,'thread',False,chat=c) for uid,r in records.items() for c in [makechat(uid,r)]}
    seen=set()
    for uid,r in records.items():
        parent=r['parent']
        if parent in threads and parent!=uid and r['archived']==records[parent]['archived']:
            threads[parent].children.append(threads[uid])
            seen.add(uid)
    for c in chats:
        if c.uid not in ids:threads[c.uid]=Node(c.uid,c.title,'thread',False,chat=c)
    pinned=Node('pinned','已置顶',expanded=not folds.get('pinned',False))
    recent=Node('chats','最近对话',expanded=not folds.get('chats',False))
    projects=Node('threads','项目',expanded=not folds.get('threads',False))
    archived=Node('archive','已归档',expanded=False)
    groups={k:Node('custom:'+k,s['name'],expanded=k not in closed) for k,s in sections.items()}
    hostgroups={s.get('hostSectionIds',{}).get('local'):groups[k] for k,s in sections.items()}
    hostgroups.pop(None,None)
    folders={}
    def folder(pid):
        if pid not in folders:
            folders[pid]=Node('project:'+pid,names[pid],'project',prefs.get('sidebar-project-expanded-v1-codex:'+pid,False))
        return folders[pid]
    def put(key,group):
        prefix,_,uid=key.rpartition(':')
        if prefix=='codex:project' and uid in names and uid not in folders:
            group.children.append(folder(uid))
        elif prefix=='codex:thread:local' and uid in threads and uid not in seen and not records.get(uid,{}).get('archived'):
            group.children.append(threads[uid])
            seen.add(uid)
    for key in prefs.get('unified-sidebar-pinned-order-v1',[]):put(key,pinned)
    for k,s in sections.items():
        for key in s.get('itemKeys',[]):put(key,groups[k])
    for pid in project_order:
        if pid in names and pid not in folders:projects.children.append(folder(pid))
    for uid,node in threads.items():
        if uid in seen:continue
        r=records.get(uid,{})
        dbid=r.get('project_id')
        pid=aliases.get(dbid,dbid) or (refs.get(uid) or {}).get('projectId')
        if r.get('archived'):target=archived
        elif r.get('is_pinned'):target=pinned
        elif r.get('section') in hostgroups:target=hostgroups[r['section']]
        elif pid in names:
            if pid not in folders:projects.children.append(folder(pid))
            target=folders[pid]
        else:target=recent
        target.children.append(node)
    if ordering=='manual':
        for pid,n in folders.items():
            order=prefs.get('sidebar-project-thread-orders',{}).get(pid,{}).get('threadIds',[])
            rank={k:i for i,k in enumerate(order)}
            n.children.sort(key=lambda c:rank.get(c.key,len(rank)))
    allgroups={n.key:n for n in [pinned,*groups.values(),projects,recent,archived]}
    order=custom.get('sectionOrder',[])
    ordered=list(dict.fromkeys(([] if 'pinned' in order else ['pinned'])+order+list(allgroups)))
    return [allgroups[k] for k in ordered if k in allgroups and (allgroups[k].children or k.startswith('custom:'))]

def walk(nodes,parents=()):
    for node in nodes:
        yield node,parents
        yield from walk(node.children,parents+(node,))
