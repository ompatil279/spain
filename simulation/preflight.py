"""Fail closed on stale or unexpected files inside the staged pilot data folder."""
from pathlib import Path
import argparse
from tempfile import TemporaryDirectory
from hashlib import sha256
import json

from art.install import ROOT, patch

LOCK=Path(__file__).with_name('payload-lock.json')


# Only migrate byte-identical generated Step 07 tiles. Leave user edits alone.
PRIOR = {
    "Corner/E-1_N-1.json": "14d61c4c80cd01fe06d698f95e1b903ceb942c4a1d4b535389eed9f63802a130",
    "Corner/E-1_N0.json": "9055c91387c829683fae1d22a879661a53bc37b8a40cc73ce4730743af365fc5"
}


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
    if create and actual!=expected and actual=={**base,**PRIOR}:
        with TemporaryDirectory(dir=root.parent) as tmp:
            work = Path(tmp)
            patch(root/'Grey',work/'Corner')
            if {**base,**manifest(work)} != expected:
                raise ValueError('replacement corner failed verification')
            (root/'Corner').rename(work/'old')
            try:
                (work/'Corner').rename(root/'Corner')
            except OSError:
                (work/'old').rename(root/'Corner')
                raise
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
