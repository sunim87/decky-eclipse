"""Bounded range transfers. Persistent cache is separate from the installation journal."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import deque
from pathlib import Path
import re
import shutil
import stat
import threading
import time
import uuid

MIB = 1024 ** 2
PART = 4 * MIB
WORKERS = 6


class Cancelled(Exception):
    pass


def complete_parts(root, size):
    """Return the local parts that can be assembled without writing new parts."""
    if not size or root.parent.is_symlink() or root.is_symlink() or not root.is_dir():
        return None
    def present(i, length):
        try:
            info = (root / f"{i}.part").lstat()
            return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == length
        except OSError:
            return False
    ranges = [(i, pos, min(pos+PART, size)) for i, pos in enumerate(range(0, size, PART))]
    if all(present(i, end-start) for i, start, end in ranges):
        return ranges
    return [(-1, 0, size)] if present(-1, size) else None


class Transfer:
    def __init__(self, manager, recipe, target, request, limit, digest):
        self.manager, self.recipe, self.target = manager, recipe, Path(target)
        self.request, self.limit, self.digest = request, limit, digest
        self.size = recipe.get("size") or 0
        self.hash = recipe["sha256"]
        if not re.fullmatch("[a-f0-9]{64}", self.hash) or not 0 <= self.size <= limit:
            raise ValueError("다운로드 크기 또는 검증 정보를 확인하세요.")
        self.root = manager.runtime / "downloads" / self.hash
        self.token = uuid.uuid4().hex
        self.lock = threading.Condition()
        self.paused = self.cancel = self.failed = self.closed = False
        self.start, self.end = getattr(manager, "download_window", (2, 65))
        self.samples = deque()
        self.sizes = {}
        self.last = 0
        self.retries = 0
        self.workers = 1

    def control(self, token, action):
        with self.lock:
            if self.token != token or self.closed or self.cancel or self.failed:
                return False
            if action == "cancel":
                self.cancel = True
            elif action in ("pause", "resume"):
                self.paused = action == "pause"
                self.samples.clear()
            else:
                return False
            self.report(True)
            self.lock.notify_all()
            return True

    def check(self):
        with self.lock:
            while self.paused and not self.cancel and not self.failed:
                self.lock.wait()
            if self.cancel or self.failed:
                raise Cancelled("다운로드를 취소했습니다.")

    def report(self, force=False):
        now = time.monotonic()
        if not force and now - self.last < .25:
            return
        self.last = now
        total = sum(self.sizes.values())
        self.samples.append((now, total))
        while len(self.samples) > 2 and self.samples[1][0] < now - 12:
            self.samples.popleft()
        dt = now - self.samples[0][0]
        rate = max(0, (total - self.samples[0][1]) / dt) if dt >= 0.5 and not self.paused else 0
        fraction = min(1, total / self.size) if self.size else 0
        label = "취소 중" if self.cancel else "일시정지" if self.paused else "다운로드 중"
        message = f"{label} · {total/MIB:.1f}" + (f" / {self.size/MIB:.1f}" if self.size else "") + " MiB"
        self.manager.progress = dict(phase="download", appid=self.manager.progress.get("appid"),
            percent=self.start + fraction * (self.end-self.start), message=message,
            token=self.token, paused=self.paused, cancelling=self.cancel, workers=self.workers,
            speed=round(rate), eta=round((self.size-total)/rate) if rate and self.size else None,
            retries=self.retries, received=total, size=self.size)

    def part(self, index):
        path = self.root / f"{index}.part"
        if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
            raise ValueError("다운로드 임시 파일을 확인하세요.")
        return path

    def fetch(self, index, start, end, ranged):
        for attempt in range(4):
            self.check()
            offset = self.sizes[index] if ranged else 0
            first = start + offset
            if ranged and first == end:
                return
            headers = {"Range": f"bytes={first}-{end-1}"} if ranged else {}
            try:
                with self.request(headers) as response:
                    # Pause/cancel may have arrived while waiting for headers.
                    # A full response would otherwise truncate a resumed part.
                    self.check()
                    partial = response.status == 206
                    if partial:
                        if not ranged or response.headers.get("Content-Range") != f"bytes {first}-{end-1}/{self.size}":
                            raise ValueError("다운로드 구간 또는 파일 크기가 변경되었습니다.")
                    elif response.status != 200 or start or end != self.size:
                        raise ValueError("서버가 다운로드 구간을 거절했습니다.")
                    else:
                        offset = 0
                    length = int(response.headers.get("Content-Length", 0))
                    if length > self.limit or (length and end and length != end-start-offset):
                        raise ValueError("배포 파일 크기가 변경되었습니다.")
                    read = getattr(response, "read1", response.read)
                    with self.part(index).open("ab" if offset else "wb", buffering=0) as out:
                        # The saved prefix may have changed while waiting for headers.
                        if offset and out.tell() != offset:
                            raise ValueError("다운로드 임시 파일을 확인하세요.")
                        # A 200 fallback truncates the part even if the first read fails.
                        with self.lock:
                            self.sizes[index] = offset
                        while True:
                            self.check()
                            block = read(128 * 1024)
                            if not block:
                                break
                            self.check()
                            if offset + len(block) > (end-start if end else self.limit):
                                raise ValueError("다운로드 크기 제한을 초과했습니다.")
                            written = out.write(block) or 0
                            offset += written
                            with self.lock:
                                self.sizes[index] = offset
                                self.report()
                            if written != len(block):
                                raise OSError("저장 공간을 확인하세요.")
                    if not offset or (end and offset != end-start) or (not end and length and offset != length):
                        raise OSError("다운로드가 완전하지 않습니다.")
                    return
            except (Cancelled, ValueError):
                raise
            except Exception:
                self.check()
                if attempt == 3:
                    raise
                # A server returning 200 resets the offset above. For 206, keep
                # verified byte boundaries even when the file fits in one part.
                if not ranged:
                    self.sizes[index] = 0
                with self.lock:
                    self.retries += 1
                    self.lock.wait(timeout=0.4 * 2**attempt)

    def supports_ranges(self):
        for attempt in range(3):
            self.check()
            try:
                with self.request({"Range":"bytes=0-0"}) as r:
                    self.check()
                    if r.status == 200:
                        return False
                    if r.status == 206 and r.headers.get("Content-Range") == f"bytes 0-0/{self.size}":
                        return True
                    raise ValueError("배포 파일의 크기 또는 구간 응답이 다릅니다.")
            except (ValueError, Cancelled):
                raise
            except Exception:
                self.check()
                if attempt == 2:
                    raise
                with self.lock:
                    self.retries += 1
                    self.lock.wait(timeout=1)

    def run(self):
        if self.root.parent.is_symlink() or self.root.is_symlink():
            raise ValueError("다운로드 저장 경로를 확인하세요.")
        self.root.mkdir(parents=True, exist_ok=True)
        with self.lock:
            self.report(True)
        clean = False
        staging = self.root / "assembling.tmp"
        staging.unlink(missing_ok=True)
        try:
            ranges = complete_parts(self.root, self.size)
            ranged = bool(self.size) and (bool(ranges) or self.size <= PART or self.supports_ranges())
            if not ranged:
                ranges = [(-1,0,self.size)]
            elif not ranges:
                ranges = [(i, pos, min(pos+PART, self.size)) for i, pos in enumerate(range(0,self.size,PART))]
                # A previous full-response server may now support ranges.
                # Resume its prefix instead of starting every segment at zero.
                single = self.part(-1)
                if (single.exists() and 0 < single.stat().st_size < self.size
                        and not any(self.part(i).exists() for i, _, _ in ranges)):
                    ranges = [(-1, 0, self.size)]
            pending = []
            with self.lock:
                for i, start, end in ranges:
                    path = self.part(i)
                    count = path.stat().st_size if ranged and path.exists() else 0
                    if count > end-start:
                        path.unlink()
                        count = 0
                    self.sizes[i] = count
                    if not ranged or count < end-start:
                        pending.append((i,start,end))
                self.workers = max(1, min(WORKERS, len(pending)))
                self.samples.clear()
                self.report(True)
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                futures = [pool.submit(self.fetch, *args, ranged) for args in pending]
                try:
                    for f in as_completed(futures):
                        f.result()
                except Exception:
                    with self.lock:
                        self.failed = True
                        self.lock.notify_all()
                    for f in futures:
                        f.cancel()
                    raise
            with self.lock:
                self.check()
                self.closed = True
            self.manager.update("verify", "다운로드 파일 검사 중", self.end)
            # Publish only a verified archive. Interrupted assembly leaves all parts intact.
            with staging.open("xb") as dest:
                for i, start, end in ranges:
                    with self.part(i).open("rb") as src:
                        shutil.copyfileobj(src, dest, MIB)
                        if end and src.tell() != end-start:
                            raise ValueError("다운로드 임시 파일을 확인하세요.")
            if self.digest(staging) != self.hash:
                clean = True
                raise ValueError("배포 파일이 변경되었거나 손상되었습니다. 다시 다운로드하세요.")
            staging.replace(self.target)
            clean = True
        except Exception:
            with self.lock:
                self.closed = True
                # A request can fail before returning headers. Honor a cancel
                # already accepted while the caller was waiting on that request.
                if self.cancel:
                    self.check()
            raise
        finally:
            staging.unlink(missing_ok=True)
            if clean or self.cancel:
                shutil.rmtree(self.root, ignore_errors=True)
