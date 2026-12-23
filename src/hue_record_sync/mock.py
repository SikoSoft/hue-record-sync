"""Terminal stand-in for the lamps, so the mapping can be tuned without a bridge."""
from __future__ import annotations

import sys

from .mapping import RGB


class MockStreamer:
    def __init__(self, light_count: int = 3):
        self.light_count = light_count

    def start(self):
        pass

    def send(self, colors: list[RGB]):
        cells = ''.join(f'\x1b[48;2;{r};{g};{b}m      \x1b[0m ' for r, g, b in colors)
        sys.stdout.write(f'\r{cells}')
        sys.stdout.flush()

    def stop(self):
        sys.stdout.write('\n')
