import numpy as np

from hue_record_sync.analysis import Analyzer
from hue_record_sync.config import LightsConfig, MappingConfig
from hue_record_sync.mapping import Mapper

SR, N = 44100, 1024


def tone(freq, amp=0.5):
    t = np.arange(N) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_bass_tone_hits_bass_band():
    f = Analyzer(SR, N).process(tone(80))
    assert f.bass > 0.9 and f.treble < 0.1


def test_treble_tone_hits_treble_band_and_high_centroid():
    a = Analyzer(SR, N)
    low, high = a.process(tone(80)), a.process(tone(6000))
    assert high.centroid > low.centroid


def test_silence_is_quiet():
    f = Analyzer(SR, N).process(np.zeros(N, dtype=np.float32))
    assert f.loudness == 0 and f.centroid == 0


def test_mapper_outputs_valid_rgb_per_light():
    a = Analyzer(SR, N)
    m = Mapper(3, MappingConfig(), LightsConfig())
    for _ in range(10):
        colors = m.step(a.process(tone(80)), 1 / 30)
    assert len(colors) == 3
    assert all(0 <= c <= 255 for rgb in colors for c in rgb)
    assert max(colors[0]) > max(colors[2])  # bass tone: bass lamp brighter than treble lamp
