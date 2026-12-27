"""Fail closed on stale or unexpected files inside the staged pilot data folder."""
from pathlib import Path
import argparse
from hashlib import sha256
import json

from art.install import ROOT, patch

LOCK=Path(__file__).with_name('payload-lock.json')


def manifest(root):
    found={}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('links cannot be staged')
        if path.is_file():
            found[path.relative_to(root).as_posix()]=sha256(path.read_bytes()).hexdigest()
    return found


def check(root,lock,create=False):
    expected=json.loads(lock.read_bytes())
    base={k:v for k,v in expected.items() if not k.startswith('Corner/')}
    actual=manifest(root)
    if actual==base and create:
        patch(root/'Grey',root/'Corner')
        actual=manifest(root)
    if actual!=expected:
        bad=sorted(k for k in set(actual)|set(expected) if expected.get(k)!=actual.get(k))
        raise ValueError('unexpected, stale or missing runtime files: '+', '.join(bad))
    print(len(expected),'review payloads verified')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    check(ROOT,LOCK,a.create)
