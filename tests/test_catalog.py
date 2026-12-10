import json
from pathlib import Path
import re
import unittest
from eclipse import EclipseManager, match_mod


class CatalogCoverageTests(unittest.TestCase):
    def test_reviewed_other_mods_and_cyberpunk_port_selection(self):
        root = Path(__file__).parents[1]
        manager = EclipseManager(root, root/'tests', root/'tests', root)
        items = manager.catalog()['items']
        cyberpunk = match_mod({'appid': '1091500', 'name': 'Cyberpunk 2077', 'build': '26161058'}, items)
        self.assertEqual(cyberpunk['slug'], 'cyberpunk-2077-2')
        self.assertTrue(cyberpunk['supported'])
        witcher = match_mod({'appid': '292030', 'name': 'The Witcher 3'}, items)
        self.assertTrue(witcher['supported'])

    def test_all_releases_have_pinned_installation_recipes(self):
        root=Path(__file__).parents[1]
        catalog=json.loads((root/'catalog.json').read_text(encoding='utf8'))
        recipes=json.loads((root/'recipes.json').read_text(encoding='utf8'))
        downloadable = [item for item in catalog if item.get('modFileUrl')]
        pending = [item for item in catalog if not item.get('modFileUrl')]
        self.assertEqual(len({item['slug'] for item in catalog}), len(catalog))
        self.assertEqual({item['slug'] for item in downloadable}, set(recipes))
        manager = EclipseManager(root, root/'tests', root/'tests', root)
        status = {item['slug']: item['supported'] for item in manager.catalog()['items']}
        for item in pending:
            self.assertNotIn(item['slug'], recipes)
            self.assertFalse(status[item['slug']])
        appids=[]
        for item in downloadable:
            recipe=recipes[item['slug']]
            self.assertEqual(recipe['url'],item['modFileUrl'])
            self.assertTrue(recipe['files'])
            self.assertEqual(len(recipe['files']),len(set(recipe['files'])))
            if recipe['appid']:
                appids.append(recipe['appid'])
            for asset in [recipe]+recipe.get('extras',[]):
                self.assertRegex(asset['sha256'],r'^[a-f0-9]{64}$')
                self.assertGreater(asset['size'],0)
                self.assertGreater(asset['unpacked_size'],0)
                self.assertTrue(asset['url'].startswith('https://file.steamdeckbase.org/'))
                for rel in asset['files']:
                    self.assertFalse(rel.startswith('/') or '..' in Path(rel).parts)
        self.assertEqual(len(appids),60)
        self.assertEqual(len(set(appids)),58)
        self.assertIn('extras',recipes['starfield'])
        self.assertGreater(recipes['starfield']['extras'][0]['size'],8_000_000_000)
        self.assertIn('prefix_copies',recipes['need-for-speed-heat'])
        self.assertIn('launch',recipes['death-stranding-2-on-the-beach'])
        self.assertIn('remove',recipes['hogwarts-legacy'])
