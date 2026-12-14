import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from steamdata import launch_options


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

    def test_failed_read_and_incomplete_parse_do_not_imply_empty_options(self):
        with patch.object(Path,'read_text',side_effect=OSError):
            self.assertIsNone(launch_options(self.home,'123','12'))
        self.config.write_text(self.data[:-2], encoding='utf8')
        self.assertIsNone(launch_options(self.home,'123','12'))
        self.config.write_text(self.data.replace('OPT %command%', ''), encoding='utf8')
        self.assertEqual(launch_options(self.home,'123','12'), '')
