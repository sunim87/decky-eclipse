"""Multi-archive installation transactions, including removals and Proton files."""
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
import re
import shutil
import stat
import time
import uuid
from contextlib import contextmanager, suppress

from eclipse import BLOCKED_APPID, BLOCKED_SLUGS, digest, inside, save
from steamdata import steam_root
from transfer import Cancelled


def merge_launch(current, spec):
    value = current
    if '%command%' not in value:
        # Steam's argument-only form becomes explicit when adding environment variables.
        value = value.strip()
        env_prefix = re.match(r'^(?:[A-Za-z_][A-Za-z0-9_]*=(?:"[^"]*"|\x27[^\x27]*\x27|\S*)\s*)*', value).group(0)
        value = ' '.join(filter(None, (env_prefix.rstrip(), '%command%', value[len(env_prefix):].strip())))
    value, arguments = value.split('%command%', 1)
    # Keep quoted values and escaped spaces intact, including in wrapper arguments.
    words = re.compile(r'''(?:[^\s"'\\]|\\.|"(?:[^"\\]|\\.)*"|'[^']*')+''')
    for name, wanted in spec.get('env', {}).items():
        matches = [m for m in words.finditer(value) if m[0].startswith(name + '=')]
        if name == 'WINEDLLOVERRIDES' and matches:
            # Shell assignments take effect in order. Preserve unrelated overrides
            # from the effective (last) assignment.
            old = matches[-1][0].split('=', 1)[1]
            if len(old) >= 2 and old[0] in ('"', "'") and old[0] == old[-1]:
                old = old[1:-1]
            required = {n for group in wanted.lower().split(';') for n in group.split('=', 1)[0].split(',')}
            keep = []
            for group in old.split(';'):
                if '=' not in group:
                    continue
                names, setting = group.split('=',1)
                names = ','.join(n for n in names.split(',') if n.strip().lower() not in required)
                if names:
                    keep.append(names + '=' + setting)
            wanted = ';'.join(keep + [wanted])
        assignment = name + '="' + wanted + '"'
        if matches:
            start, end = matches[-1].span()
            value = value[:start] + assignment + value[end:]
            for duplicate in reversed(matches[:-1]):
                value = value[:duplicate.start()] + value[duplicate.end():].lstrip()
        else:
            value = assignment + ' ' + value
    value += '%command%' + arguments
    args = spec.get('args', '')
    if args:
        existing, needed = words.findall(arguments), args.split()
        if not any(existing[i:i + len(needed)] == needed for i in range(len(existing))):
            value = value.rstrip() + ' ' + args
    return value.strip()


def prefix_root(manager, game):
    root = Path(game['path'])
    libraries = [root.parents[1]] if game.get('source') != 'shortcut' else []
    libraries.append(steam_root(manager.home)/'steamapps')
    for library in libraries:
        path = library/'compatdata'/game['appid']/'pfx/drive_c/windows/system32'
        if path.is_dir():
            return path.resolve()
    raise ValueError('Proton 프리픽스가 없습니다. 게임을 한 번 실행한 뒤 종료하고 설치하세요.')


def target_path(root, rel, scope):
    # Proton's Windows directory is case-insensitive to Wine, but not to Linux.
    if scope == 'prefix':
        parts = []
        parent = root
        for part in Path(rel).parts:
            matches = [p.name for p in parent.iterdir() if p.name.casefold()==part.casefold()] if parent.is_dir() else []
            if len(matches)>1:
                raise ValueError('대소문자가 충돌하는 Proton 파일입니다: ' + rel)
            parts.append(matches[0] if matches else part)
            parent = parent/parts[-1]
        rel = '/'.join(parts)
    return inside(root, rel, allow_leaf_link=scope=='prefix')


def backup_path(journal, entry, state):
    rel = entry['path']
    if state.get('format', 1) >= 2:
        rel = entry.get('scope','game') + '/' + rel
    return inside(journal.parent, 'original/' + rel)


