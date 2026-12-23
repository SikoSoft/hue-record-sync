# hue-record-sync

Sync Philips Hue lamps to a turntable using a Raspberry Pi. The Pi only *listens* to the audio; it is not in the signal path to your speakers.

```
Turntable ─► preamp ─► RCA splitter ─┬─► amp/speakers
                                     └─► USB audio interface ─► Pi ─► Hue Bridge ─► lamps
```

## Hardware

- Raspberry Pi 4 (Raspberry Pi OS), on the same network as the bridge
- USB audio interface with line-in (e.g. Behringer UCA202). The Pi has no line-in of its own.
- RCA Y-splitter after the preamp (line level, not phono level)
- Hue Bridge v2 (square) or Bridge Pro, and color lamps

## Hue setup (once)

1. In the Hue app: Settings → Entertainment areas → create an area with your lamps and place them on the layout.
2. Find the bridge IP (Hue app → Settings → Bridge, or your router).
3. Press the round button on the bridge, then within 30 s: `hue-record-sync pair <bridge-ip>`
4. `hue-record-sync areas` to confirm the area name.

## Install (Pi or Mac)

```bash
sudo apt install libportaudio2   # Pi only
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
cp config.example.toml config.toml
```

## Use

```bash
hue-record-sync devices                       # find the USB interface name
hue-record-sync run --mock                    # colored blocks in the terminal, no lamps needed
hue-record-sync run --area "Living room"      # real lamps
pytest
```

Set `[audio] device` in `config.toml` to part of the USB interface's name.

Lamps are driven per entertainment-area channel: the lowest channel follows bass, the highest follows treble, those in between follow mids. Reorder by repositioning lamps in the Hue app.

## Run on boot (Pi)

Adjust the paths and `--area` in `deploy/hue-record-sync.service`, then:

```bash
sudo cp deploy/hue-record-sync.service /etc/systemd/system/
sudo systemctl enable --now hue-record-sync
```

## Status

The audio analysis and mapping are unit-tested. Pairing and streaming (`hue.py`) have **not** been tested against real hardware yet; expect to fix small issues on first run.
