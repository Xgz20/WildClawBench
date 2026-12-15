"""Compare only the evidence frozen with each selected round, without fetching a catalog."""
from collections import defaultdict

from .e2e.common import digest

MODE = 'selected-source-definitions/v2'
NOTE = '版本差异仅供参考。报告按各来源所选成绩统计，缺席用例留空。是否重跑执行或重评由你决定。'


def field_digests(contract):
    groups = {
        '提示词': ('prompt',),
        '执行条件': ('env', 'skills', 'warmup'),
        '规则检查': ('automated_checks',),
        '评分标准': ('llm_judge_rubric', 'rubric_criteria', 'judge_evidence'),
        '评分方式与权重': ('grading_type', 'grading_weights'),
    }
    return {label: digest([contract.get(k) for k in keys]) for label, keys in groups.items()}


def summarize(units):
    libraries = {u['dataset']['id'] for u in units}
    if len(libraries) != 1:
        raise ValueError('REPORT_DATASET_LIBRARY_MISMATCH')
    tasks = defaultdict(list)
    sources, identities = [], []
    all_releases = set()
    for unit in sorted(units, key=lambda u: u['id']):
        release = unit['dataset'].get('release')
        scores = set()
        ids = set()
        for row in sorted(unit['rows'], key=lambda r: (r['task_id'], r['run_index'])):
            task = row['task_id']
            ids.add(task)
            definition = row['task_definition']
            lineage = row['lineage']
            revision = lineage.get('scoring_revision')
            score_release = revision['scoring_dataset']['id'] if revision else release
            scores.add(score_release)
            fields = None
            if definition['status'] == 'complete':
                fields = {**definition['field_digests'],
                          '公开执行材料': definition['materials'].get('workspace_exec_sha256'),
                          '私有评分材料': definition['materials'].get('ground_truth_sha256'),
                          '用例文档': definition['source_task_sha256']}
            tasks[task].append((unit['id'], row['run_index'], release, score_release, fields))
            identities.append([unit['id'], unit['dataset'], task, row['run_index'], fields,
                               definition['contract_sha256'], revision])
        if not ids:
            raise ValueError('REPORT_SOURCE_EMPTY')
        sources.append({'id': unit['id'], 'label': unit['label'], 'release': release,
                        'scoring_releases': sorted(scores, key=str), 'task_count': len(ids)})
        all_releases.update([release, *scores])

    differences = []
    for task_id, records in sorted(tasks.items()):
        known = [r[-1] for r in records if r[-1] is not None]
        fields = [k for k in (known[0] if known else {}) if len({v[k] for v in known}) > 1]
        if len(known) != len(records):
            fields.append('部分定义缺失')
        missing = sorted({u['id'] for u in units} - {r[0] for r in records})
        if missing:
            fields.append('用例范围')
        if any(release != score for _, _, release, score, _ in records):
            fields.append('跨版本重评')
        if fields:
            groups = defaultdict(list)
            for source, index, release, score, values in records:
                groups[(source, release, score, digest(values))].append(index)
            variants = []
            fingerprints = {}
            for (source, release, score, fingerprint), indices in groups.items():
                variants.append({'source': source, 'rounds': indices, 'release': release,
                                 'scoring_release': score,
                                 'variant': fingerprints.setdefault(fingerprint, len(fingerprints) + 1)})
            differences.append({'task_id': task_id, 'fields': fields, 'missing_in': missing, 'variants': variants})
    releases = sorted(all_releases, key=str)
    dataset = {'id': next(iter(libraries)), 'release': releases[0] if len(releases) == 1 else None,
               'releases': releases, 'identity_mode': MODE, 'digest': digest(identities)}
    return dataset, {'sources': sources, 'differences': differences, 'mixed': len(releases) > 1}, sorted(tasks)


def tables(comparison, labels):
    if not comparison or not (comparison['mixed'] or comparison['differences']):
        return []
    def label(version):
        return version or '未记录冻结版'
    sources = [[labels[s['id']], s['id'], label(s['release']),
                '、'.join(map(label, s['scoring_releases'])), s['task_count']] for s in comparison['sources']]
    rows = []
    for item in comparison['differences']:
        for v in item['variants']:
            rows.append([item['task_id'], '、'.join(item['fields']), labels[v['source']],
                         '、'.join(map(str, v['rounds'])), label(v['release']), label(v['scoring_release']),
                         v['variant']])
        for source in item['missing_in']:
            rows.append([item['task_id'], '用例缺席', labels[source], None, None, None, None])
    result = [dict(title='冻结用例版本', headers=['比较对象', '来源ID', '执行用例版本', '评分用例版本', '用例数'],
                   rows=sources, notes=[NOTE], formats={})]
    if rows:
        result.append(dict(title='用例版本差异', headers=['用例ID', '差异项', '比较对象', '轮次', '执行用例版本',
                                                     '评分用例版本', '内容分组'], rows=rows, formats={},
                           notes=['同题相同编号表示已记录的用例定义和材料相同。']))
    return result
