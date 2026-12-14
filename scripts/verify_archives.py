"""Transaction audit on disposable Steam fixtures. Never launches a game or mod.

By default use the previously audited local archives. --synthetic substitutes
small files, --online downloads a selected subset using the production client.
"""
import argparse
import struct
import tempfile
import json
from pathlib import Path
import shutil
import sys
import time
import os

ROOT=Path(__file__).resolve().parents[1]
if os.name=='nt' and not str(ROOT).startswith('\\\\?\\'):
    ROOT=Path('\\\\?\\'+str(ROOT))  # Preserve deep shader paths on the Windows QA host.
sys.path.insert(0,str(ROOT))
from eclipse import EclipseManager, digest, allowed_recipes, validate_recipes

if not __debug__:
    raise SystemExit("Verification requires Python assertions")
parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--synthetic', action='store_true')
mode.add_argument('--online', action='store_true')
parser.add_argument('--slug', action='append', default=[])
parser.add_argument('--report', type=Path)
args = parser.parse_args()
recipes = allowed_recipes(validate_recipes(json.loads((ROOT/'recipes.json').read_bytes())))
if args.online and not args.slug:
    parser.error('List individual downloads with --slug')
if args.slug:
    for slug in args.slug:
        if slug not in recipes:
            parser.error('Unsupported or paused release: ' + slug)
    recipes = {k:recipes[k] for k in args.slug}
titles = {i['slug']:i['title'] for i in json.loads((ROOT/'catalog.json').read_bytes())}
tool = ROOT/'research/7zip-win/7z.exe'
report = []
started = time.time()
method = 'synthetic' if args.synthetic else 'online' if args.online else 'offline'

def audit(case, slug, recipe):
    home=case/'home';steam=home/'.local/share/Steam/steamapps'
    root=steam/'common'/slug;root.mkdir(parents=True)
    appid=recipe.get('appid') or '777777'
    build=(recipe.get('builds') or ['99999999'])[0]
    if recipe.get('appid'):
        (steam/f'appmanifest_{appid}.acf').write_text(
            f'"appid" "{appid}" "name" "{titles[slug]}" "installdir" "{slug}" "buildid" "{build}"',encoding='utf8')
    else:
        appid = '4000000000'
        config = steam.parent/'userdata/1/config'
        config.mkdir(parents=True)
        exe = root / recipe['anchors'][0]
        data = b'\x00shortcuts\0\x000\0\x02appid\0' + struct.pack('<I', int(appid))
        data += b'\x01AppName\0' + titles[slug].encode() + b'\0\x01Exe\0"' + str(exe).encode() + b'"\0\x08\x08'
        (config/'shortcuts.vdf').write_bytes(data)
    for directory in recipe.get('anchor_dirs',[]):
        (root/directory).mkdir(parents=True,exist_ok=True)
    for path in set(recipe.get('anchors',[]) + recipe['files'][:1]):
        f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(('ORIGINAL '+path).encode())
    for removal in recipe.get('remove',[]):
        if 'path' in removal:
            path=removal['path']
        else:
            name='test-hq.bin' if 'hq' in removal['glob'] else 'test-optional.pak'
            path=removal['folder']+'/'+name
        f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'ORIGINAL REMOVED ASSET')
    prefix=steam/'compatdata'/appid/'pfx/drive_c/windows/system32'
    if recipe.get('prefix_copies'):
        prefix.mkdir(parents=True);(prefix/'cryptbase.dll').write_bytes(b'ORIGINAL WINE BUILTIN')
    original={f.relative_to(root).as_posix():digest(f) for f in root.rglob('*') if f.is_file()}
    manager=EclipseManager(ROOT,case/'settings',case/'runtime',home)
    if os.name == 'nt' and tool.is_file():
        manager.extractor = lambda: str(tool)
    assert manager.game(appid, slug)['can_install'], slug
    def download(asset,target):
        folder='starfield-textures' if asset['url']!=recipe['url'] else slug
        source=ROOT/'research'/folder/'payload.rar'
        assert digest(source)==asset['sha256'], 'Pinned archive hash mismatch: '+folder
        shutil.copyfile(source,target)
    if args.synthetic:
        def synthesize(archive, dest):
            for relative in manager.extraction_files:
                path = dest / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'QA ' + relative.encode())
        manager.download = lambda asset, target: target.write_bytes(b'FIXTURE')
        manager.extractor = lambda: 'synthetic'
        manager.extract = synthesize
    elif not args.online:
        manager.download = download
    result=manager.apply(slug,appid,'MANGOHUD=1 %command%' if recipe.get('launch') else None)
    assert result['ok'],(slug,result)
    if result.get('launch_pending'):
        task=manager.launch_task(appid)
        assert 'MANGOHUD=1' in task['options']
        manager.finish_launch(appid, task['task_id'], task['phase'])
    state=json.loads(manager.journal(appid).read_text(encoding='utf8'))
    roots={k:Path(v) for k,v in state['roots'].items()}
    for entry in state['entries']:
        target=roots[entry['scope']]/entry['path']
        if entry['action']=='remove':
            assert not target.exists(),(slug,entry['path'])
        else:
            assert digest(target)==entry['installed'],(slug,entry['path'])
    result=manager.restore(appid)
    assert result['ok'],(slug,result)
    if result.get('launch_pending'):
        task = manager.launch_task(appid)
        assert task['options']=='MANGOHUD=1 %command%'
        manager.finish_launch(appid, task['task_id'], task['phase'])
    restored={f.relative_to(root).as_posix():digest(f) for f in root.rglob('*') if f.is_file()}
    assert original==restored,(slug,'Round-trip file mismatch')
    if recipe.get('prefix_copies'):
        assert (prefix/'cryptbase.dll').read_bytes()==b'ORIGINAL WINE BUILTIN'
    assert not manager.journal(appid).exists()
    assert not any(p.is_file() for p in manager.journal(appid).parent.rglob('*'))
    assert not (manager.runtime/'work').exists()
    report.append(dict(slug=slug,passed=True,installed_files=sum(e['action']=='write' for e in state['entries']),
                       removed_files=sum(e['action']=='remove' for e in state['entries']),
                       launch_options=bool(recipe.get('launch')),assets=1+len(recipe.get('extras',[])),
                       sha256=recipe['sha256']))

for n,(slug,recipe) in enumerate(recipes.items(),1):
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as folder:
        audit(Path(folder),slug,recipe)
    print(f'[{n}/{len(recipes)}] {slug}: {method} PASS',flush=True)
if args.report:
    args.report.write_text(json.dumps(dict(method=method, games=report,
        steam_launch_ack_simulated=True, gameplay_tested=False),indent=2), encoding='utf8')
print(f'{len(report)} {method} round trips passed in {time.time()-started:.1f}s')
