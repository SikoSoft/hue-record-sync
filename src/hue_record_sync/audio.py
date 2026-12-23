from __future__ import annotations

import queue

import numpy as np
import sounddevice as sd

from .config import AudioConfig


def list_devices() -> str:
    return str(sd.query_devices())


def _resolve_device(name: str) -> int | None:
    if not name:
        return None
    for index, dev in enumerate(sd.query_devices()):
        if name.lower() in dev['name'].lower() and dev['max_input_channels'] > 0:
            return index
    raise SystemExit(f'No input device matching {name!r}. Run `hue-record-sync devices`.')


class AudioSource:
    """Yields mono float32 blocks from an input device."""

    def __init__(self, cfg: AudioConfig):
        self.cfg = cfg
        self._queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=64)
        device = _resolve_device(cfg.device)
        info = sd.query_devices(device, 'input')
        self._stream = sd.InputStream(
            device=device,
            channels=min(2, info['max_input_channels']),
            samplerate=cfg.samplerate,
            blocksize=cfg.block_size,
            dtype='float32',
            callback=self._callback,
        )

    def _callback(self, indata, frames, time, status):
        try:
            self._queue.put_nowait(indata.mean(axis=1).copy())
        except queue.Full:
            pass  # drop blocks rather than build up latency

    def __enter__(self):
        self._stream.start()
        return self

    def __exit__(self, *exc):
        self._stream.stop()
        self._stream.close()

    def blocks(self):
        while True:
            yield self._queue.get()
