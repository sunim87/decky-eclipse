"""Developer audit: preserve upstream instructions and inspect all release archives.

No archive payload is executed. Downloads stay outside the distributable runtime.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research'
OUT.mkdir(exist_ok=True)
BZ = Path('C:/Program Files/Bandizip/bz.exe')


sys.path.insert(0, str(ROOT))
from eclipse import BLOCKED_SLUGS, FILE_HOST, SOURCE, open_url, parse_catalog


def catalog():
    with open_url(SOURCE, 'steamdeckbase.org', {'Cache-Control':'no-cache'}) as response:
        raw = response.read(8 * 1024**2 + 1)
    if len(raw) > 8 * 1024**2:
        raise ValueError('Catalog too large')
    page = raw.decode('utf8')
    expected = {item['slug'] for item in parse_catalog(page)}
    stream = []
    for payload in re.findall(r'self\.__next_f\.push\((.*?)\)</script>', page, re.S):
        part = json.loads(payload)
        if len(part)>1 and part[0]==1 and isinstance(part[1],str):
            stream.append(part[1])
    stream = ''.join(stream)
    decoder = json.JSONDecoder()
    items = {}
    for match in re.finditer(r'\{"id":',stream):
        item, _ = decoder.raw_decode(stream,match.start())
        slug = item.get('slug')
        if slug in expected and 'modFileUrl' in item and item.get('status')=='published':
            if not re.fullmatch('[a-z0-9-]+',slug):
                raise ValueError('Invalid catalog slug')
            items[slug] = item
    if set(items)!=expected:
        raise ValueError('Partial catalog')
    (OUT/'catalog.html').write_bytes(raw)
    (OUT/'items.json').write_text(json.dumps(list(items.values()),ensure_ascii=False,indent=2),encoding='utf8')
    return [item for slug,item in items.items() if item['modFileUrl'] and slug not in BLOCKED_SLUGS]


def texts(node):
    if isinstance(node,dict):
        if node.get('type')=='text':
            yield node.get('text','')
        elif node.get('type')=='hardBreak':
            yield '\n'
        for child in node.get('content',[]):
            yield from texts(child)
        if node.get('type') in ('paragraph','heading','listItem'):
            yield '\n'


def archive(item):
    slug = item['slug']
    folder = OUT / slug
    folder.mkdir(exist_ok=True)
    (folder/'instructions.txt').write_text(''.join(texts(item.get('bodyEn') or item.get('body', {}))),encoding='utf8')
    target = folder / 'payload.rar'
    for attempt in range(3):
        try:
            # Resume completed downloads; use a separate partial name until EOF.
            metadata = folder/'archive.json'
            previous = json.loads(metadata.read_bytes()) if metadata.exists() else {}
            if not target.exists() or previous.get('url') != item['modFileUrl'] or (
                    item.get('modFileSize') and target.stat().st_size != item['modFileSize']):
                partial = folder/'payload.part'
                with open_url(item['modFileUrl'], FILE_HOST) as r, open(partial,'wb') as f:
                    expected = int(r.headers.get('Content-Length',0))
                    total = 0
                    while chunk := r.read(1024*1024):
                        total += len(chunk)
                        f.write(chunk)
                if (expected and total != expected) or (item.get('modFileSize') and total != item['modFileSize']):
                    raise ValueError('Incomplete response')
                partial.replace(target)
            result = subprocess.run([str(BZ),'l',str(target)],capture_output=True)
            if result.returncode:
                raise ValueError(result.stderr.decode(errors='replace') or 'Archive listing failed')
            listing = result.stdout.decode('utf8',errors='replace')
            (folder/'listing.txt').write_text(listing,encoding='utf8')
            sha = hashlib.file_digest(open(target,'rb'),'sha256').hexdigest()
            (folder/'archive.json').write_text(json.dumps({'sha256':sha,'size':target.stat().st_size,'url':item['modFileUrl']},indent=2),encoding='utf8')
            return slug, target.stat().st_size, None
        except Exception as e:
            if attempt==2:
                return slug, 0, str(e)
            time.sleep(2)


if __name__=='__main__':
    items = catalog()
    print('Catalog:',len(items),'archives',round(sum(i.get('modFileSize') or 0 for i in items)/1e9,2),'GB',flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = {pool.submit(archive,i):i for i in items}
        for n, job in enumerate(as_completed(jobs),1):
            slug,size,error=job.result()
            print(f'[{n}/{len(items)}] {slug}: '+(error or f'{size/1e6:.1f} MB OK'),flush=True)
