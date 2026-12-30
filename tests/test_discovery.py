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

    def test_fix4_running_signed_shortcut_blocks_changes(self):
        proc = self.base / "proc"
        pid = proc / "789"
        pid.mkdir(parents=True)
        (pid / "environ").write_bytes(b"SteamAppId=-123\0")
        (pid / "cmdline").write_bytes(b"wine")
        with patch.object(eclipse, "Path", return_value=proc):
            with self.assertRaisesRegex(ValueError, "게임을 완전히 종료"):
                self.manager.stopped(str(2**32-123),self.home)

    def test_running_wine_game_matches_directory_not_prefix(self):
        proc = self.base / "proc"
        pid = proc / "789"
        pid.mkdir(parents=True)
        (pid / "environ").write_bytes(b"")
        root = "/home/deck/steamapps/common/Example"
        with patch.object(eclipse, "Path", return_value=proc):
            (pid / "cmdline").write_bytes(b"wine\0/home/deck/steamapps/common/Example Demo/Game.exe\0")
            self.manager.stopped("123", root)
            for path in [root + "/Game.exe", "Z:" + root.replace("/", "\\") + "\\Game.exe", root + "\0Game.exe"]:
                (pid / "cmdline").write_bytes(b"wine\0" + path.encode() + b"\0")
                with self.assertRaisesRegex(ValueError, "게임을 완전히 종료"):
                    self.manager.stopped("123", root)

    def test_wine_game_is_detected_even_when_process_environment_denied(self):
        proc = self.base / "proc"
        pid = proc / "789"
        pid.mkdir(parents=True)
        (pid / "cmdline").write_bytes(b"wine\0/home/deck/Example/Game.exe\0")
        read = Path.read_bytes
        def restricted(path):
            if path.name == "environ":
                raise PermissionError("environment unreadable")
            return read(path)
        with patch.object(eclipse, "Path", return_value=proc), patch.object(Path, "read_bytes", restricted):
            with self.assertRaisesRegex(ValueError, "게임을 완전히 종료"):
                self.manager.stopped("123", "/home/deck/Example")
            self.manager.stopped("123", "/home/deck/Other")

    def test_only_root_steam_fields_select_game_and_build(self):
        self.steam("42", "True Game", "101")
        (self.apps / "common/Other Game").mkdir()
        manifest = self.apps / "appmanifest_42.acf"
        manifest.write_text('"AppState" { ' + manifest.read_text() +
                            ' "UserConfig" { "buildid" "777" "installdir" "Other Game" } }')
        game = self.manager.steam_games(self.home)["42"]
        self.assertEqual(game["build"], "101")
        self.assertEqual(Path(game["path"]).name, "True Game")
        manifest.write_text(manifest.read_text()[:-1])
        self.assertNotIn("42", self.manager.steam_games(self.home))

    def test_library_paths_ignore_comments_and_follow_steam_keys(self):
        internal = self.apps
        self.steam('1', 'Internal')
        for appid, name in [('2', 'Card'), ('3', 'Legacy'), ('4', 'Removed')]:
            self.apps = self.base / name / 'steamapps'
            self.steam(appid, name)
        (internal / 'libraryfolders.vdf').write_text(
            f'"LibraryFolders" {{\n"1" {{ "Path" "{self.base.as_posix()}/Card" }}\n'
            f'"2" "{self.base.as_posix()}/Legacy"\n'
            f'// "3" {{ "path" "{self.base.as_posix()}/Removed" }}\n}}', encoding='utf8')
        self.assertEqual(set(self.manager.steam_games(self.home)), {'1', '2', '3'})

    def test_shortcut_listing_omits_launch_options_and_unusable_ids(self):
        game = dict(name='Example', path=str(self.home), build='', source='shortcut',
                    shortcut_launch='CUSTOM=example %command%')
        shortcuts = [dict(game, appid=appid) for appid in ('0','001','4294967296','4000000000')]
        with patch('steamdata.shortcuts', return_value=shortcuts):
            games = self.manager.games()
        self.assertNotIn('shortcut_launch', games[0])
        self.assertEqual([g['appid'] for g in games], ['4000000000'])

    def test_runtime_names_and_invalid_steam_ids(self):
        for appid, name in [('01','Bad ID'), ('4294967296','Overflow'), ('0','Missing'),
                            ('12','Steam Linux Runtime3.0 (sniper)'), ('13','Steam Linux Runtime4.0'),
                            ('14','Proton Pulse')]:
            self.steam(appid,name)
        self.assertEqual([g['name'] for g in self.manager.games()], ['Proton Pulse'])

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

    def test_pending_release_without_a_version_has_a_localizable_notice(self):
        self.steam("1285190", "Borderlands 4", "26007962")
        items = self.manager.catalog()["items"]
        release = next(x for x in items if x["slug"] == "borderlands-4")
        for version in (None, "  ", " 1.12 "):
            with self.subTest(version=version):
                pending = dict(release, slug="unreviewed-variant", appid=None, supported=False,
                               gameVersionEn=version)
                with patch.object(self.manager, "catalog", return_value={"items": [release, pending]}):
                    game = self.manager.game("1285190")
                expected = "새 배포본 1.12 · 검증 대기" if version and version.strip() else "새 배포본 · 검증 대기"
                self.assertIn(expected, game["notes"])
                self.assertEqual(game["mod_slug"], "borderlands-4")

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

    def test_catalog_requires_complete_items_array_regardless_of_field_order(self):
        first = dict(id=1, slug='one', title='One', status='published', modFileUrl=None)
        second = dict(title='Two', slug='two', id=2, status='published', modFileUrl=None)
        stream = '12:["$", "main", null, ' + json.dumps({'items':[first, second]}) + ']'
        def page(data):
            return '<script>self.__next_f.push(' + json.dumps([1, data]) + ')</script>'
        self.assertEqual([item['slug'] for item in eclipse.parse_catalog(page(stream))], ['one','two'])
        with self.assertRaises(ValueError):
            eclipse.parse_catalog(page(stream[:-3]))  # Both objects closed, array cut off.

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

    def test_partial_refresh_after_success_retries_until_both_sources_recover(self):
        rules = self.manager.recipes
        with patch.object(eclipse, 'fetch_json', side_effect=[rules, self.items]):
            self.assertFalse(self.manager.catalog(True)['needs_refresh'])
        for responses in ([OSError('offline'), self.items], [rules, OSError('offline')]):
            with patch.object(eclipse, 'fetch_json', side_effect=responses):
                update = self.manager.catalog(True)
            self.assertTrue(update['error'])
            self.assertTrue(update['needs_refresh'])
            self.manager = self.reopen()
            self.assertTrue(self.manager.catalog()['needs_refresh'])
            self.assertTrue(self.manager.catalog()['items'])
            self.assertEqual(self.manager.recipes, rules)
            with patch.object(eclipse, 'fetch_json', side_effect=[rules, self.items]):
                self.assertFalse(self.manager.catalog(True)['needs_refresh'])
            self.assertFalse(self.reopen().catalog()['needs_refresh'])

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
                self.assertEqual(game['supported_builds'], self.manager.recipes[game['mod_slug']]['builds'])
                for variant in game['variants']:
                    self.assertEqual(variant['supported_builds'], self.manager.recipes[variant['mod_slug']]['builds'])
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
