import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import eclipse


ROOT = Path(__file__).resolve().parents[1]


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # Match steamdata.shortcuts(), including Windows runners with 8.3 TEMP aliases.
        self.base = Path(tmp.name).resolve()
        self.home = self.base / 'home'
        self.apps = self.home / '.local/share/Steam/steamapps'
        self.apps.mkdir(parents=True)
        self.settings = self.base / 'settings'
        self.manager = self.reopen()
        self.items = json.loads((ROOT/'catalog.json').read_bytes())

    def reopen(self):
        return eclipse.EclipseManager(ROOT, self.settings, self.base / 'runtime', self.home)

    def steam(self, appid, name, build='1'):
        root = self.apps / 'common' / name
        root.mkdir(parents=True)
        (self.apps / f'appmanifest_{appid}.acf').write_text(
            f'"appid" "{appid}" "name" "{name}" "installdir" "{name}" "buildid" "{build}"',
            encoding='utf8')
        return root

    def test_steam_id_must_match_and_shortcut_only_cannot_claim_steam_app(self):
        self.steam('99', 'Dying Light The Beast', '20432820')
        self.steam('98', 'Alan Wake 2')
        for game in self.manager.games():
            self.assertFalse(game['can_install'])
        self.assertIsNone(self.manager.game('99', 'dying-light-the-beast'))
        with patch.object(self.manager, 'download') as download:
            self.assertFalse(self.manager.apply('dying-light-the-beast', '99', None, True)['ok'])
            download.assert_not_called()

    def test_unavailable_download_is_pending_not_installable(self):
        self.steam('555', 'Dragon Age The Veilguard')
        # A future release may add a URL. Simulate the pre-release catalog here.
        item = dict(slug='dragon-age-the-veilguard', title='Dragon Age: The Veilguard', modFileUrl=None)
        with patch.object(self.manager, 'catalog', return_value={'items': [dict(item, supported=False)]}):
            game = self.manager.game('555')
        self.assertTrue(game['verification_pending'])
        self.assertFalse(game['can_install'])

    def test_malformed_library_item_journal_and_cache_are_isolated(self):
        self.steam('2358720', 'Game A', '21393610')
        self.steam('123', 'Game B')
        (self.apps/'appmanifest_456.acf').write_bytes(b'\xff')
        (self.apps/'appmanifest_789.acf').write_text(
            '"appid" "789" "installdir" "../bad" "name" "Broken" "buildid" "123"')
        bad = self.manager.journal('123')
        bad.parent.mkdir(parents=True)
        bad.write_bytes(b'{')
        with patch.object(eclipse, 'fetch_json', side_effect=[self.manager.recipes, self.items]):
            self.assertIsNone(self.manager.catalog(True)['error'])
        self.manager.catalog_cache.write_bytes(b'[{}]')
        manager = self.reopen()
        self.assertTrue(manager.catalog()['needs_refresh'])
        self.assertTrue(manager.game('2358720')['can_install'])
        self.assertTrue(manager.game('123')['blocked_reason'])
        self.assertEqual(len(manager.games()), 2)
        self.assertEqual(bad.read_bytes(), b'{')

    def test_split_and_truncated_nextjs_data(self):
        item = dict(id=1, slug='one', title='One', status='published', modFileUrl=None)
        text = '1:' + json.dumps([item, dict(item, id=2, slug='two', title='Two')])
        def push(s):
            return '<script>self.__next_f.push(' + json.dumps([1, s]) + ')</script>'
        cut = text.rindex('modFileUrl') + 4
        self.assertEqual(len(eclipse.parse_catalog(push(text[:cut]) + push(text[cut:]))), 2)
        with self.assertRaises(ValueError):
            eclipse.parse_catalog(push(text[:cut]))
        with self.assertRaises(ValueError):
            eclipse.parse_catalog(push(text) + '<script>self.__next_f.push(')

    def test_partial_first_refresh_survives_restart_and_retries(self):
        rules = dict(self.manager.recipes)
        removed = next(iter(rules))
        del rules[removed]
        with patch.object(eclipse, 'fetch_json', side_effect=[rules, OSError("offline")]):
            self.assertTrue(self.manager.catalog(True)["error"])
        restarted = self.reopen()
        self.assertNotIn(removed, restarted.recipes)
        self.assertTrue(restarted.catalog()["needs_refresh"])
        changed = [dict(self.items[0], title="New catalog")]
        with patch.object(eclipse, 'fetch_json', side_effect=[OSError("offline"), changed]):
            self.assertTrue(restarted.catalog(True)["error"])
        restarted = self.reopen()
        self.assertEqual(restarted.catalog()["items"][0]["title"], "New catalog")
        self.assertNotIn(removed, restarted.recipes)
        self.assertTrue(restarted.catalog()["needs_refresh"])

    def test_integrated_source_and_independent_cache(self):
        marker = self.settings/'refresh-version.json'
        eclipse.save(marker, "0.2.8")
        old = self.settings/'recipes-v1.json'
        eclipse.save(old, {"legacy": True})
        manager = self.reopen()
        self.assertTrue(manager.catalog()["needs_refresh"])
        with patch.object(eclipse, 'fetch_json', side_effect=[manager.recipes, self.items]) as fetch:
            self.assertIsNone(manager.catalog(True)["error"])
        self.assertEqual(fetch.call_args_list[0].args[0],
            "https://raw.githubusercontent.com/sunim87/decky-proton-fsr/main/eclipse_mod/recipes.json")
        self.assertEqual(fetch.call_args_list[1].args[0], "https://steamdeckbase.org/optimization")
        self.assertEqual(json.loads(old.read_bytes()), {"legacy": True})
        self.assertEqual(json.loads(marker.read_bytes()), "0.2.8")
        self.assertFalse(self.reopen().catalog()["needs_refresh"])

    def test_initial_refresh_keeps_local_holds_and_anchor_checks_on_old_feed(self):
        self.steam('1222680', 'Need For Speed Heat')
        self.steam('3008130', 'Dying Light The Beast', '20432820')
        self.assertTrue(self.manager.catalog()['needs_refresh'])
        stale = dict(self.manager.recipes)
        stale['dying-light-the-beast'] = dict(stale['dying-light-the-beast'], anchor_dirs=[], anchors=[])
        stale['need-for-speed-heat'] = dict(stale['dying-light-the-beast'], appid='1222680',
                                            sha256=eclipse.BLOCKED_HASH)
        with patch.object(eclipse, 'fetch_json', side_effect=[stale, self.items]):
            self.assertFalse(self.manager.catalog(True)['needs_refresh'])
        eclipse.save(self.manager.recipe_cache, stale)
        manager = self.reopen()
        self.assertFalse(manager.catalog()['needs_refresh'])
        self.assertNotIn('need-for-speed-heat', manager.recipes)
        self.assertTrue(manager.game('1222680')['blocked_reason'])
        with patch.object(manager, 'download') as download:
            self.assertFalse(manager.apply('need-for-speed-heat', '1222680', '', True)['ok'])
            self.assertFalse(manager.apply('dying-light-the-beast', '3008130')['ok'])
            download.assert_not_called()

    def test_steam_and_shortcut_variants_include_previous_release(self):
        self.steam('1091500', 'Cyberpunk 2077', '27201887')
        other = self.base / 'shortcut'
        other.mkdir()
        shortcut = dict(appid='4000000000', name='Cyberpunk 2077', source='shortcut', build='', path=str(other))
        with patch('steamdata.shortcuts', return_value=[shortcut]):
            for appid in ('1091500', '4000000000'):
                game = self.manager.game(appid)
                self.assertEqual(game['mod_slug'], 'cyberpunk-2077-2')
                self.assertEqual({v['mod_slug'] for v in game['variants']}, {'cyberpunk-2077', 'cyberpunk-2077-2'})
                self.assertTrue(self.manager.game(appid, 'cyberpunk-2077')['can_install'])
                self.assertIsNone(self.manager.game(appid, 'black-myth-wukong'))

    def test_unchanged_shortcut_restores_without_catalog_or_recipe(self):
        root = self.home / 'Games' / 'Silent Hill 2'
        recipe = self.manager.recipes['silent-hill-2']
        for sub in recipe['anchor_dirs']:
            (root / sub).mkdir(parents=True, exist_ok=True)
        exe = root / recipe['anchors'][0]
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_bytes(b'original')
        appid = '4000000000'
        shortcut = dict(appid=appid, name='Silent Hill 2', source='shortcut', build='', path=str(exe.parent))
        def extract(archive, dest):
            for rel in self.manager.extraction_files:
                path = dest / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'mod')
        self.manager.download = lambda asset, target: target.write_bytes(b'test')
        self.manager.extractor = lambda: 'fixture'
        self.manager.extract = extract
        with patch('steamdata.shortcuts', return_value=[shortcut]):
            self.assertEqual(Path(self.manager.game(appid)['path']), root)
            result = self.manager.apply('silent-hill-2', appid)
            self.assertTrue(result['ok'], result)
            self.manager.recipes.clear()
            with patch.object(self.manager, 'catalog', return_value={'items': []}):
                result = self.manager.restore(appid)
            self.assertTrue(result['ok'], result)
            self.assertEqual(exe.read_bytes(), b'original')