def add_plan(plans, roots, source, scope, rel, action='write'):
    if scope not in roots:
        raise ValueError('허용되지 않은 설치 영역입니다.')
    target = target_path(roots[scope], rel, scope)
    key = (scope, target.relative_to(roots[scope]).as_posix())
    if key in plans:
        raise ValueError('중복된 설치 대상입니다: ' + rel)
    plans[key] = dict(source=source, scope=scope, path=key[1], action=action, target=target)


def check_opti_files(root, plans):
    targets = {p['target'].as_posix().casefold() for p in plans.values() if p['scope'] == 'game'}
    checked = set()
    for plan in plans.values():
        if plan['scope'] != 'game':
            continue
        folder = plan['target'].parent
        while folder not in checked and (folder == root or root in folder.parents):
            checked.add(folder)
            manifest = folder / '.decky-optiscaler.json'
            try:
                info = manifest.lstat()
            except FileNotFoundError:
                info = None
            if info is not None:
                if manifest.is_symlink() or not manifest.is_file() or info.st_size > 8*1024*1024:
                    raise ValueError("OptiScaler 설치 기록을 확인하세요.")
                try:
                    data = json.loads(manifest.read_text(encoding="utf8"))
                except (OSError, ValueError) as exc:
                    raise ValueError("OptiScaler 설치 기록을 읽지 못했습니다.") from exc
                if not isinstance(data, dict) or not isinstance(data.get("files"), list):
                    raise ValueError("OptiScaler 설치 기록을 확인하세요.")
                for name in [manifest.name, *data["files"], data.get("filename") or "OptiScaler.ini"]:
                    if not isinstance(name, str) or not name:
                        raise ValueError("OptiScaler 설치 기록을 확인하세요.")
                    if (folder / name).as_posix().casefold() in targets:
                        raise ValueError("OptiScaler와 같은 파일을 사용합니다. 다른 설치 파일명을 선택하세요: " + name)
            if folder == root:
                break
            folder = folder.parent


def validate_files(dest, asset):
    payload = inside(dest, asset['payload'])
    files = {f.relative_to(payload).as_posix():f for f in payload.rglob('*') if f.is_file()}
    if set(files) != set(asset['files']):
        missing=set(asset['files'])-set(files);extra=set(files)-set(asset['files'])
        raise ValueError(f'압축 파일 구성이 검증된 목록과 다릅니다. 누락 {len(missing)}개, 추가 {len(extra)}개.')
    return files


def file_identity(path):
    """Detect replacements, edits, removals and creation during long I/O."""
    try:
        st = path.lstat()
    except FileNotFoundError:
        return None
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode)


def check_journal(path, expected):
    if not expected or file_identity(path) != expected:
        raise ValueError("백업 내용이 변경되었습니다. 새로고침 후 다시 확인하세요.")


def publish_new(tmp, target):
    # Publish an initial journal or backup without replacing a concurrent writer's file.
    if os.name == 'nt':
        tmp.rename(target)
    else:
        os.link(tmp, target)


def selected_game(manager, appid, slug):
    game = manager.game(appid)
    if game and game.get('mod_slug') != slug:
        return manager.game(appid, slug)
    return game


def check_install(manager, game, slug, roots, recipe):
    current = selected_game(manager, game['appid'], slug)
    if not current or current.get('mod_slug') != slug or not current.get('can_install'):
        raise ValueError('설치 조건이 변경되었습니다. 목록을 새로고침하세요.')
    if any(game.get(key) != current.get(key) for key in ('build', 'source', 'path', 'shortcut_root')):
        raise ValueError('작업 중 게임 빌드 또는 설치 위치가 변경되었습니다. 목록을 새로고침하세요.')
    if 'prefix' in roots and prefix_root(manager, current) != roots['prefix']:
        raise ValueError('작업 중 Proton 프리픽스 위치가 변경되었습니다.')
    root = roots['game']
    for anchor in recipe.get('anchors', []):
        if not inside(root, anchor).is_file():
            raise ValueError('게임의 필수 파일을 찾을 수 없습니다: ' + anchor)
    for folder in recipe.get('anchor_dirs', []):
        if not inside(root, folder).is_dir():
            raise ValueError('게임 설치 구조가 다릅니다: ' + folder)
    manager.stopped(game['appid'], root)


