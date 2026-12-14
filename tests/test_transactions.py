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

    def change_build(self):
        self.manifest.write_text(self.manifest.read_text(encoding='utf8').replace('456', '789'), encoding='utf8')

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

    def test_launch_duplicates_spacing_and_user_arguments(self):
        spec = {'env': {'SteamDeck': '0'}}
        self.assertEqual(operations.merge_launch('SteamDeck=1', spec), 'SteamDeck="0" %command%')
        self.assertEqual(operations.merge_launch('SteamDeck=1 SteamDeck=2 GAME=1 %command% -user', spec),
                         'SteamDeck="0" GAME=1 %command% -user')
        current = 'WINEDLLOVERRIDES="a=n" WINEDLLOVERRIDES="dxgi=n,b;version=b" %command%'
        spec = {'env': {'WINEDLLOVERRIDES': 'version=n,b'}}
        self.assertEqual(operations.merge_launch(current, spec), 'WINEDLLOVERRIDES="dxgi=n,b;version=n,b" %command%')
