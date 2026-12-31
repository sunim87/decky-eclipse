import json
from pathlib import Path
import re
import unittest
from eclipse import BLOCKED_SLUGS, EclipseManager, match_mod, validate_recipes


class CatalogCoverageTests(unittest.TestCase):
    def test_reviewed_other_mods_and_cyberpunk_port_selection(self):
        root = Path(__file__).parents[1]
        manager = EclipseManager(root, root/'tests', root/'tests', root)
        items = manager.catalog()['items']
        cyberpunk = match_mod({'appid': '1091500', 'name': 'Cyberpunk 2077', 'build': '27201887'}, items)
        self.assertEqual(cyberpunk['slug'], 'cyberpunk-2077-2')
        self.assertTrue(cyberpunk['supported'])
        self.assertIn('27201887', cyberpunk['builds'])
        self.assertEqual(manager.recipes['cyberpunk-2077-2']['remove'],
                         [{'path': 'archive/pc/mod/weather.archive'}])
        zero = match_mod({'appid': '2075800', 'build': '26445778', 'name': 'STAR WARS Zero Company'}, items)
        self.assertEqual(zero['slug'], 'star-wars-zero-company')
        self.assertTrue(zero['supported'])
        witcher = match_mod({'appid': '292030', 'name': 'The Witcher 3'}, items)
        self.assertTrue(witcher['supported'])

    def test_borderlands_4_installs_only_the_graphics_pak(self):
        root = Path(__file__).parents[1]
        rule = json.loads((root / 'recipes.json').read_text(encoding='utf8'))['borderlands-4']
        self.assertEqual(rule['appid'], '1285190')
        self.assertEqual(rule['builds'], ['26007962'])
        self.assertEqual(rule['payload'], 'Borderlands 4')
        self.assertEqual(rule['anchor_dirs'], ['OakGame/Content/Paks'])
        self.assertEqual(rule['files'], ['OakGame/Content/Paks/pakchunk0-Windows_24_P.pak'])
        for key in ('launch', 'extras', 'remove'):
            self.assertNotIn(key, rule)

    def test_all_releases_have_pinned_installation_recipes(self):
        root=Path(__file__).parents[1]
        catalog=json.loads((root/'catalog.json').read_text(encoding='utf8'))
        recipes=json.loads((root/'recipes.json').read_text(encoding='utf8'))
        downloadable = [i for i in catalog if i.get('modFileUrl') and i['slug'] not in BLOCKED_SLUGS]
        pending = [i for i in catalog if not i.get('modFileUrl') or i['slug'] in BLOCKED_SLUGS]
        self.assertEqual(len({item['slug'] for item in catalog}), len(catalog))
        self.assertEqual({item['slug'] for item in downloadable}, set(recipes))
        manager = EclipseManager(root, root/'tests', root/'tests', root)
        status = {item['slug']: item['supported'] for item in manager.catalog()['items']}
        for item in pending:
            self.assertNotIn(item['slug'], recipes)
            self.assertFalse(status[item['slug']])
        validate_recipes(recipes)
        for item in downloadable:
            recipe=recipes[item['slug']]
            self.assertEqual(recipe['url'],item['modFileUrl'])
            self.assertTrue(recipe['files'])
            self.assertEqual(len(recipe['files']),len(set(recipe['files'])))
            self.assertTrue(status[item['slug']], item['slug'])
            self.assertTrue(recipe.get('anchors') or recipe.get('anchor_dirs'),item['slug'])
            for asset in [recipe]+recipe.get('extras',[]):
                self.assertRegex(asset['sha256'],r'^[a-f0-9]{64}$')
                self.assertGreater(asset['size'],0)
                self.assertGreater(asset['unpacked_size'],0)
                self.assertTrue(asset['url'].startswith('https://file.steamdeckbase.org/'))
                for rel in asset['files']:
                    self.assertFalse(rel.startswith('/') or '..' in Path(rel).parts)
        self.assertTrue(recipes)
        for slug, rule in recipes.items():
            if not rule['appid']:
                continue
            for build in rule['builds']:
                selected=match_mod(dict(appid=rule['appid'],name='',source='steam',build=build),manager.catalog()['items'])
                self.assertIsNotNone(selected,slug)
                self.assertEqual(selected['slug'],slug)
        self.assertIn('extras',recipes['starfield'])
        self.assertGreater(recipes['starfield']['extras'][0]['size'],8_000_000_000)
        self.assertNotIn('need-for-speed-heat', recipes)
        self.assertIn('launch',recipes['death-stranding-2-on-the-beach'])
        self.assertIn('remove',recipes['hogwarts-legacy'])

    def test_sweep_rejects_unusable_refresh_before_replacing_good_cache(self):
        rules = json.loads((Path(__file__).parents[1]/'recipes.json').read_text(encoding='utf8'))
        base = rules["borderlands-4"]
        for patch in ({"appid":"0"}, {"appid":"0123"}, {"appid":"4294967296"},
                      {"builds":["0"]}, {"builds":["001"]},
                      {"launch":{"env":{"SteamDeck":"1"}}},
                      {"launch":{"env":{"WINEDLLOVERRIDES":"dxgi"}}},
                      {"anchor_dirs":[]}, {"extras":[base.copy()]},
                      {"extras":[dict(base, sha256='a'*64, files=[base['files'][0].upper()])]}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                validate_recipes({"borderlands-4":dict(base,**patch)})