def prepare_plans(assets, roots):
    plans = {}
    for n, asset in enumerate(assets):
        for rel in asset['files']:
            add_plan(plans, roots, (n, rel), asset.get('scope', 'game'), rel)
    recipe = assets[0]
    for entry in recipe.get('prefix_copies', []):
        add_plan(plans, roots, (0, entry['source']), 'prefix', entry['path'])
    root = roots['game']
    for removal in recipe.get('remove', []):
        if 'glob' in removal:
            folder = inside(root, removal['folder'])
            targets = folder.glob(removal['glob']) if folder.is_dir() else []
        else:
            targets = [inside(root, removal['path'])]
        for target in targets:
            if target.is_file():
                add_plan(plans, roots, None, 'game', target.relative_to(root).as_posix(), 'remove')
    for plan in plans.values():
        plan['identity'] = file_identity(plan['target'])
    return plans


def verify_target(roots, entry, identity):
    scope = entry.get('scope', 'game')
    target = target_path(roots[scope], entry['path'], scope)
    if file_identity(target) != identity:
        raise ValueError('작업 중 대상 파일이 변경되었습니다: ' + entry['path'])
    return target


def temp_path(target, state):
    token = state['transaction_id']
    if not re.fullmatch('[0-9a-f]{32}', token):
        raise ValueError('잘못된 설치 기록입니다.')
    return target.with_name('.decky-eclipse-' + token + '.tmp')


@contextmanager
def staging_file(target, state, link=None):
    """An interrupted copy can be located by its saved transaction ID."""
    tmp = temp_path(target, state)
    if link is not None:
        os.symlink(link, tmp)
    else:
        tmp.touch(exist_ok=False)
    try:
        yield tmp
    finally:
        tmp.unlink(missing_ok=True)


def cleanup_backups(journal, entries, state):
    # Never remove the whole tree. Earlier versions and users may have left
    # unrelated files here. Only clean up the originals owned by this operation.
    for entry in entries:
        if not entry['existed'] or entry.get('original_link'):
            continue
        with suppress(OSError, ValueError):
            backup = backup_path(journal, entry, state)
            # Steam may acknowledge the restoration long after its files were copied.
            if 'backup_identity' in entry:
                if list(file_identity(backup) or ()) != entry['backup_identity']:
                    continue
            elif state.get('phase') == 'restore_launch_pending' and digest(backup) != entry['original']:
                continue  # Pending restore from an older version.
            backup.unlink(missing_ok=True)
            for folder in backup.parents:
                if folder == journal.parent.resolve():
                    break
                folder.rmdir()


def complete_restore(path, state):
    path.unlink()
    cleanup_backups(path, state['entries'], state)
    with suppress(OSError):
        path.parent.rmdir()


def wait_for_launch(path, state, phase):
    state.update(phase=phase, task_id=uuid.uuid4().hex)
    save(path, state)


