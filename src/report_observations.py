"""Read original execution observations; never include the scoring agent usage."""
import json
from pathlib import Path
from collections import Counter

from .e2e.common import file_sha256
from .utils.task_timing import read_task_timing


def transcript_tools(path):
    if path.stat().st_size>64*1024*1024:return {'status':'unavailable','total':None,'by_tool':{},'basis':'归档超过只读明细解析上限'}
    calls={};standard=False;partial=False
    # Keep Unicode line separators inside JSON strings intact.
    with path.open(encoding='utf-8-sig', newline='\n') as stream:
        for line in stream:
            if not line.strip():
                continue
            event = json.loads(line)
            message = event.get('message')
            if not isinstance(message, dict) or not isinstance(message.get('content'), list):
                continue
            standard = True
            for block in message['content']:
                if block.get('type') not in {'toolCall', 'tool_use'}:
                    continue
                identifier = block.get('id') or block.get('call_id')
                name = block.get('name')
                if not identifier or not name:
                    partial = True
                    continue
                key = (event.get('sessionId'), identifier)
                if key in calls and calls[key] != name:
                    raise ValueError('REPORT_TOOL_CALL_ID_CONFLICT')
                calls[key] = name
    if not standard:return {'status':'unavailable','total':None,'by_tool':{}}
    return {'status':'partial' if partial else 'complete','total':len(calls),'by_tool':dict(Counter(calls.values())),
            'basis':'冻结标准轨迹中的原始调用 ID 去重；未识别格式保持未知'}


def enrich(source,item,core,resource,files,checked,observation):
    tools={'status':'unavailable','total':None,'by_tool':{}}
    if source['kind']=='cli':
        if provenance := item.get('provenance_file'):
            original=Path(provenance['path']).parent
            timing=read_task_timing(original,source['harness']['id'])
            if timing['status']=='observed':
                resource['agent_duration_seconds']=observation(timing['seconds'],'原执行原生轨迹：'+timing['method'])
                for ref in timing.get('sources',[]):
                    entry={'path':str(original/ref['path']),'sha256':ref['sha256']};checked(entry,source['roots']);files.append(entry)
        if item.get('transcript_file'):
            path=checked(item['transcript_file'],source['roots']);tools=transcript_tools(path)
            if tools['total'] is not None:
                metric=observation(tools['total'],'冻结原执行轨迹 tool_call ID')
                if tools['status']=='partial':metric.update(value=None,known_subtotal=tools['total'],complete=False,status='partial')
                resource['call_count']=metric
        return tools
    if not item.get('execution_record'):return tools
    for ref in item.get('execution_files',[]):checked(ref,source['roots']);files.append(ref)
    record=json.loads(checked(item['execution_record'],source['roots']).read_text(encoding='utf-8-sig'))
    identity=record.get('identity',{})
    if identity.get('task_id')!=item['task_id'] or identity.get('attempt_id')!=item['execution_attempt_id']:
        raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
    metrics=None
    if item.get('resource_metrics'):
        metrics=json.loads(checked(item['resource_metrics'],source['roots']).read_text(encoding='utf-8-sig'))
        if metrics.get('identity')!=identity:raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
        for field in resource:resource[field]=core.metric_observation(metrics,field)
    root=Path(item['execution_unit_root'])
    if not any(root.resolve().is_relative_to(Path(base).resolve()) for base in source['roots']):
        raise ValueError('REPORT_SOURCE_PATH_INVALID')
    return core.report_views.trace_tools(root,record,core.resolve_file,file_sha256,resource_metrics=metrics)
