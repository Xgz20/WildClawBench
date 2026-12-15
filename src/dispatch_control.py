"""Durable dispatch intent shared by framework schedulers and the platform."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
import json
import os
import tempfile
import time
import uuid

SCHEMA = 'wildclawbench.dispatch-control/v1'


def read(root):
    path = Path(root) / 'control/dispatch.json'
    if not path.exists():
        return {'schema': SCHEMA, 'desired': 'running', 'generation': 0}
    if path.is_symlink():
        raise ValueError('DISPATCH_CONTROL_PATH_INVALID')
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('schema') != SCHEMA or value.get('desired') not in {'running','paused','cancelled'}:
        raise ValueError('DISPATCH_CONTROL_INVALID')
    return value


@contextmanager
def gate(root, *, lock_name='dispatch.lock'):
    directory = Path(root) / 'control'; directory.mkdir(parents=True, exist_ok=True)
    path = directory / lock_name
    if path.is_symlink(): raise ValueError('DISPATCH_CONTROL_PATH_INVALID')
    with path.open('a+b') as stream:
        if not stream.tell(): stream.write(b'0'); stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            deadline=time.monotonic()+15
            while True:
                try: msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1); break
                except OSError:
                    if time.monotonic()>deadline:raise ValueError('DISPATCH_CONTROL_BUSY')
                    time.sleep(.01)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try: yield
        finally:
            stream.seek(0)
            if os.name == 'nt': msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def request(root, action, *, actor=None, new_work=False, expected_generation=None):
    if action not in {'pause','continue','cancel'}: raise ValueError('DISPATCH_ACTION_INVALID')
    root=Path(root)
    with gate(root):
        before=read(root)
        if expected_generation is not None and before['generation']!=expected_generation:
            raise ValueError('DISPATCH_CONTROL_GENERATION_CHANGED')
        desired={'pause':'paused','continue':'running','cancel':'cancelled'}[action]
        if before['desired']=='cancelled' and action!='cancel' and not new_work:
            raise ValueError('取消已结束原作业，请显式重跑创建新版本')
        if before['desired']==desired:
            if desired=='cancelled':(root/'cancel.json').write_text('{"requested":true}',encoding='utf-8')
            if new_work and desired=='running':(root/'cancel.json').unlink(missing_ok=True)
            return before
        value={'schema':SCHEMA,'desired':desired,'generation':before['generation']+1,
               'request_id':uuid.uuid4().hex,'new_work':bool(new_work),'requested_at':time.time(),'actor':actor}
        directory=root/'control'
        fd,name=tempfile.mkstemp(dir=directory,prefix='.dispatch-')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=False)
            os.replace(name,directory/'dispatch.json')
        finally:
            if os.path.exists(name):os.unlink(name)
        if new_work and desired=='running':(root/'cancel.json').unlink(missing_ok=True)
        if desired=='cancelled':(root/'cancel.json').write_text('{"requested":true}',encoding='utf-8')
        with (directory/'dispatch-events.jsonl').open('a',encoding='utf-8') as events:
            events.write(json.dumps(value,ensure_ascii=False)+'\n');events.flush();os.fsync(events.fileno())
        return value


def claim(root, callback):
    with gate(root):
        if read(root)['desired']!='running':return False
        callback()
        return True


def run_queue(root, items, work, concurrency, *, tick=None, stop_admission=None):
    """No prefetched future queue; intent and admission share the same gate.

    Returns index -> outcome. Unsubmitted items retain their durable queue state.
    In-flight work is drained for pause; cancellation is handled by owned workers.
    """
    results={}; next_index=0; active={}; last_tick=0
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while True:
            while next_index<len(items) and len(active)<concurrency:
                if stop_admission is not None and stop_admission():
                    break
                index=next_index
                def submit():active[pool.submit(work,items[index])]=index
                if not claim(root,submit):break
                next_index+=1
            if not active:break
            done,_=wait(active,timeout=.2,return_when=FIRST_COMPLETED)
            for future in done:results[active.pop(future)]=future.result()
            if tick and time.monotonic()-last_tick>=2:
                tick();last_tick=time.monotonic()
    return results
