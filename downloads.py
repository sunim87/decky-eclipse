"""Concurrent archive-only jobs. Never touch the installation workspace or game files."""
from copy import copy
import json
import shutil
import threading
import stat

from eclipse import BLOCKED_APPID, BLOCKED_HASH, BLOCKED_SLUGS, digest, save

MAX_JOBS = 3


def assets(recipe):
    return [recipe, *recipe.get("extras", [])]


def keys(recipe):
    return {a["sha256"] for a in assets(recipe) if "sha256" in a}


class Downloads:
    def __init__(self, manager):
        self.manager = manager
        self.lock = threading.RLock()
        self.jobs = {}
        self.foreground = None
        self._verified = {}
        self._cache_lock = threading.Lock()

    def _ready(self, asset):
        key = asset.get("sha256")
        if not key or not asset.get("size"):
            return False
        path = self.manager.runtime / (key + ".ready")
        def identity():
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != asset["size"]:
                return None
            return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        try:
            stamp = identity()
            if not stamp:
                return False
            with self._cache_lock:
                record = self._verified.get(key)
            # Tiny archives can be rewritten within one filesystem timestamp tick.
            if asset["size"] >= 1024**2 and record and record[0] == stamp:
                return record[1]
            valid = digest(path) == key
            if identity() != stamp:
                return False
            with self._cache_lock:
                self._verified[key] = (stamp, valid)
            return valid
        except OSError:
            return False

    def _busy(self):
        return [j for j in self.jobs.values() if not j["finished"]]

    def _conflict(self, appid, hashes):
        return any(j["appid"] == appid or j["hashes"] & hashes for j in self._busy())

    def reserve(self, appid, slug):
        recipe = self.manager.recipes.get(slug)
        hashes = keys(recipe) if recipe else set()
        # Hashing a large cache file must not hold up pause or cancel requests.
        needs_network = not recipe or not all(self._ready(a) for a in assets(recipe))
        with self.lock:
            if self.foreground or self._conflict(str(appid), hashes):
                return False
            if needs_network and len(self._busy()) >= MAX_JOBS:
                return False
            self.foreground = (str(appid), hashes, needs_network)
            self.jobs.pop(str(appid), None)
            return True

    def permit_network(self):
        with self.lock:
            if self.foreground and not self.foreground[2]:
                if len(self._busy()) >= MAX_JOBS:
                    raise ValueError("최대 3개 게임을 동시에 받을 수 있습니다. 다운로드 완료 후 다시 시도하세요.")
                self.foreground = (*self.foreground[:2], True)

    def release(self):
        with self.lock:
            self.foreground = None

    def start(self, slug, appid, expected=None):
        m = self.manager
        appid = str(appid)
        recipe = m.recipes.get(slug)
        game = m.game(appid, slug)
        if (not recipe or not game or game.get("mod_slug") != slug or not game.get("can_install")
                or game.get("installed") or game.get("blocked_reason") or slug in BLOCKED_SLUGS
                or appid == BLOCKED_APPID or BLOCKED_HASH in keys(recipe)
                or (expected and expected != recipe["sha256"])):
            return {"ok": False, "error": "배포본을 확인할 수 없습니다. 목록을 새로고침하세요."}
        # Verify outside the control lock so a large archive cannot stall pause/cancel.
        missing = [a["size"] for a in assets(recipe) if not self._ready(a)]
        budget = sum(missing) + max(missing, default=0)
        with self.lock:
            if recipe is not m.recipes.get(slug):
                return {"ok": False, "error": "배포 정보가 변경되었습니다. 목록을 새로고침하세요."}
            hashes = keys(recipe)
            if self._conflict(appid, hashes) or (self.foreground and
                    (self.foreground[0] == appid or hashes & self.foreground[1])):
                return {"ok": False, "error": "이미 진행 중인 게임 또는 파일입니다."}
            if len(self._busy()) + int(bool(self.foreground and self.foreground[2])) >= MAX_JOBS:
                return {"ok": False, "error": "동시에 최대 3개 게임을 다운로드할 수 있습니다."}
            if shutil.disk_usage(m.runtime).free < budget + sum(j["budget"] for j in self._busy()) + 64*1024**2:
                return {"ok": False, "error": "동시 다운로드를 위한 저장 공간이 부족합니다."}
            worker = copy(m)
            worker.lock = threading.Lock()
            worker.transfer = None
            worker.update("prepare", "다운로드 준비 중", 0, appid)
            worker.marker = m.runtime / ("job-" + recipe["sha256"] + ".json")
            worker.marker_data = {"hash":recipe["sha256"], "slug":slug, "appid":appid}
            job = dict(worker=worker, appid=appid, slug=slug, hashes=hashes, finished=False, budget=budget)
            self.jobs[appid] = job
            try:
                save(worker.marker, worker.marker_data)
                threading.Thread(target=self._run, args=(job,recipe), daemon=True).start()
            except Exception:
                self.jobs.pop(appid, None)
                worker.marker.unlink(missing_ok=True)
                raise
            return {"ok": True}

    def _run(self, job, recipe):
        worker = job["worker"]
        try:
            total = sum(a["size"] for a in assets(recipe))
            done = 0
            for a in assets(recipe):
                worker.download_window = (99*done/total, 99*(done+a["size"])/total)
                worker.download(a, worker.runtime / (a["sha256"]+".ready"))
                done += a["size"]
            worker.update("done", "다운로드 완료 · 설치할 수 있습니다.", 100)
        except Exception as exc:
            worker.update("error", str(exc))
        finally:
            with self.lock:
                job["finished"] = True
                worker.marker.unlink(missing_ok=True)

    def control(self, token, action):
        with self.lock:
            return any(j["worker"].download_control(token, action) for j in self._busy())

    def status(self):
        with self.lock:
            jobs = [dict(j["worker"].status(), slug=j["slug"]) for j in self.jobs.values()]
        files = {p.stem for p in self.manager.runtime.glob("*.ready")}
        cached = [slug for slug,r in self.manager.recipes.items()
                  if r.get("sha256") in files and all(self._ready(a) for a in assets(r))]
        return dict(self.manager.status(), jobs=jobs, cached=cached)

    def resume(self):
        m = self.manager
        resumed = set()
        for marker in [m.runtime/"active-download.json", *m.runtime.glob("job-*.json")]:
            try:
                if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 1024:
                    continue
                record = json.loads(marker.read_text(encoding="utf8"))
                key = record["hash"]
                if key in resumed:
                    continue
                slug = record.get("slug")
                if not slug:
                    candidates = [s for s,r in m.recipes.items() if r["sha256"] == key]
                    if len(candidates) != 1:
                        continue
                    slug = candidates[0]
                if slug not in m.recipes or m.recipes[slug]["sha256"] != key:
                    continue
                if marker.name != "active-download.json" and marker.name != "job-"+key+".json":
                    continue
                result = self.start(slug, record.get("appid", m.recipes[slug]["appid"]), key)
                if result["ok"]:
                    resumed.add(key)
                    if marker.name == "active-download.json":
                        marker.unlink(missing_ok=True)
            except (OSError, KeyError, ValueError, TypeError):
                continue
