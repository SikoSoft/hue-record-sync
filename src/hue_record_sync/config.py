from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass
class AudioConfig:
    device: str = ''
    samplerate: int = 44100
    block_size: int = 1024
    silence_threshold: float = 0.003
    silence_seconds: float = 4.0


@dataclass
class LightsConfig:
    fps: int = 30
    max_brightness: float = 1.0
    min_brightness: float = 0.04


@dataclass
class MappingConfig:
    attack: float = 30.0
    decay: float = 4.0
    hue_drift_per_second: float = 0.01
    hue_from_centroid: float = 0.35
    saturation: float = 0.9


@dataclass
class Config:
    audio: AudioConfig = field(default_factory=AudioConfig)
    lights: LightsConfig = field(default_factory=LightsConfig)
    mapping: MappingConfig = field(default_factory=MappingConfig)


def _fill(section, data: dict):
    names = {f.name for f in fields(section)}
    unknown = set(data) - names
    if unknown:
        raise ValueError(f'Unknown config keys: {sorted(unknown)}')
    for key, value in data.items():
        setattr(section, key, value)
    return section


def load_config(path: Path | None = None) -> Config:
    config = Config()
    path = path or Path('config.toml')
    if not path.exists():
        return config
    data = tomllib.loads(path.read_text())
    for name in ('audio', 'lights', 'mapping'):
        _fill(getattr(config, name), data.get(name, {}))
    return config
