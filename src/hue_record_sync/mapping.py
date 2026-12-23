from __future__ import annotations

import colorsys
import math

from .analysis import Features
from .config import LightsConfig, MappingConfig

RGB = tuple[int, int, int]


def _smooth(current: float, target: float, attack: float, decay: float, dt: float) -> float:
    """Exponential smoothing with a fast rise and a slow fall."""
    rate = attack if target > current else decay
    alpha = 1.0 - math.exp(-rate * dt)
    return current + (target - current) * alpha


class Mapper:
    """Maps audio features to one RGB color per light.

    Light 0 leans on bass, the last light on treble, and any lights in
    between on mids, so a stereo-ish spread falls out of lamp placement.
    """

    def __init__(self, light_count: int, mapping: MappingConfig, lights: LightsConfig):
        self.light_count = light_count
        self.mapping = mapping
        self.lights = lights
        self._levels = [0.0] * light_count
        self._hue = 0.0

    def _drive(self, index: int, f: Features) -> float:
        if self.light_count == 1:
            return 0.5 * f.bass + 0.3 * f.mid + 0.2 * f.treble
        position = index / (self.light_count - 1)  # 0 = bass-ish, 1 = treble-ish
        bass_w, treble_w = 1.0 - position, position
        mid_w = 1.0 - abs(position - 0.5) * 2.0
        total = bass_w + mid_w + treble_w
        level = (bass_w * f.bass + mid_w * f.mid + treble_w * f.treble) / total
        return min(1.0, level + 0.4 * f.onset)

    def step(self, f: Features, dt: float) -> list[RGB]:
        m, l = self.mapping, self.lights
        self._hue = (self._hue + m.hue_drift_per_second * dt) % 1.0
        base_hue = (self._hue + m.hue_from_centroid * f.centroid) % 1.0

        colors: list[RGB] = []
        for i in range(self.light_count):
            self._levels[i] = _smooth(self._levels[i], self._drive(i, f), m.attack, m.decay, dt)
            # Squaring gives more contrast between quiet and loud moments.
            level = self._levels[i] ** 2
            value = l.min_brightness + (l.max_brightness - l.min_brightness) * level
            hue = (base_hue + 0.08 * i) % 1.0  # slight hue offset per lamp
            r, g, b = colorsys.hsv_to_rgb(hue, m.saturation, value)
            colors.append((round(r * 255), round(g * 255), round(b * 255)))
        return colors

    def idle(self) -> list[RGB]:
        """Dim warm glow used when nothing is playing."""
        return [(40, 18, 4)] * self.light_count
