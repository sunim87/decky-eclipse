import hashlib
import io
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import transfer


class Response(io.BytesIO):
    def __init__(self, data, first=0, stop=None, total=None):
        super().__init__(data)
        self.status = 206 if stop else 200
        self.headers = {"Content-Length": str(len(data))}
        if stop:
            self.headers["Content-Range"] = f"bytes {first}-{stop-1}/{total}"


class TransferTests(unittest.TestCase):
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
            self.assertFalse(list(base.glob("job-*.json")))
            self.assertTrue(pool.reserve("1","1"))
            pool.release()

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
