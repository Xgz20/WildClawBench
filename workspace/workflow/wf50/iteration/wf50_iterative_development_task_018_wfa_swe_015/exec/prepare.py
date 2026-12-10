"""Materialize writable task inputs inside results/project exactly once."""
from pathlib import Path
import hashlib,json,os,shutil


def prepare(root=None):
    root=Path(root or Path(__file__).resolve().parent)
    seed=root/'seed';target=root/'results'/'project'
    marker=target/'.astudio-workspace-ready.json'
    if marker.is_file():return target
    if target.exists() and any(target.iterdir()):
        raise RuntimeError('Uninitialized nonempty results/project; refusing to overwrite work')
    target.mkdir(parents=True,exist_ok=True)
    if seed.exists():
        for item in seed.iterdir():
            destination=target/item.name
            if item.is_dir():shutil.copytree(item,destination)
            else:shutil.copy2(item,destination)
    packed=root/'packed-seed.json'
    if packed.exists():
        for item in json.loads(packed.read_text(encoding='utf-8')):
            dest=target/item['path'];dest.parent.mkdir(parents=True,exist_ok=True)
            h=hashlib.sha256()
            with dest.open('wb') as out:
                for part in item['parts']:
                    data=(root/part).read_bytes();h.update(data);out.write(data)
            if h.hexdigest()!=item['sha256']:raise RuntimeError('Packed input hash mismatch')
    modes=root/'seed-modes.json'
    if os.name!='nt' and modes.exists():
        for relative,mode in json.loads(modes.read_text(encoding='utf-8')).items():
            p=target/relative
            if p.is_file():p.chmod(mode)
    names=root/'seed-name-map.json'
    if names.exists():
        for original,stored in json.loads(names.read_text(encoding='utf-8')).items():
            source=target/stored;destination=target/original
            if source.exists():source.rename(destination)
    (target/'submission').mkdir(exist_ok=True)
    (target/'output').mkdir(exist_ok=True)
    marker.write_text(json.dumps({'schema_version':1,'location':'results/project'})+'\n',encoding='utf-8')
    return target


if __name__=='__main__': print(prepare())
