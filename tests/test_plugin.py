"""Standalone Decky RPC contracts that the file transaction tests bypass."""
import asyncio
import sys
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

with patch.dict(sys.modules, decky=SimpleNamespace(DECKY_PLUGIN_SETTINGS_DIR="settings",
                                                   DECKY_PLUGIN_RUNTIME_DIR="runtime", HOME="home")):
    import main


class PluginTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancelled_rpc_keeps_lock_until_file_write_finishes(self):
        manager = Mock()
        manager.downloads.status.return_value = {"phase": "idle"}
        started, finish = threading.Event(), threading.Event()

        def apply(*args):
            started.set()
            finish.wait(5)
            return {"ok": True}

        manager.apply.side_effect = apply
        plugin = main.Plugin()
        with patch.object(main, "EclipseManager", return_value=manager):
            await plugin._main()
        manager.downloads.resume.assert_called_once_with()
        args = ("test", "123", None, True, None, "456", "/games/test")
        task = asyncio.create_task(plugin.apply(*args))
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 3))
            task.cancel()
            await asyncio.sleep(0)
            self.assertTrue((await plugin.status())["file_busy"])
            task.cancel()
            await asyncio.sleep(0.02)
            self.assertTrue((await plugin.status())["file_busy"])
            self.assertFalse((await plugin.restore("123"))["ok"])
            manager.restore.assert_not_called()
        finally:
            finish.set()
            with self.assertRaises(asyncio.CancelledError):
                await task
        manager.apply.assert_called_once_with(*args)
        self.assertFalse((await plugin.status())["file_busy"])
        await plugin.restore("123", 42, "revision")
        manager.restore.assert_called_once_with("123", 42, "revision")
