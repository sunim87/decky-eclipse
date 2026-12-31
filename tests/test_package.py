import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from zipfile import ZipFile


class PackageTests(unittest.TestCase):
    def test_deckyhub_metadata_and_licenses(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'plugin'
            script = root / 'scripts/package.py'
            required = ('plugin.json', 'package.json', 'LICENSE', 'bin/License.txt', 'certs/LICENSE.certifi')
            for pattern in ('*.py', '*.md', '*.json', 'LICENSE', 'scripts/package.py', 'bin/*', 'certs/*', 'docs/*'):
                for path in source.glob(pattern):
                    if path.is_file():
                        dest = root / path.relative_to(source)
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(path, dest)
            (root / 'dist').mkdir()
            (root / 'dist/index.js').write_bytes(b'// test build')
            (root / 'dist/index.js.bak').write_bytes(b'old build')
            runpy.run_path(str(script))
            archive, = root.parent.glob('*.zip')
            with ZipFile(archive) as z:
                for name in required:
                    self.assertEqual(z.read('Decky Eclipse/' + name), (root / name).read_bytes())
                self.assertNotIn('Decky Eclipse/dist/index.js.bak', z.namelist())
                self.assertEqual(z.getinfo('Decky Eclipse/bin/7zzs').external_attr >> 16, 0o100755)

            original = archive.read_bytes()
            for file, field, value in [('plugin.json', 'flags', {}),
                                       ('plugin.json', 'name', 'Other plugin'),
                                       ('plugin.json', 'version', 'wrong'),
                                       ('package.json', 'repository', 'github:sunim87/decky-proton-fsr')]:
                with self.subTest(field=field):
                    target = root / file
                    data = json.loads(target.read_bytes())
                    data[field] = value
                    target.write_text(json.dumps(data), encoding='utf8')
                    with self.assertRaises(ValueError):
                        runpy.run_path(str(script))
                    shutil.copyfile(source / file, target)
            for name, value in [('LICENSE', b' '), ('dist/index.js', b''), ('operations.py', None),
                                ('bin/7zzs', None), ('certs/cacert.pem', None)]:
                with self.subTest(name=name):
                    target = root / name
                    saved = target.read_bytes()
                    if value is None:
                        target.unlink()
                    else:
                        target.write_bytes(value)
                    with self.assertRaisesRegex(ValueError, name):
                        runpy.run_path(str(script))
                    target.write_bytes(saved)
                    self.assertEqual(archive.read_bytes(), original)