def apply(manager, slug, appid, launch_before=None, allow_build_mismatch=False, owner=None, expected_build=None, expected_path=None):
    journal = None
    work = None
    wrote_journal = False
    committed = 0
    backups_started = []
    archives = []
    assets = []
    try:
        manager.update('prepare', '게임 및 설치 조건 확인 중', 0, str(appid))
        recipe = manager.recipes.get(slug)
        game = selected_game(manager, appid, slug)
        if not recipe or not game or game.get('mod_slug') != slug:
            raise ValueError('선택한 게임과 모드가 일치하지 않습니다.')
        if ((expected_build is not None and game['build'] != expected_build)
                or (expected_path is not None and game['path'] != expected_path)):
            raise ValueError('작업 중 게임 빌드 또는 설치 위치가 변경되었습니다. 목록을 새로고침하세요.')
        if not game.get('can_install'):
            raise ValueError(game.get('blocked_reason') or game['support_reason'])
        current = next(i for i in manager.catalog()['items'] if i['slug']==slug)
        if not current['supported']:
            raise ValueError('배포 파일과 검증된 설치 규칙이 일치하지 않습니다. 배포 목록을 새로고침하세요.')
        mismatch=bool(recipe.get('builds') and game.get('source')!='shortcut' and game['build'] not in recipe['builds'])
        if mismatch and allow_build_mismatch is not True:
            raise ValueError('설치된 게임 빌드가 다릅니다. 지원 빌드: ' + ', '.join(recipe['builds']))
        journal = manager.journal(appid)
        if journal.exists():
            raise ValueError('기존 백업이 있습니다. 먼저 원상 복구하세요.')
        if recipe.get('launch') and not isinstance(launch_before,str):
            raise ValueError('Steam 시작 옵션을 읽지 못했습니다. 게임을 수정하지 않았습니다.')
        root = Path(game['path'])
        roots = {'game':root}
        if recipe.get('prefix_copies'):
            roots['prefix'] = prefix_root(manager,game)
        check_install(manager, game, slug, roots, recipe)
        if not manager.extractor():
            raise ValueError('RAR 압축 해제 도구를 찾을 수 없습니다.')
        assets = [recipe] + recipe.get('extras',[])
        plans = prepare_plans(assets, roots)
        check_opti_files(root, plans)
        work = manager.runtime/'work'
        if work.exists():
            if work.is_symlink():
                raise ValueError('작업 폴더가 심볼릭 링크입니다.')
            shutil.rmtree(work)
        work.mkdir()
        total_download = sum(a.get('size',0) for a in assets)
        unpacked = sum(a.get('unpacked_size',a.get('size',0)*4) for a in assets)
        required = manager.downloads.required_space(assets) + unpacked
        if not manager.downloads.reserve_space(required):
            raise ValueError('모드 다운로드와 압축 해제를 위한 공간이 부족합니다.')
        downloaded = 0
        for n,asset in enumerate(assets):
            start=2+63*downloaded/max(total_download,1)
            downloaded += asset.get('size',0)
            manager.download_window=(start,2+63*downloaded/max(total_download,1))
            suffix = Path(urlsplit(asset['url']).path).suffix.lower()
            archive = work / f"payload-{n}{suffix if suffix in {'.rar', '.zip', '.7z'} else '.rar'}"
            manager.download(asset, archive)
            archives.append(archive)
        manager.downloads.finish_downloads()
        extracted = []
        for n,asset in enumerate(assets):
            dest=work/f'extracted-{n}';dest.mkdir()
            manager.extraction_files=[asset['payload']+'/'+p for p in asset['files']]
            manager.extract_percent=68+7*n/len(assets)
            manager.extract(archives[n], dest)
            extracted.append(validate_files(dest,asset))
        manager.update('verify','설치 파일 검사 중',76)
        check_install(manager, game, slug, roots, recipe)
        if file_identity(journal):
            raise ValueError('기존 백업이 있습니다. 먼저 원상 복구하세요.')
        entries=[]; created_dirs=set()
        for plan in plans.values():
            if plan['source'] is not None:
                n, rel = plan['source']
                plan['source'] = extracted[n][rel]
            target=verify_target(roots, plan, plan['identity']); link=target.is_symlink()
            if target.exists() and not target.is_file() and not link:
                raise ValueError('대상 경로가 파일이 아닙니다: '+plan['path'])
            parent=target.parent
            while parent!=roots[plan['scope']] and not parent.exists():
                created_dirs.add((plan['scope'],parent.relative_to(roots[plan['scope']]).as_posix()))
                parent=parent.parent
            entries.append(dict(scope=plan['scope'],path=plan['path'],action=plan['action'],
                                existed=target.exists() or link,original_link=os.readlink(target) if link else None,
                                original=digest(target) if target.exists() and not link else None,
                                installed=digest(plan['source']) if plan['source'] else None,
                                mode=stat.S_IMODE(target.stat().st_mode) if target.exists() and not link else 0o644))
        backup_bytes=sum(p['target'].stat().st_size for p in plans.values()
                         if p['target'].exists() and not p['target'].is_symlink())
        write_bytes=sum(p['source'].stat().st_size for p in plans.values() if p['source'])
        if shutil.disk_usage(manager.settings).free < backup_bytes+64*1024**2:
            raise ValueError('원본 백업을 저장할 공간이 부족합니다.')
        if shutil.disk_usage(root).free < write_bytes+64*1024**2:
            raise ValueError('게임 폴더에 모드를 저장할 공간이 부족합니다.')
        reservations={}
        for directory,amount in [(manager.settings,backup_bytes)] + [
                (roots[scope],sum(p['source'].stat().st_size for p in plans.values() if p['source'] and p['scope']==scope))
                for scope in roots]:
            device=directory.stat().st_dev
            previous=reservations.get(device,(directory,0))
            reservations[device]=(directory,previous[1]+amount)
        shared_bytes = reservations.get(manager.runtime.stat().st_dev, (None, 0))[1]
        if not manager.downloads.reserve_space(shared_bytes) or any(
                shutil.disk_usage(directory).free < amount + 64*1024**2 for directory,amount in reservations.values()):
            raise ValueError('같은 저장 장치에 모드와 원본 백업을 함께 저장할 공간이 부족합니다.')
        state=dict(format=2,slug=slug,mod_version=recipe.get('version'),appid=str(appid),
                   root=str(root),roots={k:str(v) for k,v in roots.items()},
                   build=game['build'],phase='applying',entries=entries,transaction_id=uuid.uuid4().hex,
                   shortcut_root=game.get('shortcut_root'),
                   build_mismatch_confirmed=mismatch and allow_build_mismatch is True,
                   created_dirs=[dict(scope=s,path=p) for s,p in sorted(created_dirs,key=lambda x:len(x[1]),reverse=True)])
        if recipe.get('launch'):
            state.update(launch_owner=owner, launch_spec=recipe['launch'], launch_before=launch_before,launch_after=merge_launch(launch_before,recipe['launch']))
        manager.stopped(appid,root)
        manager.update('backup','원본 파일 백업 중',80);copied=0
        for entry in entries:
            if entry['existed'] and entry['original_link'] is None:
                b=backup_path(journal,entry,state);b.parent.mkdir(parents=True,exist_ok=True)
                target=plans[(entry['scope'],entry['path'])]['target']
                try:
                    if b.exists():
                        raise FileExistsError(b)
                    with staging_file(b, state) as tmp:
                        copied=manager.copy_progress(target,tmp,'backup','원본 백업 중 · '+target.name,80,90,copied,backup_bytes)
                        identity = file_identity(tmp)
                        if not identity or digest(tmp)!=entry['original']:
                            raise ValueError('원본 백업 검증 실패: '+entry['path'])
                        publish_new(tmp, b)
                except FileExistsError:
                    raise ValueError('기존 파일이나 링크를 보호하기 위해 변경하지 않습니다.')
                published = file_identity(b)
                if not published or published[:4] != identity[:4]:
                    raise ValueError('원본 백업 검증 실패: '+entry['path'])
                entry['backup_identity'] = list(published)
                backups_started.append(entry)
        for plan in plans.values():
            verify_target(roots, plan, plan['identity'])
        check_install(manager, game, slug, roots, recipe)
        # An independent OptiScaler install can finish during download or backup.
        check_opti_files(root, plans)
        def verify_backup(backup):
            if 'backup_identity' in backup and list(file_identity(backup_path(journal, backup, state)) or ()) != backup['backup_identity']:
                raise ValueError('원본 백업 검증 실패: '+backup['path'])
        for backup in backups_started:
            verify_backup(backup)
        journal.parent.mkdir(parents=True, exist_ok=True)
        with staging_file(journal, state) as tmp:
            tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf8')
            staged_id = file_identity(tmp)
            try:
                publish_new(tmp, journal)
            except FileExistsError:
                raise ValueError('기존 백업이 있습니다. 먼저 원상 복구하세요.')
        journal_id = file_identity(journal)
        # Creating and unlinking a hard link changes ctime on SteamOS.
        if not staged_id or not journal_id or journal_id[:4] != staged_id[:4]:
            raise ValueError("백업 내용이 변경되었습니다. 새로고침 후 다시 확인하세요.")
        wrote_journal=True
        # Always recheck the first commit, then throttle full Steam scans.
        checked = float('-inf')
        manager.update('apply','게임 폴더에 복사 중',90);copied=0
        for entry in entries:
            plan=plans[(entry['scope'],entry['path'])]
            target=verify_target(roots, entry, plan['identity'])
            if plan['action']=='remove':
                if time.monotonic() - checked >= 1:
                    check_install(manager, game, slug, roots, recipe)
                    checked = time.monotonic()
                manager.update('apply','원본 파일 제외 중 · '+target.name)
                verify_backup(entry)
                check_journal(journal, journal_id)
                verify_target(roots, entry, plan['identity']).unlink()
                committed += 1
                continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with staging_file(target, state) as tmp:
                copied=manager.copy_progress(plan['source'],tmp,'apply','복사 중 · '+target.name,90,98,copied,write_bytes)
                if digest(tmp) != entry['installed']:
                    raise ValueError('작업 중 대상 파일이 변경되었습니다: ' + entry['path'])
                if time.monotonic() - checked >= 1:
                    check_install(manager, game, slug, roots, recipe)
                    checked = time.monotonic()
                verify_backup(entry)
                check_journal(journal, journal_id)
                verify_target(roots, entry, plan['identity'])
                os.chmod(tmp,entry['mode']);os.replace(tmp,target)
                committed += 1
        check_journal(journal, journal_id)
        if state.get('launch_spec'):
            wait_for_launch(journal, state, 'install_launch_pending')
            manager.update('launch','Steam 시작 옵션 적용 중',99)
            return {'ok':True,'launch_pending':True}
        state['phase']='installed';save(journal,state)
        manager.update('done','모드 적용 완료',100)
        return {'ok':True}
    except Exception as exc:
        rollback=''
        if wrote_journal and journal and journal.exists():
            try:
                check_journal(journal, journal_id)
                # The remaining targets may belong to another installer. Keep
                # this boundary if the automatic recovery itself is interrupted.
                state.update(phase='restoring', rollback_count=committed)
                save(journal, state)
                restore(manager,str(appid), rollback=True)
                rollback=' 원본으로 복구했습니다.'
            except Exception as recover:
                rollback=' 복구가 필요합니다: '+str(recover)
        # The work directory is disposable. Keep verified archives available
        # for a retry after extraction, backup, or later asset failures.
        for archive, asset in zip(archives, assets):
            key = asset.get("sha256", "")
            if not re.fullmatch("[a-f0-9]{64}", key):
                continue
            with suppress(OSError):
                ready = manager.runtime / (key + ".ready")
                if (not ready.exists() and not archive.is_symlink() and archive.is_file()
                        and archive.stat().st_nlink == 1 and digest(archive) == key):
                    archive.replace(ready)
        if isinstance(exc, Cancelled) and not wrote_journal:
            manager.update('cancelled', str(exc), 0)
        else:
            manager.update('error',str(exc)+rollback)
        return {'ok':False,'error':str(exc)+rollback}
    finally:
        if backups_started and not wrote_journal and not journal.exists():
            cleanup_backups(journal, backups_started, state)
        if work is not None and work.exists() and not work.is_symlink() and work.resolve().is_relative_to(manager.runtime.resolve()):
            try:
                shutil.rmtree(work)
            except OSError:
                pass  # A later installation retries cleanup; recovery data is stored separately.


