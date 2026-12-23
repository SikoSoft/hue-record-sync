from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Frequency band edges in Hz.
BASS = (20.0, 150.0)
MID = (150.0, 2000.0)
TREBLE = (2000.0, 12000.0)


@dataclass
class Features:
    bass: float      # 0..1 relative band energy (log-scaled)
    mid: float
    treble: float
    loudness: float  # RMS of the block
    centroid: float  # 0..1 spectral centroid on a log-frequency scale
    onset: float     # 0..1 positive spectral flux, normalized (beat-ish)


class Analyzer:
    """Turns blocks of mono audio into lighting-relevant features."""

    def __init__(self, samplerate: int, block_size: int):
        self.samplerate = samplerate
        self.window = np.hanning(block_size).astype(np.float32)
        self.freqs = np.fft.rfftfreq(block_size, 1.0 / samplerate)
        self._masks = {
            name: (self.freqs >= lo) & (self.freqs < hi)
            for name, (lo, hi) in {'bass': BASS, 'mid': MID, 'treble': TREBLE}.items()
        }
        self._prev_spectrum: np.ndarray | None = None
        # Running peaks give us automatic gain control, so volume knob
        # changes and quiet records still produce full-range lighting.
        # The floors stop hiss and crackle from being amplified to full scale.
        self._floors = {'bass': 2.0, 'mid': 2.0, 'treble': 2.0, 'flux': 8.0}
        self._peaks = dict(self._floors)

    def _normalize(self, key: str, value: float) -> float:
        peak = max(value, self._floors[key], self._peaks[key] * 0.9995)  # slow decay
        self._peaks[key] = peak
        return float(np.clip(value / peak, 0.0, 1.0))

    def process(self, block: np.ndarray) -> Features:
        """block: float32 samples in [-1, 1], shape (n,) mono."""
        loudness = float(np.sqrt(np.mean(block**2)))
        spectrum = np.abs(np.fft.rfft(block * self.window))

        bands = {
            name: float(np.sqrt(np.mean(spectrum[mask] ** 2))) if mask.any() else 0.0
            for name, mask in self._masks.items()
        }

        flux = 0.0
        if self._prev_spectrum is not None:
            diff = spectrum - self._prev_spectrum
            flux = float(np.sum(diff[diff > 0]))
        self._prev_spectrum = spectrum

        total = float(np.sum(spectrum))
        if total > 1e-9:
            centroid_hz = float(np.sum(self.freqs * spectrum) / total)
            lo, hi = np.log10(BASS[0]), np.log10(TREBLE[1])
            centroid = (np.log10(max(centroid_hz, BASS[0])) - lo) / (hi - lo)
            centroid = float(np.clip(centroid, 0.0, 1.0))
        else:
            centroid = 0.0

        return Features(
            bass=self._normalize('bass', bands['bass']),
            mid=self._normalize('mid', bands['mid']),
            treble=self._normalize('treble', bands['treble']),
            loudness=loudness,
            centroid=centroid,
            onset=self._normalize('flux', flux),
        )
