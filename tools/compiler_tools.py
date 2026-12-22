"""Stage the two pinned npm packages locally. Never execute npm install scripts."""
import base64
import hashlib
import io
from pathlib import Path
import tarfile
import urllib.request

BUILD = Path(__file__).resolve().parents[1]/'build'
TOOLS = [
 ('psyq-wasm','1.0.0','cc','fXktZFs61ub/1XZv2Z1+z2EMMH09bPf8SNAfs0mOregUcZrD3orQia8feaSVw0qSkXh8ls6ZmtDii8b/zpVA5g=='),
 ('psyq-asm','0.2.0','asm','alH3W/v0419jlOuDTBn+8B5tU/43VM+dHErokDD0IloxxWTaecZAGZcBZlPzuK6YrN752QX7Cft3v4RLD70KMQ==')
]

def prepare():
    for name,ver,folder,expected in TOOLS:
        filename=f'{name}-{ver}.tgz'
        url=f'https://registry.npmjs.org/{name}/-/{filename}'
        cache=BUILD/'npm'/filename
        local=Path.home()/'Downloads'/filename
        if cache.is_file() or local.is_file():
            blob=(cache if cache.is_file() else local).read_bytes()
        else:
            print('Fetching',url)
            with urllib.request.urlopen(url,timeout=45) as response:
                blob=response.read(16*1024*1024)
        if hashlib.sha512(blob).digest()!=base64.b64decode(expected):
            raise ValueError(f'Unexpected SHA-512 for {filename}. Get a clean copy from {url}.')
        if not cache.exists():
            cache.parent.mkdir(exist_ok=True,parents=True)
            cache.write_bytes(blob)
        root=BUILD/folder
        with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as archive:
            for entry in archive:
                parts=entry.name.split('/')
                if parts[0]!='package' or any(p in ('','..','.') or '\\' in p or ':' in p for p in parts):
                    raise ValueError(entry.name)
                if not entry.isfile(): raise ValueError(entry.name)
                dest=root/entry.name
                if not dest.resolve().is_relative_to(BUILD.resolve()): raise ValueError(entry.name)
                data=archive.extractfile(entry).read()
                if dest.exists() and dest.read_bytes()==data: continue
                dest.parent.mkdir(exist_ok=True,parents=True)
                dest.write_bytes(data)
        print(f'Verified {name} {ver}')
if __name__=='__main__':
    prepare()
