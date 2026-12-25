"""Bridge proxy for Watch Folder (implementation lives in compiled `safepdf_pro.watch_folder`)."""

from __future__ import annotations

from SafePDF.pro_bridge import load_pro_module

_pro_watch = load_pro_module("watch_folder")

if _pro_watch is not None:
    WatchFolderService = _pro_watch.WatchFolderService
else:
    class WatchFolderService:
        """Stub Watch Folder service when `safepdf_pro` is not installed."""

        def __init__(self, *args, **kwargs):
            pass

        def is_running(self) -> bool:
            return False

        def start(self) -> bool:
            return False

        def stop(self) -> None:
            return None
