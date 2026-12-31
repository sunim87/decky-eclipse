"""Package runtime files only, excluding dependencies, reference mods and backups."""
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

root = Path(__file__).resolve().parents[1]
package = json.loads((root / 'package.json').read_text(encoding='utf8'))
plugin = json.loads((root / 'plugin.json').read_text(encoding='utf8'))
version = package.get('version')
if plugin.get('name') != 'Decky Eclipse' or not isinstance(plugin.get('flags'), list):
    raise ValueError('plugin.json must declare Decky Eclipse and a flags list')
if not isinstance(version, str) or not re.fullmatch(r'[0-9][0-9A-Za-z.+-]*', version) or plugin.get('version', version) != version:
    raise ValueError('Missing or conflicting plugin version')
repo = package.get('repository', plugin.get('repository'))
url = repo.get('url') if isinstance(repo, dict) else repo
if not isinstance(url, str) or not re.fullmatch(
        r'(?:(?:git\+)?https://github\.com/|github:|git@github\.com:)?sunim87/decky-eclipse(?:\.git)?/?', url, re.I):
    raise ValueError('Decky Eclipse must declare https://github.com/sunim87/decky-eclipse')

out = root.parent / f'Decky-Eclipse-v{version}.zip'
names = ['main.py', 'eclipse.py', 'operations.py', 'downloads.py', 'transfer.py', 'steamdata.py', 'plugin.json', 'package.json', 'catalog.json',
         'recipes.json', 'README.md', 'README.ko.md', 'CHANGELOG.md', 'CHANGELOG.ko.md', 'LICENSE',
         'THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.ko.md', 'dist/index.js',
         'bin/7zzs', 'bin/License.txt', 'bin/readme.txt', 'certs/LICENSE.certifi', 'certs/cacert.pem',
         'docs/MAINTAINING.md', 'docs/MAINTAINING.ko.md', 'docs/SUPPORTED_GAMES.md',
         'docs/SUPPORTED_GAMES.ko.md', 'docs/archive-validation.json']
if (root / 'dist/index.js.map').is_file():
    names.append('dist/index.js.map')

# Keep the last complete ZIP if a required input is missing or a write fails.
with TemporaryDirectory(dir=out.parent) as temp:
    staged = Path(temp) / out.name
    with zipfile.ZipFile(staged, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in names:
            p = root / name
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
                raise ValueError(f'Missing or unsafe package file: {name}')
            info = zipfile.ZipInfo('Decky Eclipse/' + name)
            info.create_system = 3
            mode = 0o100755 if p.name == '7zzs' else 0o100644
            info.external_attr = mode << 16
            data = p.read_bytes()
            if not data or name in ('LICENSE', 'bin/License.txt', 'certs/LICENSE.certifi') and not data.strip():
                raise ValueError(f'Empty package file: {name}')
            # Screenshots live on GitHub. Omit their table from the offline guides.
            if p.name in ('README.md', 'README.ko.md'):
                data = re.sub(rb'<!-- screenshots:start -->.*?<!-- screenshots:end -->[\r\n]*', b'', data, flags=re.S)
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    sha = hashlib.sha256(staged.read_bytes()).hexdigest()
    checksum = staged.with_suffix('.zip.sha256')
    checksum.write_text(f'{sha}  {out.name}\n', encoding='ascii', newline='\n')
    staged.replace(out)
    checksum.replace(out.with_suffix('.zip.sha256'))
print(f'{out}\nSHA256: {sha}')
