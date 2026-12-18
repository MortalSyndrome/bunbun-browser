"""Download handling for BunBunGo."""
import os
import time

from PyQt6.QtCore import QObject, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest

_STATE = QWebEngineDownloadRequest.DownloadState


class DownloadItem:
    def __init__(self, request, did):
        self.request = request
        self.id = did
        self.url = request.url().toString()
        self.name = request.downloadFileName()
        self.path = os.path.join(request.downloadDirectory(), self.name)
        self.received = request.receivedBytes()
        self.total = request.totalBytes()
        self.state = "downloading"
        self.started = time.time()
        self._samples = [(time.time(), self.received)]

    @property
    def is_active(self):
        return self.state == "downloading"

    @property
    def is_finished(self):
        return self.state == "completed"

    def progress(self):
        if self.total and self.total > 0:
            return max(0.0, min(1.0, self.received / self.total))
        return 0.0

    def speed(self):
        now = time.time()
        self._samples = [(t, b) for t, b in self._samples if now - t < 4.0]
        self._samples.append((now, self.received))
        if len(self._samples) < 2:
            return 0.0
        t0, b0 = self._samples[0]
        t1, b1 = self._samples[-1]
        if t1 - t0 <= 0.05:
            return 0.0
        return max(0.0, (b1 - b0) / (t1 - t0))


def human_size(n):
    if n is None or n < 0:
        return "—"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(n)} {unit}"
            return f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"


def human_speed(bps):
    if bps <= 0:
        return ""
    return human_size(bps) + "/s"


class DownloadManager(QObject):
    itemChanged = pyqtSignal(object)
    listChanged = pyqtSignal()

    def __init__(self, profile, store, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.store = store
        self.items = []
        self._next_id = 1
        profile.downloadRequested.connect(self._on_requested)

    def _unique_name(self, directory, name):
        name = os.path.basename(name) or "download"
        base, ext = os.path.splitext(name)
        candidate = name
        i = 1
        while os.path.exists(os.path.join(directory, candidate)):
            candidate = f"{base} ({i}){ext}"
            i += 1
        return candidate

    def _on_requested(self, request):
        directory = os.path.abspath(os.path.expanduser(self.store.get("download_dir") or "~/Downloads"))
        try:
            os.makedirs(directory, exist_ok=True)
        except OSError:
            pass
        request.setDownloadDirectory(directory)
        suggested = request.suggestedFileName() or request.downloadFileName() or "download"
        name = self._unique_name(directory, suggested)
        request.setDownloadFileName(name)
        item = DownloadItem(request, self._next_id)
        self._next_id += 1
        request.accept()
        self.items.insert(0, item)
        request.receivedBytesChanged.connect(lambda _value=0, it=item: self._on_progress(it))
        request.totalBytesChanged.connect(lambda _value=0, it=item: self._on_progress(it))
        request.stateChanged.connect(lambda st=0, it=item: self._on_state(it, st))
        self.itemChanged.emit(item)
        self.listChanged.emit()

    def _on_progress(self, item):
        if not item.is_active:
            return
        item.received = item.request.receivedBytes()
        item.total = item.request.totalBytes()
        item.speed()
        self.itemChanged.emit(item)

    def _on_state(self, item, state):
        if state == _STATE.DownloadCompleted:
            item.state = "completed"
            item.received = item.total or item.request.receivedBytes()
        elif state == _STATE.DownloadCancelled:
            item.state = "cancelled"
        elif state == _STATE.DownloadInterrupted:
            item.state = "interrupted"
        elif state == _STATE.DownloadInProgress:
            item.state = "downloading"
        self.itemChanged.emit(item)
        self.listChanged.emit()

    def cancel(self, item):
        try:
            item.request.cancel()
        except Exception:
            pass

    def remove(self, item):
        if item.is_active:
            self.cancel(item)
        if item in self.items:
            self.items.remove(item)
            self.listChanged.emit()

    def clear_finished(self):
        before = len(self.items)
        self.items = [i for i in self.items if i.is_active]
        if len(self.items) != before:
            self.listChanged.emit()

    def open_file(self, item):
        if os.path.exists(item.path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(item.path))

    def reveal(self, item):
        folder = os.path.dirname(item.path)
        if os.path.isdir(folder):
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
