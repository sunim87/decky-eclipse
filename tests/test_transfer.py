import hashlib
import io
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import transfer
from eclipse import EclipseManager


class Response(io.BytesIO):
    def __init__(self, data, first=0, stop=None, total=None):
        super().__init__(data)
        self.status = 206 if stop else 200
        self.headers = {"Content-Length": str(len(data))}
        if stop:
            self.headers["Content-Range"] = f"bytes {first}-{stop-1}/{total}"


class TransferTests(unittest.TestCase):
    def test_install_release_is_visible_only_for_matching_install_steps(self):
        self.manager.install_marker = dict(appid="42", slug="second")
        for phase in ("prepare", "download", "verify", "extract", "backup", "apply"):
            with self.subTest(phase=phase):
                self.manager.progress = dict(appid="42", phase=phase)
                self.assertEqual(EclipseManager.status(self.manager)["slug"], "second")
                self.manager.progress["appid"] = "73"
                self.assertNotIn("slug", EclipseManager.status(self.manager))
        for phase in ("idle", "launch", "done", "error", "cancelled", "restore_check", "restore"):
            with self.subTest(phase=phase):
                self.manager.progress = dict(appid="42", phase=phase)
                self.assertNotIn("slug", EclipseManager.status(self.manager))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = bytes(range(250))
        self.manager = SimpleNamespace(runtime=Path(tmp.name), progress={}, update=lambda *args:None)
        self.recipe = dict(size=len(self.data),sha256=hashlib.sha256(self.data).hexdigest())
        self.target = Path(tmp.name) / "out"
        self.calls = []
        part = patch.object(transfer, "PART", 64)
        part.start()
        self.addCleanup(part.stop)

    def test_audit3_offline_whole_part(self):
        job = self.job(lambda _: self.fail("network"))
        job.root.mkdir(parents=True, exist_ok=True)
        job.part(-1).write_bytes(self.data)
        job.run()
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_audit3_cached_budget(self):
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        extra = dict(size=1, sha256=hashlib.sha256(b"x").hexdigest())
        m.recipes = {"demo": dict(self.recipe, appid="123", extras=[extra])}
        m.game = lambda appid, slug: {"can_install": True, "mod_slug": slug}
        path = base / (self.recipe["sha256"] + ".ready")
        with patch("downloads.shutil.disk_usage", return_value=SimpleNamespace(free=64*1024**2+2)), patch("threading.Thread.start"):
            path.write_bytes(self.data[::-1])
            self.assertFalse(m.downloads.start("demo", "123")["ok"])
            path.unlink()
            path.write_bytes(self.data)
            self.assertTrue(m.downloads.start("demo", "123")["ok"])

    def request(self, headers):
        first,last = map(int,headers['Range'][6:].split('-'))
        self.calls.append((first,last))
        return Response(self.data[first:last+1],first,last+1,len(self.data))

    def job(self, request=None):
        return transfer.Transfer(self.manager,self.recipe,self.target,request or self.request,1024,
                                 lambda p:hashlib.sha256(p.read_bytes()).hexdigest())

    def test_small_archive_resumes_at_last_received_byte(self):
        calls = []
        def request(headers):
            calls.append(headers["Range"])
            if len(calls) == 1:
                response = Response(self.data[:17],0,250,250)
                response.headers["Content-Length"] = "250"
                return response
            return self.request(headers)
        with patch.object(transfer,"PART",512):
            self.job(request).run()
        self.assertEqual(calls, ["bytes=0-249","bytes=17-249"])
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_resume_after_short_disk_write_uses_actual_offset(self):
        job = self.job()
        job.root.mkdir(parents=True)
        part = job.part(0)
        part.write_bytes(self.data[:17])
        real_open = Path.open
        def short_open(path, mode="r", *args, **kwargs):
            stream = real_open(path, mode, *args, **kwargs)
            if path == part and mode == "ab" and len(self.calls) == 1:
                write = stream.write
                stream.write = lambda data: write(data[:8])
            return stream
        with patch.object(transfer, "PART", 512), patch.object(Path, "open", short_open):
            job.run()
        self.assertEqual(self.calls, [(17, 249), (25, 249)])
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_small_resume_restarts_on_full_response_and_rejects_wrong_range(self):
        with patch.object(transfer, "PART", 512):
            job=self.job(lambda _:Response(self.data,0,250,250))
            job.root.mkdir(parents=True)
            job.part(0).write_bytes(self.data[:17])
            with self.assertRaises(ValueError):
                job.run()
            self.assertFalse(self.target.exists())
            self.job(lambda _:Response(self.data)).run()
            self.assertEqual(self.target.read_bytes(),self.data)

    def test_interrupted_assembly_keeps_parts_but_releases_staging_space(self):
        job = self.job()
        with patch.object(transfer.shutil, "copyfileobj", side_effect=OSError("no space")):
            with self.assertRaises(OSError):
                job.run()
        self.assertFalse((job.root/"assembling.tmp").exists())
        self.assertTrue(job.part(0).is_file())
        self.calls.clear()
        self.job().run()
        self.assertEqual(self.calls, [])

    def test_restart_preserves_full_and_partial_ranges(self):
        old = self.job()
        old.root.mkdir(parents=True)
        old.part(0).write_bytes(self.data[:64])
        old.part(1).write_bytes(self.data[64:81])
        self.job().run()
        self.assertEqual(self.target.read_bytes(),self.data)
        self.assertCountEqual(self.calls,[(0,0),(81,127),(128,191),(192,249)])
        self.assertFalse(old.root.exists())

    def test_changed_part_does_not_discard_other_completed_ranges(self):
        for changed in (1, 2):
            with self.subTest(changed=changed):
                def request(headers):
                    if headers["Range"] == "bytes=81-127":
                        # A partial file or a previously complete neighbour shrank.
                        start = changed * 64
                        job.part(changed).write_bytes(self.data[start:start+8])
                    return self.request(headers)
                job = self.job(request)
                job.root.mkdir(parents=True, exist_ok=True)
                for i, start in enumerate(range(0, len(self.data), 64)):
                    job.part(i).write_bytes(self.data[start:start+(17 if i == 1 else 64)])
                with self.assertRaisesRegex(ValueError, "임시 파일"):
                    job.run()
                self.assertFalse(self.target.exists())
                self.assertEqual(job.part(0).read_bytes(), self.data[:64])
                self.calls.clear()
                self.job().run()
                self.assertNotIn((0, 63), self.calls)
                self.assertEqual(self.target.read_bytes(), self.data)
                self.target.unlink()

    def test_pause_resume_and_real_parallel_workers(self):
        ready = threading.Barrier(5,timeout=4)
        release = threading.Event()
        def request(headers):
            if headers["Range"] != "bytes=0-0":
                ready.wait()
                release.wait(4)
            return self.request(headers)
        job=self.job(request)
        with transfer.ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(job.run)
            ready.wait()
            self.assertFalse(job.control("stale","cancel"))
            self.assertTrue(job.control(job.token,"pause"))
            release.set()
            self.assertTrue(self.manager.progress['paused'])
            self.assertFalse(future.done())
            self.assertTrue(job.control(job.token,"resume"))
            future.result(timeout=4)
        self.assertEqual(self.target.read_bytes(),self.data)
        self.assertFalse(job.control(job.token,"cancel"))

    def test_cancel_paused_drops_parts(self):
        job=self.job()
        job.control(job.token,"pause")
        with transfer.ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(job.run)
            job.control(job.token,"cancel")
            with self.assertRaises(transfer.Cancelled):
                future.result(timeout=4)
        self.assertFalse(job.root.exists())
        self.assertFalse(self.target.exists())

    def test_cancel_during_range_probe_wins_over_late_server_error(self):
        def request(headers):
            self.assertTrue(job.control(job.token, "cancel"))
            return Response(b"x", 1, 2, 250)
        job = self.job(request)
        with self.assertRaises(transfer.Cancelled):
            job.run()
        self.assertFalse(job.root.exists())
        self.assertFalse(self.target.exists())

    def test_accepted_cancel_wins_over_request_exception(self):
        def request(headers):
            self.assertTrue(job.control(job.token, "cancel"))
            raise ValueError("redirect rejected")
        for part in (64, 512):  # Range probe, then a single-part request.
            with self.subTest(part=part), patch.object(transfer, "PART", part):
                job = self.job(request)
                with self.assertRaises(transfer.Cancelled):
                    job.run()
                self.assertFalse(job.root.exists())
                self.assertFalse(self.target.exists())

    def test_pausing_before_full_response_preserves_partial_bytes(self):
        paused = threading.Event()
        def request(headers):
            self.assertTrue(job.control(job.token, "pause"))
            return Response(self.data)
        job = self.job(request)
        job.root.mkdir(parents=True)
        job.part(0).write_bytes(self.data[:17])
        check = job.check
        def checkpoint():
            if job.paused:
                paused.set()
            check()
        job.check = checkpoint
        with patch.object(transfer, "PART", 512), transfer.ThreadPoolExecutor(1) as pool:
            future = pool.submit(job.run)
            try:
                self.assertTrue(paused.wait(2))
                self.assertEqual(job.part(0).read_bytes(), self.data[:17])
            finally:
                job.control(job.token, "resume")
            future.result(timeout=4)
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_range_ignored_uses_single_full_file(self):
        self.job(lambda _:Response(self.data)).run()
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_retry_resumes_only_broken_part(self):
        def request(headers):
            r=self.request(headers)
            if headers["Range"] == "bytes=64-127":
                r.truncate(20)
            return r
        self.job(request).run()
        self.assertIn((84,127),self.calls)
        self.assertEqual(self.calls.count((0,63)),1)
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_bad_content_range_refused(self):
        with self.assertRaises(ValueError):
            self.job(lambda _:Response(b"x",1,2,250)).run()
        self.assertFalse(self.target.exists())

    def test_startup_uses_pinned_recipe_then_reuses_verified_archive(self):
        import eclipse
        import json
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        recipe=dict(self.recipe,appid="2358720",url="https://file.steamdeckbase.org/demo.7z")
        m.recipes={"demo":recipe}
        marker=base/"active-download.json"
        marker.write_text(json.dumps({"hash":recipe["sha256"]}))
        with patch.object(eclipse,"open_url",side_effect=lambda url,host,h:self.request(h)):
            m.game=lambda appid,slug: {"can_install":True,"mod_slug":slug}
            m.downloads.resume()
            self.wait_jobs(m)
        self.assertEqual(m.downloads.status()["jobs"][0]["phase"],"done",m.downloads.status())
        self.assertFalse(marker.exists())
        self.assertFalse(self.target.exists())
        with patch.object(eclipse,"open_url",side_effect=AssertionError("unnecessary network request")):
            m.download(recipe,self.target)
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_untrusted_resume_marker_cannot_supply_url(self):
        import eclipse
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        (base/"active-download.json").write_text('{"url":"https://invalid.example/"}')
        with patch.object(eclipse,"open_url") as request:
            m.downloads.resume()
            request.assert_not_called()

    def test_broken_resume_marker_does_not_skip_other_downloads(self):
        import json
        base = self.manager.runtime
        m = EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        key = self.recipe["sha256"]
        (base/"active-download.json").write_text("[" * 1024)
        (base/f"job-{key}.json").write_text(json.dumps({"hash":key, "slug":"demo"}))
        with patch.object(m.downloads, "start", return_value={"ok":True}) as start:
            m.downloads.resume()
            start.assert_called_once_with("demo", "1", key)

    def wait_jobs(self,m):
        import time
        for _ in range(400):
            if not m.downloads._busy():
                return
            time.sleep(.01)
        self.fail("jobs did not finish")

    def test_simultaneous_games_controls_and_install_locks(self):
        import eclipse
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        m.game=lambda appid,slug: {"can_install":True,"mod_slug":slug}
        m.recipes={str(i):dict(size=10,appid=str(i),url=str(i),
                    sha256=hashlib.sha256(bytes([i])*10).hexdigest()) for i in range(1,5)}
        gate=threading.Barrier(4,timeout=4)
        release=threading.Event()
        def response(url,host,headers):
            gate.wait()
            release.wait(4)
            return Response(bytes([int(url)])*10,0,10,10)
        pool=m.downloads
        with patch.object(eclipse,"open_url",side_effect=response):
            for i in "123":
                self.assertTrue(pool.start(i,i)["ok"])
            gate.wait()
            self.assertFalse(pool.start("4","4")["ok"])
            self.assertFalse(pool.start("2","2")["ok"])
            self.assertFalse(pool.reserve("1","1"))
            states={j["appid"]:j for j in pool.status()["jobs"]}
            self.assertTrue(pool.control(states["1"]["token"],"pause"))
            self.assertTrue(pool.control(states["2"]["token"],"cancel"))
            release.set()
            import time
            for _ in range(200):
                if len(pool._busy())==1:
                    break
                time.sleep(.01)
            self.assertEqual(pool.status()["cached"],["3"])
            self.assertTrue(pool.control(states["1"]["token"],"resume"))
            self.wait_jobs(m)
            self.assertCountEqual(pool.status()["cached"],["1","3"])
            phases = {job["appid"]: job["phase"] for job in pool.status()["jobs"]}
            self.assertEqual(phases, {"1": "done", "2": "cancelled", "3": "done"})
            self.assertFalse(list(base.glob("job-*.json")))
            self.assertTrue(pool.reserve("1","1"))
            pool.release()

    def test_fix5_shared_archive_check_and_progress_during_hash(self):
        from concurrent.futures import ThreadPoolExecutor
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        body = b"a" * 1048576
        key = hashlib.sha256(body).hexdigest()
        m.recipes = {"demo": dict(sha256=key, size=len(body))}
        (base / (key + ".ready")).write_bytes(body)
        pool = m.downloads
        entered, release, duplicate = threading.Event(), threading.Event(), threading.Event()
        def verify(path):
            if entered.is_set():
                duplicate.set()
            entered.set()
            self.assertTrue(release.wait(4))
            return hashlib.sha256(path.read_bytes()).hexdigest()
        with patch("downloads.digest", side_effect=verify) as hashed, ThreadPoolExecutor(2) as executor:
            one = executor.submit(pool.status)
            self.assertTrue(entered.wait(2))
            two = executor.submit(pool._ready, m.recipes["demo"])
            try:
                duplicate.wait(.15)
                with pool.lock:
                    worker = SimpleNamespace(status=lambda: {"phase":"done"})
                    pool.jobs["demo"] = dict(slug="demo", worker=worker, finished=True)
            finally:
                release.set()
            report = one.result()
            self.assertTrue(two.result())
            self.assertEqual(hashed.call_count, 1)
            self.assertEqual(report["jobs"], [dict(phase="done", slug="demo")])
            self.assertEqual(report["cached"], ["demo"])

    def test_cache_requires_matching_hash_not_just_size(self):
        import eclipse
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        m.recipes={"demo":self.recipe}
        archive=base/(self.recipe["sha256"]+".ready")
        archive.write_bytes(b"x"*len(self.data))
        self.assertEqual(m.downloads.status()["cached"],[])
        archive.write_bytes(self.data)
        self.assertEqual(m.downloads.status()["cached"],["demo"])
        archive.write_bytes(self.data[::-1])
        self.assertEqual(m.downloads.status()["cached"],[])

    def test_ready_name_not_visible_until_verification(self):
        job=self.job()
        def verify(path):
            self.assertFalse(self.target.exists())
            return hashlib.sha256(path.read_bytes()).hexdigest()
        job.digest=verify
        job.run()
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_complete_parts_reassemble_without_network(self):
        job=self.job(lambda _: self.fail("all bytes are already local"))
        job.root.mkdir(parents=True)
        for i,start in enumerate(range(0,len(self.data),64)):
            job.part(i).write_bytes(self.data[start:start+64])
        job.run()
        self.assertEqual(self.target.read_bytes(),self.data)

    def test_full_pool_refuses_fourth_combined_download(self):
        import eclipse
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        m.recipes={"demo":self.recipe}
        pool=m.downloads
        pool.jobs={i:dict(appid=str(i),finished=False,hashes={str(i)}) for i in range(3)}
        self.assertFalse(pool.reserve("4","demo"))
        (base/(self.recipe["sha256"]+".ready")).write_bytes(self.data)
        self.assertTrue(pool.reserve("4","demo"))
        (base/(self.recipe["sha256"]+".ready")).unlink()
        with self.assertRaisesRegex(ValueError,"3개"):
            pool.permit_network()

    def test_extraction_frees_network_slot_but_keeps_archive_and_space_reserved(self):
        base = self.manager.runtime
        m = EclipseManager(base, base, base, base)
        m.game = lambda appid, slug: {"can_install": True, "mod_slug": slug}
        m.recipes = {"install": self.recipe, "shared": self.recipe,
                     "other": dict(size=10, sha256="a"*64)}
        pool = m.downloads
        self.assertTrue(pool.reserve("1", "install"))
        self.assertTrue(pool.reserve_space(500))
        self.assertTrue(pool.status()["network_reserved"])
        pool.jobs = {i: dict(appid=i, finished=False, hashes={i}, budget=50) for i in ("2", "3")}
        with patch("threading.Thread.start"), patch("downloads.shutil.disk_usage") as disk:
            disk.return_value = SimpleNamespace(free=64*1024**2+620)
            for phase in ("prepare", "download", "verify"):
                m.update(phase, "receiving", 60, "1")
                self.assertFalse(pool.start("other", "4")["ok"])
            pool.finish_downloads()
            m.update("extract", "unpacking", 68, "1")
            m.update("verify", "checking extracted files", 76, "1")
            self.assertFalse(pool.start("shared", "4")["ok"])
            self.assertFalse(pool.start("other", "1")["ok"])
            disk.return_value.free -= 1
            self.assertFalse(pool.start("other", "4")["ok"])
            disk.return_value.free += 1
            self.assertTrue(pool.start("other", "4")["ok"])

    def test_partial_single_file_resumes_if_ranges_become_available(self):
        job = self.job()
        job.root.mkdir(parents=True)
        job.part(-1).write_bytes(self.data[:170])
        job.run()
        self.assertEqual(self.calls, [(0, 0), (170, 249)])
        self.assertEqual(self.target.read_bytes(), self.data)

    def test_resume_uses_saved_variant_when_hash_is_shared(self):
        import eclipse
        import json
        base=self.manager.runtime
        m=eclipse.EclipseManager(base,base,base,base)
        m.recipes={k:dict(self.recipe,appid=k) for k in ("1","2")}
        marker=base/("job-"+self.recipe["sha256"]+".json")
        marker.write_text(json.dumps(dict(hash=self.recipe["sha256"],appid="2",slug="2")))
        with patch.object(m.downloads,"start",return_value={"ok":True}) as start:
            m.downloads.resume()
            start.assert_called_once_with("2","2",self.recipe["sha256"])

    def test_full_response_interrupted_before_first_byte_resets_offset(self):
        data = self.data[:32]
        job = transfer.Transfer(self.manager, dict(size=32, sha256=hashlib.sha256(data).hexdigest()),
                                self.target, None, 1024, lambda p: hashlib.sha256(p.read_bytes()).hexdigest())
        job.root.mkdir(parents=True)
        job.part(0).write_bytes(data[:8])
        def request(headers):
            self.calls.append(headers["Range"])
            if len(self.calls) == 1:
                response = Response(b"")
                response.headers["Content-Length"] = "32"
                return response
            start = int(headers["Range"][6:].split("-")[0])
            return Response(data[start:], start, 32, 32)
        job.request = request
        job.run()
        self.assertEqual(self.calls, ["bytes=8-31", "bytes=0-31"])
        self.assertEqual(self.target.read_bytes(), data)

    def test_startup_deduplicates_foreground_and_background_marker(self):
        import json
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        key = self.recipe["sha256"]
        for name in ("active-download.json", "job-" + key + ".json"):
            (base/name).write_text(json.dumps(dict(hash=key, slug="demo", appid="1")))
        with patch.object(m.downloads, "start", return_value={"ok":True}) as start:
            m.downloads.resume()
            start.assert_called_once_with("demo", "1", key)

    def test_changed_recipe_during_game_lookup_rejected(self):
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        def lookup(appid, slug):
            m.recipes = {"demo": dict(self.recipe, appid="2")}
            return {"mod_slug": slug, "can_install": True}
        m.game = lookup
        with patch("threading.Thread.start") as worker:
            self.assertFalse(m.downloads.start("demo", "1")["ok"])
            worker.assert_not_called()

    def test_complete_parts_only_need_space_for_assembly_on_restart(self):
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        m.game = lambda appid,slug: {"mod_slug": slug, "can_install": True}
        job = self.job()
        job.root.mkdir(parents=True)
        for i, start in enumerate(range(0, len(self.data), 64)):
            job.part(i).write_bytes(self.data[start:start+64])
        with patch("shutil.disk_usage", return_value=SimpleNamespace(free=64*1024**2+len(self.data))), \
             patch.object(eclipse, "open_url", side_effect=AssertionError("offline")):
            self.assertTrue(m.downloads.start("demo", "1")["ok"])
            self.wait_jobs(m)
            self.assertEqual(m.downloads.status()["cached"], ["demo"])

    def test_restart_reclaims_interrupted_assembly_before_checking_space(self):
        import json
        base = self.manager.runtime
        m = EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        m.game = lambda appid, slug: {"mod_slug": slug, "can_install": True}
        job = self.job()
        job.root.mkdir(parents=True)
        for i, start in enumerate(range(0, len(self.data), 64)):
            job.part(i).write_bytes(self.data[start:start+64])
        stale = job.root / "assembling.tmp"
        stale.write_bytes(self.data[:100])
        (base / "active-download.json").write_text(json.dumps({"hash":job.hash}))
        def usage(_):
            free = 64*1024**2 + len(self.data) - (stale.stat().st_size if stale.exists() else 0)
            return SimpleNamespace(free=free)
        with patch("shutil.disk_usage", side_effect=usage), patch("eclipse.open_url") as request:
            m.downloads.resume()
            self.wait_jobs(m)
            self.assertEqual(m.downloads.status()["cached"], ["demo"])
            request.assert_not_called()

    def test_resume_leaves_active_assembly_parts_and_unrelated_files_alone(self):
        base = self.manager.runtime
        m = EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        job = self.job()
        job.root.mkdir(parents=True)
        staging = job.root / "assembling.tmp"
        other = job.root.parent / "other" / "assembling.tmp"
        other.parent.mkdir()
        for path in (staging, other, job.part(0)):
            path.write_bytes(self.data[:17])
        self.assertTrue(m.downloads.reserve("1", "demo"))
        m.downloads.resume()
        self.assertTrue(staging.exists())
        m.downloads.release()
        m.downloads.resume()
        self.assertFalse(staging.exists())
        self.assertEqual(other.read_bytes(), self.data[:17])
        self.assertEqual(job.part(0).read_bytes(), self.data[:17])

    def test_space_reservation_requires_all_parts_and_keeps_hash_verification(self):
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        job = self.job(lambda _: self.fail("offline"))
        job.root.mkdir(parents=True)
        job.part(-1).write_bytes(self.data[:-1])
        self.assertEqual(m.downloads.required_space([self.recipe]), 2*len(self.data))
        job.part(-1).write_bytes(self.data[::-1])
        self.assertEqual(m.downloads.required_space([self.recipe]), len(self.data))
        with self.assertRaisesRegex(ValueError, "손상"):
            job.run()
        self.assertFalse(self.target.exists())

    def test_cached_archive_does_not_require_disk_space_again(self):
        import eclipse
        base = self.manager.runtime
        m = eclipse.EclipseManager(base, base, base, base)
        m.recipes = {"demo": dict(self.recipe, appid="1")}
        m.game = lambda appid,slug: {"mod_slug": slug, "can_install": True}
        (base/(self.recipe["sha256"]+".ready")).write_bytes(self.data)
        with patch("shutil.disk_usage",return_value=SimpleNamespace(free=64*1024**2)):
            self.assertTrue(m.downloads.start("demo", "1")["ok"])
            self.wait_jobs(m)
            self.assertEqual(m.downloads.status()["jobs"][0]["phase"], "done")
