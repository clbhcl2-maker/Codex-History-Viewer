"""Read public conversation turns only. No Codex writes, network or model calls."""
import hashlib, json, re, io
import context_meter
try:
    import zstandard
    ZERROR=zstandard.ZstdError
except ImportError:
    zstandard=None
    ZERROR=OSError
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from dataclasses import dataclass, field

from paths import CODEX as BASE
def stamp(s):
    try:
        return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone().strftime('%Y-%m-%d %H:%M')
    except (ValueError,AttributeError,OverflowError,OSError):
        return ''

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:32]

def flat(s):
    return ' '.join(s.split())

def preview(s):
    s=re.sub(r'\[([^\]\n]+)\]\([^\n]*?\)',r'\1',s)
    return flat(re.sub(r'(?m)^#{1,6} |[*_\x60]{2,}', '', s)).strip()

def question(parts):
    out=[]
    for part in parts:
        if part.get('type')=='input_image':
            out.append('〔图片〕')
            continue
        if part.get('type')!='input_text':continue
        s=part.get('text','').strip()
        if s.startswith(('<environment_context>', '<external_codex_apps_', '<recommended_plugins>',
                         '<turn_aborted>', '<send_user_message_question_reply>', '<permissions instructions>',
                         '<collaboration_mode>', '<skill>', '<subagent_notification>', '<app-context>',
                         '# AGENTS.md instructions', '<image name=', '</image>', '<image>', '<user_instructions>')):
            continue
        if s.startswith(('# Files mentioned by the user','# Files pasted by the user','# Context from my IDE')):
            s=re.split(r'(?im)^#+\s*My request for Codex:\s*',s)[-1].strip()
        if s:out.append(s)
    return '\n'.join(out)

@dataclass
class Turn:
    key:str
    when:str
    q:str
    a:str=''
    ended:bool=False
    uploads:tuple=field(default=(),repr=False)
    generated:tuple=field(default=(),repr=False)

@dataclass
class Chat:
    uid:str
    title:str
    project:str
    turns:list=field(default_factory=list)
    modified:str=''
    compact_count:int=0
    last_compact:str=''

# Read just the timestamp of large replacement-history records.
COMPACT_HEADER=re.compile(br'^\{"timestamp":"([^"]+)","type":"compacted","payload":')

DISPLAY_EVENTS=(b'"message"',b'"task_started"',b'"task_complete"',b'"turn_aborted"',b'"thread_rolled_back"',b'"token_count"',b'"context_compacted"',b'"compacted"')

def images(parts):
    for i,part in enumerate(parts):
        if part.get('type') not in ('input_image','output_image'):continue
        src=part.get('image_url') or part.get('url') or ''
        if isinstance(src,dict):src=src.get('url','')
        if not src and i:
            m=re.search(r'path="([^"]+)"',parts[i-1].get('text',''))
            if m:src=m[1]
        yield src if isinstance(src,str) else ''

def generated(parts):
    # Only explicitly published images, never intermediate tool screenshots.
    for i,part in enumerate(parts):
        if not isinstance(part,dict) or not part.get('text','').startswith('Generated images are saved to '):continue
        if i==0 or parts[i-1].get('type')!='input_image':continue
        src=next(images([parts[i-1]]),'')
        title=parts[i-2].get('text','').strip() if i>1 else ''
        if len(title)>60 or '\n' in title or title.startswith(('Script ','Generated images')):title=''
        if src:yield src,title

def read_segment(path):
    events=[]
    measurement=None
    compacted=set()
    notices=set()
    if path.suffix=='.zst':
        if zstandard is None:raise OSError('zstandard unavailable')
        stream=io.BufferedReader(zstandard.open(path,'rb'),buffer_size=262144)
    else:stream=path.open('rb')
    with stream as f:
        first=json.loads(next(f))
        if first.get('type')!='session_meta':return None
        m=first['payload']
        if isinstance(m.get('source'),dict) and 'subagent' in m['source']:return None
        uid=m['id']
        if not isinstance(uid,str):return None
        project=Path(m.get('cwd') or '').name
        for row in f:
            head=row[:350]
            if b'tool_call_output"' in head[:150] or b'function_call_output"' in head[:150]:
                if b'Generated images are saved to ' not in row:continue
            elif not any(kind in head for kind in DISPLAY_EVENTS):continue
            marker=COMPACT_HEADER.match(head)
            if marker and row.rstrip().endswith(b'}'):
                compacted.add(marker[1].decode('ascii',errors='replace'))
                measurement=None
                continue
            try:j=json.loads(row)
            except (json.JSONDecodeError,UnicodeError,RecursionError):continue
            if not isinstance(j,dict):continue
            t=j.get('timestamp','')
            if not isinstance(t,str) or not isinstance(j.get('payload'),dict):continue
            a=j.get('payload') or {}
            kind=a.get('type')
            if j.get('type')=='compacted':
                compacted.add(t)
                measurement=None
                continue
            if j.get('type')=='event_msg':
                if kind=='context_compacted':notices.add(t)
                measurement=context_meter.advance(measurement,kind,a)
                if kind in ('task_started','turn_aborted','task_complete','thread_rolled_back'):
                    events.append((t,kind,a.get('last_agent_message') if kind=='task_complete' else a.get('num_turns',0)))
                continue
            if j.get('type')!='response_item':continue
            if kind in ('custom_tool_call_output','function_call_output'):
                output=a.get('output')
                if isinstance(output,list):
                    pics=tuple(generated(output))
                    if pics:events.append((t,'generated',pics))
                continue
            if kind!='message':continue
            role=a.get('role')
            if role=='user':
                parts=a.get('content',[])
                s=question(parts)
                if s:events.append((t,role,(s,tuple(images(parts)))))
                continue
            elif role=='assistant' and a.get('phase') in ('final_answer',None):
                pics=tuple((src,'') for src in images(a.get('content',[])) if src)
                if pics:events.append((t,'generated',pics))
                s='\n'.join(i.get('text','') for i in a.get('content',[]) if i.get('type')=='output_text')
                s=re.sub(r'\s*<oai-mem-citation>[\s\S]*?</oai-mem-citation>\s*$','',s)
            else:continue
            if s:events.append((t,role,s))
    # Some logs also emit notifications for the same completed compactions.
    # Prefer the authoritative records; use notices only on older logs.
    events.extend((t,'compacted',None) for t in compacted or notices)
    return uid,project,events,measurement

