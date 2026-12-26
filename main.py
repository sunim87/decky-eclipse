"""Decky entry point. All blocking I/O runs outside the RPC event loop."""
import asyncio
import os
import sys
import decky

sys.path.insert(0, os.path.dirname(__file__))
from eclipse import EclipseManager


class Plugin:
    async def _main(self):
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
        return await asyncio.to_thread(self.manager.downloads.status)

    async def download(self, slug, appid):
        return await asyncio.to_thread(self.manager.downloads.start, slug, appid)

    async def download_control(self, token, action):
        manager = self.manager
        return manager.download_control(token, action) or manager.downloads.control(token, action)

    async def apply(self, slug, appid, launch_before=None, allow_build_mismatch=False, owner=None):
        return await asyncio.to_thread(self.manager.apply, slug, appid, launch_before, allow_build_mismatch, owner)

    async def restore(self, appid, owner=None, revision=None):
        return await asyncio.to_thread(self.manager.restore, appid, owner, revision)

    async def launch_task(self, appid=None):
        return await asyncio.to_thread(self.manager.launch_task, appid)

    async def finish_launch(self, appid, task_id, phase):
        if not isinstance(task_id, str) or not task_id or phase not in ('install_launch_pending', 'restore_launch_pending'):
            return {'ok': False, 'error': '시작 옵션 작업을 확인할 수 없습니다.'}
        return await asyncio.to_thread(self.manager.finish_launch, appid, task_id, phase)

    async def fail_launch(self, message):
        return self.manager.fail_launch(message)

    async def read_launch_options(self, appid, account_id=None):
        from steamdata import launch_options
        if not account_id:
            return None
        return await asyncio.to_thread(launch_options, self.manager.home, str(appid), account_id)
