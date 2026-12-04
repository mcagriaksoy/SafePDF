"""
Watch Folder background service for SafePDF Pro/B2B.

Monitors a local directory for newly dropped PDF files and automatically
compresses them into a `processed/` subfolder 100% locally.
"""

from __future__ import annotations

import os
import threading
from typing import Callable, Optional, Set


class WatchFolderService:
    """Polls a local folder and auto-processes newly added PDF files."""

    def __init__(
        self,
        pdf_ops,
        folder_path: str,
        quality: str = "medium",
        poll_interval: float = 2.0,
        status_callback: Optional[Callable[[str], None]] = None,
    ):
        self.pdf_ops = pdf_ops
        self.folder_path = os.path.abspath(folder_path)
        self.quality = quality
        self.poll_interval = poll_interval
        self.status_callback = status_callback
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._processed: Set[str] = set()

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and not self._stop_event.is_set()

    def start(self) -> bool:
        """Start watching the target folder in a daemon thread."""
        if not os.path.isdir(self.folder_path):
            return False
        if self.is_running():
            return True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        """Signal the watch loop to stop and wait briefly."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _emit(self, msg: str) -> None:
        if self.status_callback:
            try:
                self.status_callback(msg)
            except Exception:
                pass

    def process_once(self) -> int:
        """Scan folder once and compress any unseen PDFs. Returns count processed."""
        if not os.path.isdir(self.folder_path):
            return 0
        output_dir = os.path.join(self.folder_path, "processed")
        os.makedirs(output_dir, exist_ok=True)
        count = 0

        for fname in sorted(os.listdir(self.folder_path)):
            if self._stop_event.is_set():
                break
            if not fname.lower().endswith(".pdf"):
                continue
            src_path = os.path.join(self.folder_path, fname)
            if not os.path.isfile(src_path) or src_path in self._processed:
                continue

            stem = os.path.splitext(fname)[0]
            dst_path = os.path.join(output_dir, f"{stem}_compressed.pdf")
            ok, _ = self.pdf_ops.compress_pdf(src_path, dst_path, self.quality)
            self._processed.add(src_path)
            if ok:
                count += 1
                self._emit(f"Watch Folder processed: {fname}")
        return count

    def _run_loop(self) -> None:
        self._emit(f"Watching folder: {self.folder_path}")
        while not self._stop_event.is_set():
            try:
                self.process_once()
            except Exception:
                pass
            self._stop_event.wait(self.poll_interval)
