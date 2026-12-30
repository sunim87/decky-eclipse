"""Generate English release notes with the original Korean notes in a disclosure."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
tag = 'v' + sys.argv[1].removeprefix('v')
repo = 'https://github.com/sunim87/decky-eclipse'
archive = f'{repo}/releases/download/{tag}/Decky-Eclipse-{tag}.zip'


def section(filename):
    text = (root / filename).read_text(encoding='utf8')
    pattern = rf'^## {re.escape(tag)}(?=\s|$)[^\n]*\n(.*?)(?=^## |\Z)'
    match = re.search(pattern, text, re.M | re.S)
    if not match or not match[1].strip():
        raise SystemExit(f'Missing {tag} in {filename}')
    return match[1].strip()


print(f"""{section('CHANGELOG.md')}

[Download the plugin ZIP]({archive}) · [SHA-256 checksum]({archive}.sha256) · [Current user guide]({repo}/blob/main/README.md)

<details>
<summary><strong>한국어 릴리스 노트 · {tag}</strong></summary>

{section('CHANGELOG.ko.md')}

[설치 ZIP 다운로드]({archive}) · [SHA-256 체크섬]({archive}.sha256) · [최신 사용 안내]({repo}/blob/main/README.ko.md)

</details>""")
