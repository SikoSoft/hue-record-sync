from __future__ import annotations

import time

from .analysis import Analyzer
from .audio import AudioSource
from .config import Config
from .mapping import Mapper


def run(config: Config, streamer) -> None:
    """Capture audio, analyze, and push colors to the streamer until interrupted."""
    analyzer = Analyzer(config.audio.samplerate, config.audio.block_size)
    mapper = Mapper(streamer.light_count, config.mapping, config.lights)
    frame_interval = 1.0 / config.lights.fps

    streamer.start()
    last_frame = time.monotonic()
    last_sound = time.monotonic()
    features = None
    try:
        with AudioSource(config.audio) as source:
            for block in source.blocks():
                features = analyzer.process(block)
                now = time.monotonic()
                if features.loudness > config.audio.silence_threshold:
                    last_sound = now

                if now - last_frame < frame_interval:
                    continue
                dt, last_frame = now - last_frame, now

                if now - last_sound > config.audio.silence_seconds:
                    streamer.send(mapper.idle())
                else:
                    streamer.send(mapper.step(features, dt))
    except KeyboardInterrupt:
        pass
    finally:
        streamer.stop()
