"""Independent grading entry point for frozen Harness CLI executions."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.cli_scoring import score, describe

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--describe', action='store_true')
    parser.add_argument('--input-root', type=Path)
    parser.add_argument('--output-root', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--agentcube-config', type=Path)
    parser.add_argument('--rule-review-checkpoint', type=Path, action='append')
    args = parser.parse_args()
    if args.describe:
        print(json.dumps(describe(),ensure_ascii=False))
        sys.exit(0)
    if not all([args.input_root,args.output_root,args.config]):
        parser.error('--input-root, --output-root and --config are required for scoring')
    result = score(args.input_root, args.output_root, json.loads(args.config.read_text()),
                   args.agentcube_config, rule_review_checkpoint=args.rule_review_checkpoint)
    print(json.dumps(result, ensure_ascii=False))
