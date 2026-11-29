"""Prepare versioned legacy scoring evidence; never execute a Harness or judge."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.cli_scoring_inputs import recover_codex_input


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', type=Path, required=True)
    args = parser.parse_args()
    request = json.loads(args.request.read_text(encoding='utf-8'))
    results = {str(item['result_id']): recover_codex_input(item, Path(request['recovery_root']))
               for item in request['items']}
    print(json.dumps({'schema': 'wildclawbench.cli-scoring-input-preparation/v1', 'results': results}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print(json.dumps({'error': str(error)}, ensure_ascii=False))
        sys.exit(2)
