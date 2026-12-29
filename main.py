"""Decky entry point. All blocking I/O runs outside the RPC event loop."""
import asyncio
import os
import sys
import decky

sys.path.insert(0, os.path.dirname(__file__))
from eclipse import EclipseManager


class Plugin:
    async def _main(self):
        self._file_lock = asyncio.Lock()
        self.manager = EclipseManager(os.path.dirname(__file__), decky.DECKY_PLUGIN_SETTINGS_DIR,
                                      decky.DECKY_PLUGIN_RUNTIME_DIR, getattr(decky, "DECKY_USER_HOME", None) or decky.HOME)
        await asyncio.to_thread(self.manager.downloads.resume)

    async def _unload(self):
        pass

    async def catalog(self, refresh=False):
        return await asyncio.to_thread(self.manager.catalog, refresh)

    async def games(self):
        return await asyncio.to_thread(self.manager.games)

    async def status(self):
        busy = self._file_lock.locked()
        state = await asyncio.to_thread(self.manager.downloads.status)
        return dict(state, file_busy=busy or self._file_lock.locked())

    async def download(self, slug, appid):
        return await asyncio.to_thread(self.manager.downloads.start, slug, appid)

    async def download_control(self, token, action):
        manager = self.manager
        return manager.download_control(token, action) or manager.downloads.control(token, action)

    async def _change_mod(self, action, *args):
        if self._file_lock.locked():
            return {'ok': False, 'error': '다른 작업이 진행 중입니다.'}
        async with self._file_lock:
            # Cancelling the RPC does not stop the file writer.
            worker = asyncio.create_task(asyncio.to_thread(action, *args))
            try:
                return await asyncio.shield(worker)
            except asyncio.CancelledError:
                # Closing the panel and then unloading Decky can cancel twice.
                while not worker.done():
                    try:
                        await asyncio.shield(worker)
                    except asyncio.CancelledError:
                        continue
                raise

    async def apply(self, slug, appid, launch_before=None, allow_build_mismatch=False, owner=None,
                    expected_build=None, expected_path=None):
        return await self._change_mod(self.manager.apply, slug, appid, launch_before, allow_build_mismatch,
                                      owner, expected_build, expected_path)

    async def restore(self, appid, owner=None, revision=None):
        return await self._change_mod(self.manager.restore, appid, owner, revision)

    async def launch_task(self, appid=None):
        return await asyncio.to_thread(self.manager.launch_task, appid)

    async def finish_launch(self, appid, task_id, phase):
        if not isinstance(task_id, str) or not task_id or phase not in ('install_launch_pending', 'restore_launch_pending'):
            return {'ok': False, 'error': '시작 옵션 작업을 확인할 수 없습니다.'}
        return await asyncio.to_thread(self.manager.finish_launch, appid, task_id, phase)

    async def fail_launch(self, message, appid=None, task_id=None):
        return await asyncio.to_thread(self.manager.fail_launch, message, appid, task_id)

    async def read_launch_options(self, appid, account_id=None):
        from steamdata import launch_options
        if not account_id:
            return None
        return await asyncio.to_thread(launch_options, self.manager.home, str(appid), account_id)
