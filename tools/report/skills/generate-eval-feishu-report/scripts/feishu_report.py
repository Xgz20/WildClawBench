#!/usr/bin/env python3
"""Generate a review artifact offline. Publishing always rebuilds and checks the approved plan."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from draft import build, digest
from publish import Publisher
from render import render

INPUTS = ('report.json', 'general_e2e_report_data.json','web_e2e_report_data.json')
MAX_JSON = 512 * 1024 * 1024


def read_report(path):
    if path.is_dir():
        found = [path / name for name in INPUTS if (path/name).is_file()]
        if len(found) != 1:
            raise ValueError('目录应包含唯一一份标准报告 JSON')
        path = found[0]
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as z:
            members = [m for m in z.infolist() if Path(m.filename).name in INPUTS]
            if len(members) != 1 or members[0].file_size > MAX_JSON:
                raise ValueError('报告包中应有唯一且大小合理的报告 JSON')
            selected = members[0]
            members = [m for m in z.infolist() if Path(m.filename).parent == Path(selected.filename).parent]
            names = {Path(m.filename).name:m for m in members}
            if len(names) != len(members):
                raise ValueError('报告包存在同名文件')
            raw = z.read(selected)
            if 'report-manifest.json' in names:
                manifest = names['report-manifest.json']
                if manifest.file_size > 1024*1024:
                    raise ValueError('回执过大')
                recorded = json.loads(z.read(manifest))['artifacts']
                for kind, expected in [('json','report.json'),('md','report.md'),('xlsx','report.xlsx')]:
                    if kind == 'json' or kind in recorded:
                        if (recorded[kind]['path'] != expected or names[expected].file_size > MAX_JSON
                                or hashlib.sha256(z.read(names[expected])).hexdigest() != recorded[kind]['sha256']):
                            raise ValueError('离线包内报告与生成回执不一致')
    elif path.suffix.lower() == '.json' and path.stat().st_size <= MAX_JSON:
        raw = path.read_bytes()
    else:
        raise ValueError('需要标准报告 JSON、目录或离线 ZIP')
    return json.loads(raw.decode('utf-8-sig')), hashlib.sha256(raw).hexdigest()


def prepare(source, options):
    data, sha = read_report(source)
    plan = build(data, options, sha)
    preview = render(plan)
    plan['preview_sha256'] = hashlib.sha256(preview.encode()).hexdigest()
    plan['sha256'] = digest(plan)
    return plan, preview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['draft','publish','compare','units'])
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--with-goal', action='store_true',
                        help='Include the frozen evaluation goal and source digest with the unit list')
    parser.add_argument('--options', type=Path, help='UTF-8 JSON publication brief')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--approve-sha256')
    parser.add_argument('--lark-cli', default='lark-cli')
    args = parser.parse_args()
    if args.with_goal and args.action != 'units':
        parser.error('--with-goal is only valid for units')
    options = json.loads(args.options.read_text(encoding='utf8')) if args.options else {}
    if args.action == 'units':
        data, sha = read_report(args.source)
        labels = data.get('presentation',{}).get('unit_labels',{})
        scene = data.get('scene') or data.get('presentation',{}).get('scenario') or ('web' if 'detail_rows' in data else 'general')
        units = [{'id': u.get('unit_id') or u.get('unit'), 'scene': scene,
                  'name': labels.get(u.get('unit_id')) or u.get('label') or u.get('unit')}
                 for u in data['units']]
        result = {'evaluation_goal': data.get('evaluation_goal') or '', 'source_sha256': sha,
                  'units': units} if args.with_goal else units
        print(json.dumps(result, ensure_ascii=False))
        return
    plan, page = prepare(args.source, options)
    if args.action == 'compare':
        if not plan['comparisons']:
            raise ValueError('请提供基线和目标单元')
        print(json.dumps({'source_sha256':plan['source_sha256'],'pairs':plan['comparisons']}, ensure_ascii=False))
        return
    if not args.output:
        parser.error('--output is required for draft and publish')
    directory = args.output
    if args.action == 'draft':
        directory.mkdir(parents=True,exist_ok=False)
        (directory/'draft.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf8')
        (directory/'preview.html').write_text(page, encoding='utf8')
        print(json.dumps({'sha256':plan['sha256'],'source_sha256':plan['source_sha256'],
                          'title':plan['title'],'blocks':len(plan['blocks'])}, ensure_ascii=False))
        return
    if (args.approve_sha256 != plan['sha256'] or
            json.loads((directory/'draft.json').read_text(encoding='utf8')) != plan or
            (directory/'preview.html').read_text(encoding='utf8') != page):
        raise ValueError('请审阅最新草稿并确认相同的摘要')
    print(json.dumps(Publisher(args.lark_cli).publish(plan,directory/'publication.json')))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, IndexError, OSError, zipfile.BadZipFile) as exc:
        print('飞书报告处理失败。' + (str(exc) if type(exc) is ValueError else '请核对报告格式、配置或输出目录。'),file=sys.stderr)
        sys.exit(2)
