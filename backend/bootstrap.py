"""Initialize host-only Compose secret files once. Do not print their contents."""
from pathlib import Path
from secrets import token_hex

if __name__ == '__main__':
    root = Path('secrets')
    root.mkdir(mode=0o700, exist_ok=True)
    if root.stat().st_mode & 0o077:
        raise SystemExit('Use a private secrets directory')
    for name in ('database', 'operator', 'viewer'):
        path = root/name
        if not path.exists():
            with path.open('x') as f:
                f.write(token_hex(32))
            # Compose mounts this single file under /run/secrets for uid 10001.
            path.chmod(0o444)
