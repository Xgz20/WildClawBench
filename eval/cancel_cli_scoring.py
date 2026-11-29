"""Owned CLI scoring resource cleanup; no execution or judging."""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.scoring_cancel import cancel_resources,cancel_e2e_resources
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--agentcube-config');p.add_argument('--scoring-set',action='store_true')
a=p.parse_args()
print(json.dumps((cancel_e2e_resources if a.scoring_set else cancel_resources)(a.root,json.loads(a.config.read_text()),a.agentcube_config),ensure_ascii=False))