def assemble(uid,title,project,events):
    chat=Chat(uid,title,project)
    pending=None
    seen=set()
    for t,kind,value in sorted(events,key=lambda e:e[0]):
        if kind=='thread_rolled_back':
            if isinstance(value,int) and value>0:del chat.turns[-value:]
            pending=None
            continue
        if kind in ('task_started','turn_aborted'):
            if pending:pending.ended=True
            pending=None
            continue
        if kind=='task_complete':
            if pending and value and isinstance(value,str):
                pending.a=re.sub(r'\s*<oai-mem-citation>[\s\S]*?</oai-mem-citation>\s*$','',value)
                chat.modified=stamp(t)
            if pending:pending.ended=True
            pending=None
            continue
        if (t,kind,value) in seen:continue
        seen.add((t,kind,value))
        if kind=='compacted':
            chat.compact_count+=1
            chat.last_compact=stamp(t)
        elif kind=='generated' and pending:
            pending.generated+=value
        elif kind=='user':
            value,uploads=value if isinstance(value,tuple) else (value,())
            if pending:
                pending.q+='\n\n'+value
            else:
                pending=Turn(digest(uid+t+value),stamp(t),value)
                chat.turns.append(pending)
            pending.uploads+=uploads
            chat.modified=stamp(t)
        elif kind=='assistant' and pending:
            pending.a=value
            pending.ended=True
            pending=None
            chat.modified=stamp(t)
    if not chat.title and chat.turns:chat.title=flat(chat.turns[0].q)[:70]
    return chat

class Library:
    def __init__(self,base=BASE):
        self.base=base
        self.cache={}
        self.signature=None
        self.errors=0
        self.chats=[]
        self.segments={}
    def scan(self,archive=False,force=False):
        index=self.base/'session_index.jsonl'
        files={}
        for folder in (['sessions','archived_sessions'] if archive else ['sessions']):
            root=self.base/folder
            try:
                if not root.resolve().is_relative_to(self.base.resolve()):continue
            except OSError:continue
            for p in root.rglob('rollout-*.jsonl*'):
                if not p.name.endswith(('.jsonl','.jsonl.zst')):continue
                try:
                    if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):continue
                    stat=p.stat()
                    files[p]=(stat.st_mtime_ns,stat.st_size)
                except OSError:continue
        sig=(files,index.stat().st_mtime_ns if index.exists() else 0)
        if not force and sig==self.signature:return False
        self.signature=sig
        titles={}
        if index.is_file() and not index.is_symlink():
            with index.open('rb') as f:
                for line in f:
                    try:
                        j=json.loads(line)
                        if j.get('thread_name'):titles[j['id']]=flat(j['thread_name'])
                    except (ValueError,KeyError,TypeError,AttributeError,RecursionError):continue
        groups=defaultdict(list)
        projects={}
        segments=defaultdict(dict)
        self.errors=0
        for p in set(self.cache)-set(files):del self.cache[p]
        for p,key in files.items():
            try:
                if p not in self.cache or self.cache[p][0]!=key:
                    self.cache[p]=(key,read_segment(p))
                data=self.cache[p][1]
                if not data:continue
                uid,project,events,reading=data
                name=p.name.removesuffix('.zst')
                if p.suffix!='.zst' or name not in segments[uid]:segments[uid][name]=reading
                groups[uid].extend(events)
                projects[uid]=project
            except (OSError,ValueError,KeyError,StopIteration,TypeError,AttributeError,IndexError,RecursionError,OverflowError,ZERROR):self.errors+=1
        chats=[assemble(k,titles.get(k,''),projects[k],v) for k,v in groups.items()]
        chats=sorted((c for c in chats if c.turns),key=lambda c:c.modified,reverse=True)
        changed=self.chats!=chats or segments!=self.segments
        self.segments=dict(segments)
        self.chats=chats
        return changed or force