def check_restore(manager, appid, state, roots):
    game=manager.game(appid)
    if (not game or str(state['appid']) != str(appid) or not roots['game'].is_dir()
            or Path(game['path']).resolve() != Path(state['root']).resolve()
            or roots['game'].resolve() != Path(state['root']).resolve()
            or state.get('shortcut_root') and state['shortcut_root'] != game.get('shortcut_root')):
        raise ValueError('게임 설치 위치가 변경되었습니다. 백업을 보존했습니다.')
    if 'prefix' in roots and prefix_root(manager,game)!=roots['prefix']:
        raise ValueError('Proton 프리픽스 위치가 변경되었습니다. 백업을 보존했습니다.')
    manager.stopped(appid,roots['game'])
    return game.get('build')


def restore(manager,appid,rollback=False,owner=None,revision=None):
    manager.update('restore_check','복구 파일 검사 중',0,str(appid))
    journal=manager.journal(appid)
    if not journal.exists():
        raise ValueError('복구할 백업이 없습니다.')
    journal_id = file_identity(journal)
    state=json.loads(journal.read_text(encoding='utf8'))
    if not rollback:
        if state.get("launch_owner") is not None and state["launch_owner"] != owner:
            raise ValueError("이클립스를 설치한 Steam 계정에서 복구하세요.")
        if revision is not None and hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest() != revision:
            raise ValueError("백업 내용이 변경되었습니다. 새로고침 후 다시 확인하세요.")
    if not rollback and state.get("phase") == "restore_launch_pending":
        manager.update("launch", "Steam 시작 옵션 원상 복구 중", 99, str(appid))
        return {"ok": True, "launch_pending": True}
    roots={k:Path(v) for k,v in state.get('roots',{'game':state['root']}).items()}
    if set(roots) - {'game', 'prefix'}:
        raise ValueError('지원하지 않는 백업 경로입니다.')
    build = check_restore(manager, appid, state, roots)
    build_changed = bool(state.get('build') and state['build'] != build)
    plan = []
    temps = set()
    entries = state['entries']
    if 'rollback_count' in state:
        count = state['rollback_count']
        if type(count) is not int or not 0 <= count <= len(entries) or state.get('phase') != 'restoring':
            raise ValueError('자동 복구 기록을 확인하세요. 백업을 보존했습니다.')
        entries = entries[:count]
        rollback = True
    elif state.get('phase') == 'applying':
        # An abrupt shutdown left no commit boundary and never queued a Steam write.
        # Inspect the full plan and preserve the file-only rollback across retries.
        state['rollback_count'] = len(entries)
        rollback = True
    for entry in entries:
        target=target_path(roots[entry.get('scope','game')],entry['path'],entry.get('scope','game'))
        identity = file_identity(target)
        if state.get('transaction_id'):
            temps.add(temp_path(target, state))
        if target.is_symlink():
            if os.readlink(target)!=entry.get('original_link'):
                raise ValueError('다른 프로그램이 변경한 심볼릭 링크입니다: '+entry['path'])
            continue
        current = digest(target) if identity else None
        if identity and current not in (entry['installed'],entry['original']):
            raise ValueError('게임 업데이트 또는 다른 모드가 변경한 파일입니다: '+entry['path'])
        if rollback and 'backup_identity' in entry and current == entry['original']:
            continue  # This original is still intact. Cleanup respects the published backup identity.
        if entry['existed'] and not entry.get('original_link'):
            backup = backup_path(journal, entry, state)
            entry['backup_identity'] = list(file_identity(backup) or ())
            if digest(backup) != entry['original']:
                raise ValueError('백업 파일 검증 실패: '+entry['path'])
        if not entry.get('original_link') and current == entry['original']:
            continue
        # Across updates we may remove our own unchanged additions, but never
        # insert old binaries, textures or prefix files into another build.
        if build_changed and entry['existed']:
            raise ValueError('게임 빌드가 변경되어 이전 파일을 복원할 수 없습니다. 백업을 보존했습니다. Steam에서 게임 파일 무결성을 확인하세요.')
        plan.append((entry, identity))

    def confirm_restore():
        if check_restore(manager, appid, state, roots) != build:
            raise ValueError('복구 중 게임 빌드가 변경되었습니다. 백업을 보존했습니다.')

    confirm_restore()
    manager.update('restore','원본 복구 중',15)
    state.setdefault('transaction_id', uuid.uuid4().hex)
    check_journal(journal, journal_id)
    state['phase']='restoring';save(journal,state)
    journal_id = file_identity(journal)
    for tmp in temps:
        tmp.unlink(missing_ok=True)
    total=sum(backup_path(journal,e,state).stat().st_size for e,_ in plan
              if e['existed'] and not e.get('original_link'));copied=0
    first_replace = True
    # The first change may be deleting a mod-only file before any restore copy.
    checked = float('-inf')
    for entry, identity in reversed(plan):
        if time.monotonic() - checked >= 1:
            confirm_restore()
            checked = time.monotonic()
        target = verify_target(roots, entry, identity)
        if entry['existed']:
            target.parent.mkdir(parents=True,exist_ok=True)
            with staging_file(target, state, entry.get('original_link')) as tmp:
                if not entry.get('original_link'):
                    copied=manager.copy_progress(backup_path(journal,entry,state),tmp,'restore',
                                                 '원본 복사 중 · '+target.name,15,98,copied,total)
                    if digest(tmp) != entry['original']:
                        raise ValueError('원본 복구 파일 검증 실패: ' + entry['path'])
                if first_replace or time.monotonic() - checked >= 1:
                    confirm_restore()
                    checked = time.monotonic()
                    first_replace = False
                check_journal(journal, journal_id)
                verify_target(roots, entry, identity)
                os.replace(tmp,target)
        else:
            check_journal(journal, journal_id)
            target.unlink(missing_ok=True)
    for directory in state.get('created_dirs',[]):
        scope=directory.get('scope','game') if isinstance(directory,dict) else 'game'
        rel=directory['path'] if isinstance(directory,dict) else directory
        folder=inside(roots[scope],rel)
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    if not rollback and (state.get('launch_spec') or state.get('launch_before')!=state.get('launch_after')):
        check_journal(journal, journal_id)
        wait_for_launch(journal, state, 'restore_launch_pending')
        manager.update('launch','Steam 시작 옵션 원상 복구 중',99)
        return {'ok':True,'launch_pending':True}
    # A replaced original still needs its backup. Never overwrite a file
    # another program changed before our own replacement could commit.
    for entry in state['entries'][len(entries):]:
        if entry['existed'] and not entry.get('original_link'):
            target = target_path(roots[entry['scope']], entry['path'], entry['scope'])
            if target.is_symlink() or not target.is_file() or digest(target) != entry['original']:
                raise ValueError('작업 중 원본이 변경되어 백업을 보존했습니다: ' + entry['path'])
    check_journal(journal, journal_id)
    complete_restore(journal, state)
    manager.update('done','원상 복구 완료',100)
    return {'ok':True}


