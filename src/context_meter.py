"""Window use for each conversation, computed while the local reader scans history."""
from pathlib import Path
from typing import NamedTuple

class Reading(NamedTuple):
    used:int
    capacity:int

    @property
    def tenths(self):
        # Floor the display and the fill so 99.99% cannot appear to have hit the limit.
        return min(1000,self.used*1000//self.capacity)

    @property
    def percent(self):
        n=self.tenths
        return (str(n//10) if n%10==0 else f'{n//10}.{n%10}')+'%'

    def detail(self,in_project=False):
        hint=''
        if self.tenths>=1000:
            hint='上下文已满，建议在当前项目中新建对话。' if in_project else '上下文已满，建议新建对话。'
        elif self.tenths>=700:
            hint='上下文较长，建议先整理要点，准备新对话。'
        return f'最近一次上下文用量约 {self.percent}（{self.used:,} / {self.capacity:,} tokens）'+('\n'+hint if hint else '')

def advance(previous,kind,payload):
    if kind in ('thread_rolled_back','context_compacted'):return None
    if kind=='task_started':
        limit=payload.get('model_context_window')
        return None if previous and limit and limit!=previous.capacity else previous
    if kind!='token_count':return previous
    info=payload.get('info')
    if not info:return previous
    if not isinstance(info,dict):return None
    cap=info.get('model_context_window')
    last=info.get('last_token_usage')
    used=last.get('total_tokens') if isinstance(last,dict) else None
    if type(cap)!=int or cap<=0 or type(used)!=int or used<0:return None
    return Reading(used,cap)

def by_thread(segments,nav):
    # Use only the segment the desktop identifies as current. Do not sum across
    # files, fall back to older high counts, or inherit a parent chat's usage.
    paths={r['id']:Path(r.get('rollout_path') or '').name.removesuffix('.zst') for r in nav[1]} if nav else {}
    readings={}
    for uid,files in segments.items():
        last=paths.get(uid)
        if last:value=files.get(last)
        elif len(files)==1:value=next(iter(files.values()))
        else:value=None
        if value is not None:readings[uid]=value
    return readings
