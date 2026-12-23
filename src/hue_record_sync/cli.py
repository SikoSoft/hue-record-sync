from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(prog='hue-record-sync')
    parser.add_argument('--config', type=Path, default=None, help='path to config.toml')
    sub = parser.add_subparsers(dest='command', required=True)

    sub.add_parser('devices', help='list audio input devices')

    p_pair = sub.add_parser('pair', help='pair with a Hue bridge (press its link button first)')
    p_pair.add_argument('ip')

    sub.add_parser('areas', help='list entertainment areas on the bridge')

    p_run = sub.add_parser('run', help='stream lights in sync with the audio input')
    p_run.add_argument('--area', help='entertainment area name (required unless --mock)')
    p_run.add_argument('--mock', action='store_true', help='draw colors in the terminal instead')
    p_run.add_argument('--mock-lights', type=int, default=3)

    args = parser.parse_args()

    if args.command == 'devices':
        from .audio import list_devices
        print(list_devices())
    elif args.command == 'pair':
        from .hue import pair
        data = pair(args.ip)
        print(f"Paired with {data['name']} ({data['bridge_id']}). Saved to bridge.json.")
    elif args.command == 'areas':
        from .hue import list_areas
        for area_id, name, channels in list_areas():
            print(f'{name!r}  ({channels} lights)  id={area_id}')
    elif args.command == 'run':
        from .engine import run
        if args.mock:
            from .mock import MockStreamer
            streamer = MockStreamer(args.mock_lights)
        else:
            if not args.area:
                parser.error('--area is required unless --mock is set')
            from .hue import HueStreamer
            streamer = HueStreamer(args.area)
        run(load_config(args.config), streamer)


if __name__ == '__main__':
    main()