def task_identity(state):
    # Legacy journals have no UUID. A stable ID keeps their acknowledgement
    # tied to the original operation without writing during a read-only RPC.
    return state.get('task_id') or hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


def pending_launch(manager, appid=None):
    paths=[manager.journal(appid)] if appid is not None else sorted((manager.settings/'backups').glob('*/journal.json'))
    for path in paths:
        if not path.exists():
            continue
        try:
            state=json.loads(path.read_text(encoding='utf8'))
            phase=state.get('phase')
            if phase in ('install_launch_pending','restore_launch_pending'):
                if str(state['appid']) != path.parent.name:
                    raise ValueError('시작 옵션 기록의 게임 ID가 다릅니다.')
                if phase == 'install_launch_pending' and (
                        state.get('slug') in BLOCKED_SLUGS or str(state['appid']) == BLOCKED_APPID):
                    continue  # A suspended install must not hide other pending restorations.
                return dict(appid=str(state['appid']),slug=state.get('slug'),options=state['launch_after'] if phase=='install_launch_pending' else state['launch_before'],
                            shortcut=bool(state.get('shortcut_root')), owner=state.get('launch_owner'),
                            spec=state.get('launch_spec'),allowed=[state['launch_before'],state['launch_after']],phase=phase,task_id=task_identity(state))
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            if appid is not None:
                raise
    return None


def finish_launch(manager,appid,task_id=None,phase=None):
    path=manager.journal(appid);state=json.loads(path.read_text(encoding='utf8'))
    if ((task_id is not None or phase is not None)
            and (task_id != task_identity(state) or phase != state['phase'])):
        raise ValueError('시작 옵션 작업이 변경되었습니다. 현재 작업을 다시 확인하세요.')
    if state['phase']=='install_launch_pending':
        state['phase']='installed';save(path,state);message='모드 및 시작 옵션 적용 완료'
    elif state['phase']=='restore_launch_pending':
        complete_restore(path, state)
        message='파일 및 시작 옵션 원상 복구 완료'
    else:
        raise ValueError('진행 중인 시작 옵션 작업이 없습니다.')
    manager.update('done',message,100,str(appid))
    return {'ok':True}
