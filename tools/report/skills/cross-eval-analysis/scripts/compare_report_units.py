#!/usr/bin/env python3
"""Same-case differences for configuration, model, version and component studies."""
from pathlib import Path
import argparse
import json
import sys

# The publisher and the analyst must agree on units, denominators and matched samples.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generate-eval-feishu-report' / 'scripts'))
from comparison import comparisons, normalize
from feishu_report import read_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--options', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    options = json.loads(args.options.read_text(encoding='utf8'))
    data, source_hash = read_report(args.source)
    units = normalize(data, options.get('aliases'))
    pairs = comparisons(units, options['pairs'])
    if not pairs:
        parser.error('至少选择一组对照')
    result = {'source_sha256':source_hash, 'goal':options.get('goal') or data.get('evaluation_goal',''),
              'units':{uid:u['name'] for uid,u in units.items()}, 'pairs':pairs}
    with args.output.open('x',encoding='utf8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
