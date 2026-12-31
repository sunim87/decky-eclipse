import json
import unittest
from unittest.mock import patch

import operations
import test_eclipse as fixtures


class TransactionTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.ManagerTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        self.root, self.manager = fixture.root, fixture.manager
        self.recipe = self.manager.recipes['test']
        self.exe = self.root / 'game.exe'
        self.manifest = self.root.parents[1] / 'appmanifest_123.acf'
        self.journal = self.manager.journal('123')
        self.backup = self.journal.parent / 'original/game/game.exe'

    def test_integrated_backup_blocks_only_same_game_and_never_moves_files(self):
        backups = self.manager.settings.parent / 'Decky Proton FSR/eclipse/backups'
        operations.save(backups / '456/journal.json', {})
        self.assertTrue(self.manager.game('123')['can_install'])
        other = backups / '123/journal.json'
        operations.save(other, {'unknown': True})
        game = self.manager.game('123')
        self.assertFalse(game['installed'])
        self.assertFalse(game['can_install'])
        self.assertIn('Decky Proton FSR', game['blocked_reason'])
        with patch.object(self.manager, 'download') as download:
            self.assertFalse(self.manager.downloads.start('test', '123')['ok'])
            self.assertFalse(self.manager.apply('test', '123')['ok'])
            download.assert_not_called()
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())
        self.assertEqual(json.loads(other.read_bytes()), {'unknown': True})

    def test_standalone_recovery_keeps_integrated_backup_intact(self):
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        other = self.manager.settings.parent / 'Decky Proton FSR/eclipse/backups/123/journal.json'
        operations.save(other, {'unknown': True})
        self.assertTrue(self.manager.game('123')['installed'])
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertEqual(json.loads(other.read_bytes()), {'unknown': True})
        self.assertFalse(self.manager.game('123')['can_install'])

    def test_failed_attempts_are_distinct_and_polling_does_not_change_the_event(self):
        for phase in ('error', 'cancelled'):
            self.manager.update(phase, 'same', 0, '123')
            first = self.manager.downloads.status()['failure_event']
            self.assertEqual(first, self.manager.status()['failure_event'])
            self.manager.update(phase, 'same', 0, '123')
            self.assertNotEqual(first, self.manager.downloads.status()['failure_event'])
            self.manager.update('prepare', 'retry', 0, '123')
            self.assertNotIn('failure_event', self.manager.status())

    def test_fix5_cancelled_foreground_has_no_error_or_rollback(self):
        from transfer import Cancelled
        with patch.object(self.manager, "download", side_effect=Cancelled("다운로드를 취소했습니다.")):
            result = self.manager.apply("test", "123")
        self.assertFalse(result["ok"])
        self.assertEqual(self.manager.status()["phase"], "cancelled")
        self.assertEqual(self.exe.read_bytes(), b"ORIGINAL")
        self.assertFalse(self.journal.exists())
        self.assertIsNone(self.manager.downloads.foreground)

    def test_opti_collision_checks_real_destination(self):
        (self.root / ".decky-optiscaler.json").write_text(json.dumps({"files":["bin/DXGI.dll"]}))
        plans={1:dict(scope="game",target=self.root / "bin/dxgi.dll")}
        with self.assertRaisesRegex(ValueError,"OptiScaler"):
            operations.check_opti_files(self.root,plans)
        plans[1]["target"]=self.root / "other/dxgi.dll"
        operations.check_opti_files(self.root,plans)

    def test_opti_manifest_added_during_download_blocks_commit(self):
        def download(recipe, target):
            target.write_bytes(b"archive")
            (self.root / ".decky-optiscaler.json").write_text(json.dumps({"files":["mods/new.pak"]}))
        self.manager.download = download
        result = self.manager.apply("test", "123")
        self.assertFalse(result["ok"])
        self.assertEqual(self.exe.read_bytes(), b"ORIGINAL")
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.backup.exists())

    def test_opti_record_with_missing_file_list_cannot_establish_ownership(self):
        manifest = self.root / ".decky-optiscaler.json"
        for invalid in ({}, {"files": "game.exe"}, {"files":[None]}, []):
            with self.subTest(invalid=invalid):
                manifest.write_text(json.dumps(invalid))
                with self.assertRaisesRegex(ValueError, "OptiScaler"):
                    operations.check_opti_files(self.root, {1:dict(scope="game",target=self.exe)})

    def test_ready_archive_not_counted_twice_in_free_space(self):
        from types import SimpleNamespace
        from eclipse import EclipseManager
        import hashlib
        m=self.manager
        data=b"verified"*4096
        self.recipe.update(size=len(data),unpacked_size=1024,sha256=hashlib.sha256(data).hexdigest())
        ready=m.runtime/(self.recipe["sha256"]+".ready")
        ready.write_bytes(data)
        m.download=EclipseManager.download.__get__(m)
        with patch.object(operations.shutil,"disk_usage",return_value=SimpleNamespace(free=64*1024**2+4096)), \
             patch("eclipse.open_url",side_effect=AssertionError("unexpected download")):
            result=m.apply("test","123")
            self.assertTrue(result["ok"],result)
            self.assertTrue(m.restore("123")["ok"])

    def test_failed_extraction_keeps_verified_archive_for_retry(self):
        import hashlib
        from eclipse import EclipseManager
        m = self.manager
        data = b"verified archive"
        recipe = m.recipes["test"]
        recipe.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
        ready = m.runtime / (recipe["sha256"] + ".ready")
        ready.write_bytes(data)
        m.download = EclipseManager.download.__get__(m)
        with patch.object(m, "extract", side_effect=OSError("disk full")):
            self.assertFalse(m.apply("test","123")["ok"])
        self.assertEqual(ready.read_bytes(),data)
        self.assertEqual(self.exe.read_bytes(),b"ORIGINAL")
        with patch("eclipse.open_url",side_effect=AssertionError("unexpected download")):
            self.assertTrue(m.apply("test","123")["ok"])
        self.assertFalse(ready.exists())
        self.assertTrue(m.restore("123")["ok"])
        self.assertEqual(self.exe.read_bytes(),b"ORIGINAL")

    def change_build(self):
        self.manifest.write_text(self.manifest.read_text(encoding='utf8').replace('456', '789'), encoding='utf8')

    def test_mismatch_confirmation_is_bound_to_the_displayed_build(self):
        self.recipe['builds'] = ['123']
        displayed = self.manager.games()[0]
        self.assertTrue(displayed['build_mismatch'])
        self.change_build()
        with patch.object(self.manager, 'download') as download:
            result = self.manager.apply('test', '123', allow_build_mismatch=True, expected_build=displayed['build'])
            self.assertFalse(result['ok'])
            download.assert_not_called()
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())
        self.assertTrue(self.manager.apply('test', '123', allow_build_mismatch=True, expected_build='789')['ok'])

    def test_same_build_moved_before_install_needs_new_selection(self):
        displayed = self.manager.games()[0]
        next_root = self.root.with_name('Other Game')
        next_root.mkdir()
        (next_root/'game.exe').write_bytes(b'OTHER')
        self.manifest.write_text(self.manifest.read_text().replace('Test Game', 'Other Game'))
        with patch.object(self.manager, 'download') as download:
            result = self.manager.apply('test', '123', expected_build=displayed['build'], expected_path=displayed['path'])
            self.assertFalse(result['ok'])
            download.assert_not_called()
        self.assertEqual((next_root/'game.exe').read_bytes(), b'OTHER')
        self.assertFalse(self.journal.exists())
        self.assertTrue(self.manager.apply('test', '123', expected_path=self.manager.games()[0]['path'])['ok'])

    def test_game_update_during_download_aborts_before_backup_even_with_confirmation(self):
        def update(asset, target):
            self.change_build()
            self.exe.write_bytes(b'UPDATE')
        self.manager.download = update
        result = self.manager.apply('test', '123', allow_build_mismatch=True)
        self.assertFalse(result['ok'])
        self.assertEqual(self.exe.read_bytes(), b'UPDATE')
        self.assertFalse(self.backup.exists())
        self.assertFalse(self.journal.exists())

    def test_journal_appearing_during_download_prevents_install(self):
        download = self.manager.download
        other = {'slug': 'test', 'root': str(self.root), 'phase': 'installed'}
        def changed(*args):
            download(*args)
            operations.save(self.journal, other)
        with patch.object(self.manager, 'download', side_effect=changed):
            self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(json.loads(self.journal.read_bytes()), other)
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.backup.exists())

    def test_competing_journal_at_publication_prevents_install(self):
        publish = operations.publish_new
        def race(src, dst):
            if dst == self.journal and before:
                operations.save(dst, {'external': True})
            publish(src, dst)
            if dst == self.journal and not before:
                operations.save(dst, {'external': True})
        for before in (True, False):
            with self.subTest(before=before), patch.object(operations, 'publish_new', side_effect=race):
                self.assertFalse(self.manager.apply('test', '123')['ok'])
                self.assertEqual(json.loads(self.journal.read_bytes()), {'external': True})
                self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
                self.assertEqual(self.backup.read_bytes(), b'ORIGINAL')
                self.journal.unlink()
                self.backup.unlink()

    def test_replaced_journal_survives_staged_install_and_restore(self):
        copy = self.manager.copy_progress
        def replace(src, dst, phase, *args):
            result = copy(src, dst, phase, *args)
            if phase == stage and src.name == 'game.exe':
                operations.save(self.journal, {'external': True})
            return result
        for stage in ('apply', 'restore'):
            with self.subTest(stage=stage), patch.object(self.manager, 'copy_progress', side_effect=replace):
                if stage == 'restore':
                    self.assertTrue(self.manager.apply('test', '123')['ok'])
                    result = self.manager.restore('123')
                else:
                    result = self.manager.apply('test', '123')
                self.assertFalse(result['ok'])
                self.assertEqual(json.loads(self.journal.read_bytes()), {'external': True})
                self.assertEqual(self.exe.read_bytes(), b'MODDED' if stage == 'restore' else b'ORIGINAL')
                self.assertEqual(self.backup.read_bytes(), b'ORIGINAL')
                self.journal.unlink()
                self.backup.unlink()

    def test_install_preserves_preexisting_backup_without_a_journal(self):
        self.backup.parent.mkdir(parents=True)
        self.backup.write_bytes(b'PREVIOUS BACKUP')
        result = self.manager.apply('test', '123')
        self.assertFalse(result['ok'])
        self.assertEqual(self.backup.read_bytes(), b'PREVIOUS BACKUP')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_backup_appearing_during_copy_survives_install_failure(self):
        copy = self.manager.copy_progress
        def change(src, dst, phase, *args):
            result = copy(src, dst, phase, *args)
            if phase == 'backup':
                self.backup.write_bytes(b'OTHER BACKUP')
            return result
        with patch.object(self.manager, 'copy_progress', side_effect=change):
            self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(self.backup.read_bytes(), b'OTHER BACKUP')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_changed_backup_before_commit_aborts_without_deleting_it(self):
        def change(appid, root):
            if self.backup.exists():
                self.backup.write_bytes(b'REPLACEMENT')
        self.manager.stopped = change
        self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(self.backup.read_bytes(), b'REPLACEMENT')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_backup_lost_during_mod_copy_keeps_original(self):
        copy = self.manager.copy_progress
        def change(src, dst, phase, *args):
            copied = copy(src, dst, phase, *args)
            if phase == 'apply':
                self.backup.unlink(missing_ok=True)
            return copied
        with patch.object(self.manager, 'copy_progress', side_effect=change):
            result = self.manager.apply('test', '123')
        self.assertFalse(result['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse((self.root/'mods/new.pak').exists())
        self.assertFalse(self.journal.exists())

    def test_changed_published_backup_prevents_removal(self):
        target = self.root/'old.pak'
        target.write_bytes(b'ORIGINAL')
        self.recipe['remove'] = [{'path': target.name}]
        backup = self.backup.with_name(target.name)
        update = self.manager.update
        def edit(phase, message, *args):
            if phase == 'apply' and message.endswith(target.name):
                backup.write_bytes(b'REPLACED BACKUP')
            update(phase, message, *args)
        with patch.object(self.manager, 'update', side_effect=edit):
            self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(target.read_bytes(), b'ORIGINAL')
        self.assertEqual(backup.read_bytes(), b'REPLACED BACKUP')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_existing_or_added_file_change_during_backup_cancels_install(self):
        copy = self.manager.copy_progress
        def change(src, dst, phase, *args):
            result = copy(src, dst, phase, *args)
            if phase == 'backup':
                (self.root/'mods').mkdir()
                (self.root/'mods/new.pak').write_bytes(b'USER MOD')
            return result
        self.manager.copy_progress = change
        self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual((self.root/'mods/new.pak').read_bytes(), b'USER MOD')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.backup.exists())

    def test_start_game_during_backup_aborts_commit(self):
        def running(appid, root):
            if self.backup.exists():
                raise ValueError('Game started')
        self.manager.stopped = running
        self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.backup.exists())

    def test_rollback_only_undoes_committed_files(self):
        # Another installer creates the next target during our staged copy.
        # Even if the bytes match ours, we never published that file.
        target = self.root / 'mods/new.pak'
        copy = self.manager.copy_progress
        def change(src, dst, phase, *args):
            result = copy(src, dst, phase, *args)
            if phase == 'apply' and src.name == 'new.pak':
                target.write_bytes(external)
            return result
        for external in (b'NEW', b'OTHER MOD'):
            with self.subTest(external=external), patch.object(self.manager, 'copy_progress', side_effect=change):
                result = self.manager.apply('test', '123')
                self.assertFalse(result['ok'])
                self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
                self.assertFalse(self.journal.exists())
                self.assertEqual(target.read_bytes(), external)
                target.unlink()

    def test_retry_interrupted_rollback_keeps_external_file_and_skips_launch_options(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        target = self.root / 'mods/new.pak'
        copy = self.manager.copy_progress
        def interrupt(src, dst, phase, *args):
            if phase == 'restore':
                raise OSError('disk full')
            result = copy(src, dst, phase, *args)
            if phase == 'apply' and src.name == 'new.pak':
                target.write_bytes(b'NEW')
            return result
        with patch.object(self.manager, 'copy_progress', side_effect=interrupt):
            self.assertFalse(self.manager.apply('test', '123', '', owner=15)['ok'])
        self.assertEqual(self.exe.read_bytes(), b'MODDED')
        self.assertEqual(self.backup.read_bytes(), b'ORIGINAL')
        self.assertTrue(self.journal.exists())
        self.assertFalse(self.manager.restore('123', owner=16)['ok'])
        self.assertTrue(self.manager.restore('123', owner=15)['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertEqual(target.read_bytes(), b'NEW')
        self.assertIsNone(self.manager.launch_task('123'))
        self.assertFalse(self.journal.exists())

    def test_interrupted_apply_never_queues_a_steam_write_on_restore_retry(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        with patch.object(operations, 'wait_for_launch', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.manager.apply('test', '123', 'OLD=1 %command%', owner=15)
        self.assertEqual(json.loads(self.journal.read_bytes())['phase'], 'applying')
        self.assertIsNone(self.manager.launch_task('123'))
        with patch.object(self.manager, 'copy_progress', side_effect=OSError('disk full')):
            self.assertFalse(self.manager.restore('123', owner=15)['ok'])
        self.assertEqual(self.manager.restore('123', owner=15), {'ok': True})
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertIsNone(self.manager.launch_task('123'))
        self.assertFalse(self.journal.exists())

    def test_final_journal_failure_undoes_committed_removal(self):
        target = self.root / 'old.pak'
        target.write_bytes(b'OLD')
        self.recipe['remove'] = [{'path': target.name}]
        save = operations.save
        def fail(path, state):
            if state.get('phase') == 'installed':
                self.assertFalse(target.exists())
                raise OSError('interrupted final write')
            save(path, state)
        with patch.object(operations, 'save', side_effect=fail):
            result = self.manager.apply('test', '123')
        self.assertIn('interrupted final write', result['error'])
        self.assertEqual(target.read_bytes(), b'OLD')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse((self.root / 'mods/new.pak').exists())
        self.assertFalse(self.journal.exists())

    def test_update_before_first_atomic_replace_is_detected(self):
        copy = self.manager.copy_progress
        def change(src, dst, phase, *args):
            copied = copy(src, dst, phase, *args)
            if phase == 'apply':
                self.change_build()
            return copied
        self.manager.copy_progress = change
        self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_damaged_install_copy_does_not_replace_game_file(self):
        copy = self.manager.copy_progress
        def corrupt(src, dst, phase, *args):
            result = copy(src, dst, phase, *args)
            if phase == 'apply':
                dst.write_bytes(b'BROKEN')
            return result
        with patch.object(self.manager, 'copy_progress', side_effect=corrupt):
            self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertFalse(self.journal.exists())

    def test_remove_preserves_file_changed_during_last_check(self):
        target = self.root/'old.pak'
        target.write_bytes(b'ORIGINAL')
        self.recipe['remove'] = [{'path': target.name}]
        update = self.manager.update
        def edit(phase, message, *args):
            if phase == 'apply' and message.endswith(target.name):
                target.write_bytes(b'MANUAL EDIT')
            update(phase, message, *args)
        with patch.object(self.manager, 'update', side_effect=edit):
            self.assertFalse(self.manager.apply('test', '123')['ok'])
        self.assertEqual(target.read_bytes(), b'MANUAL EDIT')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')
        self.assertEqual(self.backup.read_bytes(), b'ORIGINAL')
        self.assertTrue(self.journal.exists())
        self.assertFalse(self.manager.restore('123')['ok'])
        self.assertEqual(target.read_bytes(), b'MANUAL EDIT')
        target.write_bytes(b'ORIGINAL')
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertFalse(self.journal.exists())

    def test_game_start_during_restore_prevents_first_deletion(self):
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        update = self.manager.update
        running = False
        def started(phase, *args):
            nonlocal running
            running = running or phase == 'restore'
            update(phase, *args)
        def stopped(*args):
            if running:
                raise ValueError('game running')
        with patch.object(self.manager, 'update', side_effect=started), patch.object(self.manager, 'stopped', stopped):
            self.assertFalse(self.manager.restore('123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'MODDED')
        self.assertTrue((self.root/'mods/new.pak').exists())
        self.assertTrue(self.journal.exists())

    def test_faulty_restore_copy_keeps_backup_and_can_retry(self):
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        with patch.object(self.manager, 'copy_progress', return_value=8):
            self.assertFalse(self.manager.restore('123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'MODDED')
        self.assertEqual(self.backup.read_bytes(), b'ORIGINAL')
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')

    def test_changed_build_never_restores_old_exe_but_can_clean_unchanged_additions(self):
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        self.change_build()
        self.exe.unlink()
        self.assertFalse(self.manager.restore('123')['ok'])
        self.assertFalse(self.exe.exists())
        self.assertTrue(self.backup.exists())
        self.assertTrue((self.root/'mods/new.pak').exists())
        self.exe.write_bytes(b'ORIGINAL')
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertFalse((self.root/'mods/new.pak').exists())
        self.assertFalse(self.backup.exists())

    def test_stale_names_and_interrupted_copy(self):
        stale = self.root/'game.exe.decky-eclipse-tmp'
        other = self.root/'game.exe.decky-eclipse-restore'
        for path in (stale, other):
            path.write_bytes(b'Unrelated')
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        state = json.loads(self.journal.read_text(encoding='utf8'))
        interrupted = operations.temp_path(self.exe, state)
        interrupted.write_bytes(b'partial')
        def out_of_space(src, dst, *args):
            dst.write_bytes(b'partial')
            raise OSError('Out of space')
        with patch.object(self.manager, 'copy_progress', side_effect=out_of_space):
            self.assertFalse(self.manager.restore('123')['ok'])
        self.assertTrue(self.journal.exists())
        self.assertTrue(self.backup.exists())
        self.assertFalse(interrupted.exists())
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        self.assertTrue(self.manager.restore('123')['ok'])
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.backup.exists())
        for path in (stale, other):
            self.assertEqual(path.read_bytes(), b'Unrelated')

    def test_retry_restore_keeps_task_and_does_not_touch_files(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        self.assertTrue(self.manager.apply('test','123','')['launch_pending'])
        self.assertTrue(self.manager.restore('123')['launch_pending'])
        task = self.manager.launch_task('123')
        self.exe.write_bytes(b"game updated since restore")
        self.assertTrue(self.manager.restore('123')['launch_pending'])
        self.assertEqual(task, self.manager.launch_task('123'))
        self.assertEqual(self.exe.read_bytes(), b"game updated since restore")

    def test_restore_requires_matching_account_and_journal(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        self.assertTrue(self.manager.apply('test','123','',owner=15)['ok'])
        self.assertEqual(self.manager.launch_task('123')['owner'],15)
        current=self.exe.read_bytes()
        self.assertFalse(self.manager.restore('123', owner=16)['ok'])
        self.assertFalse(self.manager.restore('123', owner=15, revision="stale")['ok'])
        self.assertEqual(self.exe.read_bytes(),current)
        self.assertTrue(self.manager.restore('123', owner=15)['ok'])
        self.assertEqual(self.manager.launch_task('123')['owner'],15)

    def test_low_id_shortcut_identified_for_both_launch_phases(self):
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        state = dict(appid='123', shortcut_root=str(self.root), launch_before='', launch_after='test')
        for phase in ('install_launch_pending', 'restore_launch_pending'):
            operations.save(self.journal, dict(state, phase=phase))
            self.assertTrue(self.manager.launch_task('123')['shortcut'])

    def test_restore_ack_does_not_delete_replaced_backup(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        self.assertTrue(self.manager.apply('test', '123', '')['launch_pending'])
        self.assertTrue(self.manager.restore('123')['launch_pending'])
        task = self.manager.launch_task('123')
        self.backup.write_bytes(b'NEW BACKUP')
        self.manager.finish_launch('123', task['task_id'], task['phase'])
        self.assertEqual(self.backup.read_bytes(), b'NEW BACKUP')
        self.assertEqual(self.exe.read_bytes(), b'ORIGINAL')

    def test_late_install_ack_cannot_finish_restore(self):
        self.recipe['launch'] = {'env': {'SteamDeck': '0'}}
        self.assertTrue(self.manager.apply('test', '123', '')['launch_pending'])
        install = self.manager.launch_task('123')
        self.assertTrue(self.manager.restore('123')['launch_pending'])
        restore = self.manager.launch_task('123')
        self.assertNotEqual(install['task_id'], restore['task_id'])
        for stale in [(install['task_id'], install['phase']), (restore['task_id'], install['phase']),
                      (install['task_id'], restore['phase'])]:
            with self.assertRaises(ValueError):
                self.manager.finish_launch('123', *stale)
        self.assertTrue(self.backup.exists())
        self.manager.finish_launch('123', restore['task_id'], restore['phase'])
        self.assertFalse(self.backup.exists())
        self.assertFalse(self.journal.exists())

    def test_suspended_install_does_not_hide_another_pending_restore(self):
        suspended = {'appid': '1222680', 'slug': 'need-for-speed-heat',
                     'launch_before': '', 'launch_after': 'test', 'phase': 'install_launch_pending'}
        other = dict(suspended, appid='999', slug='test', phase='restore_launch_pending')
        for state in (suspended, other):
            path = self.manager.journal(state['appid'])
            path.parent.mkdir(parents=True)
            operations.save(path, state)
        self.assertIsNone(self.manager.launch_task('1222680'))
        self.assertEqual(self.manager.launch_task()['appid'], '999')
        suspended['phase'] = 'restore_launch_pending'
        operations.save(self.manager.journal('1222680'), suspended)
        self.assertEqual(self.manager.launch_task()['appid'], '1222680')

    def test_unrelated_pending_and_corrupt_record_do_not_block_install(self):
        for appid in ['001', '999']:
            path = self.manager.journal(appid)
            path.parent.mkdir(parents=True)
            path.write_text('bad' if appid == '001' else json.dumps({
                'appid': appid, 'launch_before': '', 'launch_after': 'test', 'phase': 'restore_launch_pending'
            }), encoding='utf8')
        task = self.manager.launch_task()
        self.assertEqual(task['appid'], '999')
        self.assertEqual(task['task_id'], self.manager.launch_task('999')['task_id'])
        self.assertTrue(self.manager.apply('test', '123')['ok'])
        self.assertTrue(self.manager.restore('123')['ok'])

    def test_launch_environment_never_rewrites_game_arguments(self):
        spec = {'env': {'SteamDeck': '0'}}
        for args in ('%command% --note "keep SteamDeck=1 here"', '--note "keep SteamDeck=1 here"'):
            with self.subTest(args=args):
                self.assertEqual(operations.merge_launch(args, spec),
                                 'SteamDeck="0" %command% --note "keep SteamDeck=1 here"')
        current = 'TITLE="keep SteamDeck=1 here" SteamDeck=1 %command%'
        self.assertEqual(operations.merge_launch(current, spec), 'TITLE="keep SteamDeck=1 here" SteamDeck="0" %command%')

    def test_launch_argument_must_match_a_complete_game_argument(self):
        spec = {'args': '-job_thread_count=7'}
        current = 'wrapper -job_thread_count=7 %command% -job_thread_count=70 --note "keep -job_thread_count=7 here"'
        expected = current + ' -job_thread_count=7'
        self.assertEqual(operations.merge_launch(current, spec), expected)
        self.assertEqual(operations.merge_launch(expected, spec), expected)

    def test_launch_override_updates_all_requested_groups(self):
        current = "WINEDLLOVERRIDES='dinput8=b;DXGI,winmm=b;version=b' %command%"
        spec = {'env': {'WINEDLLOVERRIDES': 'version=n,b;dxgi=n,b'}}
        self.assertEqual(operations.merge_launch(current, spec),
                         'WINEDLLOVERRIDES="dinput8=b;winmm=b;version=n,b;dxgi=n,b" %command%')

    def test_launch_duplicates_spacing_and_user_arguments(self):
        spec = {'env': {'SteamDeck': '0'}}
        self.assertEqual(operations.merge_launch('SteamDeck=1', spec), 'SteamDeck="0" %command%')
        self.assertEqual(operations.merge_launch('SteamDeck=1 SteamDeck=2 GAME=1 %command% -user', spec),
                         'SteamDeck="0" GAME=1 %command% -user')
        current = 'WINEDLLOVERRIDES="a=n" WINEDLLOVERRIDES="dxgi=n,b;version=b" %command%'
        spec = {'env': {'WINEDLLOVERRIDES': 'version=n,b'}}
        self.assertEqual(operations.merge_launch(current, spec), 'WINEDLLOVERRIDES="dxgi=n,b;version=n,b" %command%')

    def test_install_accounts_for_concurrent_download_before_extract_and_backup(self):
        from types import SimpleNamespace
        m = self.manager
        m.downloads.jobs["99"] = dict(appid="99", hashes={"other"}, finished=False, budget=1024)
        # At each step the foreground operation by itself fits, but including
        # the download would consume the safety margin on the same filesystem.
        for unpacked, available in [(100, 1100), (1, 1030)]:
            self.recipe.update(size=1, unpacked_size=unpacked)
            with self.subTest(unpacked=unpacked), patch("shutil.disk_usage", return_value=SimpleNamespace(free=64*1024**2+available)):
                result = m.apply("test", "123")
                self.assertFalse(result["ok"], result)
                self.assertIn("공간", result["error"])
                self.assertFalse(self.journal.exists())
                self.assertEqual(self.exe.read_bytes(), b"ORIGINAL")
                self.assertIsNone(m.downloads.foreground)

    def test_background_download_respects_install_space_until_release(self):
        from types import SimpleNamespace
        m = self.manager
        self.recipe.update(size=50, unpacked_size=500)
        m.recipes["extra"] = dict(size=400, sha256="a"*64, appid="99")
        attempts = []
        def start_background():
            with patch.object(m, "game", return_value={"mod_slug": "extra", "can_install": True}):
                attempts.append(m.downloads.start("extra","99"))
        def during_download(recipe, target):
            start_background()
            target.write_bytes(b"archive")
        m.download = during_download
        with patch("threading.Thread.start"), patch("shutil.disk_usage", return_value=SimpleNamespace(free=64*1024**2+1000)):
            installed = m.apply("test","123")
            self.assertTrue(installed["ok"], installed)
            self.assertFalse(attempts[0]["ok"])
            self.assertIn("공간", attempts[0]["error"])
            start_background()
            self.assertTrue(attempts[1]["ok"])
