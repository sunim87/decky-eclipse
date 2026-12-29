import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from steamdata import launch_options, shortcuts


class LaunchAccountTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.config = self.home/'.local/share/Steam/userdata/12/config/localconfig.vdf'
        self.config.parent.mkdir(parents=True)
        self.data = '"UserLocalConfigStore" { "Software" { "Valve" { "Steam" { "apps" { "123" { "LaunchOptions" "OPT %command%" } } } } } }'
        self.config.write_text(self.data, encoding='utf8')

    def test_account_selection_requires_specific_active_user(self):
        other = self.config.parents[2]/'99/config/localconfig.vdf'
        other.parent.mkdir(parents=True)
        other.write_text(self.data.replace('"123"', '"456"'), encoding='utf8')
        self.assertEqual(launch_options(self.home,'123','12'), 'OPT %command%')
        for account in ['99', '0', None, '../12', '4294967296']:
            self.assertIsNone(launch_options(self.home,'123',account))

    def test_vdf_comments_do_not_hide_options_or_modify_quoted_urls(self):
        option = 'OPT %command% https://example.invalid/path'
        data = self.data.replace('OPT %command%', option).replace('"LaunchOptions"', '"LaunchOptions" // comment\n')
        self.config.write_text('// header\n' + data + '\n// footer', encoding='utf8')
        self.assertEqual(launch_options(self.home, '123', '12'), option)

    def test_broken_shortcut_does_not_hide_a_second_games_options(self):
        self.config.with_name('shortcuts.vdf').touch()
        shortcuts = {'0': {'exe': 5}, '1': {'appid': 4000000000, 'appname': 'Test', 'exe': '"'+str(self.home/'game.exe')+'"',
                                            'launchoptions': 'ENV=1 %command%'}}
        with patch('steamdata.binary_vdf', return_value={'shortcuts': shortcuts}):
            self.assertEqual(launch_options(self.home, '4000000000', '12'), 'ENV=1 %command%')

    def test_disappearing_other_account_does_not_hide_installed_shortcuts(self):
        valid = self.config.with_name('shortcuts.vdf')
        valid.touch()
        other = self.config.parents[2]/'99/config/shortcuts.vdf'
        game = {'appid': 4000000000, 'appname': 'Example', 'exe': '"'+str(self.home/'game.exe')+'"'}
        with patch.object(Path, 'glob', return_value=[valid, other]), patch('steamdata.binary_vdf',
                return_value={'shortcuts': {'0': game}}):
            self.assertEqual([g['appid'] for g in shortcuts(self.home)], ['4000000000'])

    def test_failed_read_and_incomplete_parse_do_not_imply_empty_options(self):
        with patch.object(Path,'read_text',side_effect=OSError):
            self.assertIsNone(launch_options(self.home,'123','12'))
        self.config.write_text(self.data[:-2], encoding='utf8')
        self.assertIsNone(launch_options(self.home,'123','12'))
        self.config.write_text(self.data.replace('OPT %command%', ''), encoding='utf8')
        self.assertEqual(launch_options(self.home,'123','12'), '')

    def test_unquoted_shortcut_with_spaces_uses_game_folder(self):
        self.config.with_name('shortcuts.vdf').touch()
        exe = self.home / 'Game Name' / 'Game.exe'
        exe.parent.mkdir()
        exe.touch()
        item = {'appid': 42, 'appname': 'Game', 'exe': str(exe), 'startdir': str(self.home)}
        with patch('steamdata.binary_vdf', return_value={'shortcuts': {'0': item}}):
            self.assertEqual(shortcuts(self.home)[0]['path'], str(exe.parent.resolve()))

    def test_shortcut_rejects_invalid_ids_and_accounts(self):
        self.config.with_name('shortcuts.vdf').touch()
        item = {'appname': 'Game', 'exe': '"' + str(self.home/'game.exe') + '"'}
        rows = {str(i): dict(item, appid=i) for i in (4294967296, '../42', 42)}
        with patch('steamdata.binary_vdf', return_value={'shortcuts': rows}):
            self.assertEqual([game['appid'] for game in shortcuts(self.home)], ['42'])
            self.assertEqual(shortcuts(self.home, '../userdata/12'), [])

    def test_trailing_unterminated_option_does_not_reuse_old_value(self):
        self.config.write_text(self.data + '\n"broken', encoding='utf8')
        self.assertIsNone(launch_options(self.home, '123', '12'))
