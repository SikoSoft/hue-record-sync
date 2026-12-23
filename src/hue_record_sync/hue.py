"""Bridge pairing and Entertainment API streaming."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import requests
import urllib3

from .mapping import RGB

# Hue bridges use a self-signed certificate.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BRIDGE_FILE = Path('bridge.json')


def pair(ip: str, button_pressed_hint: bool = True) -> dict:
    """Register with the bridge. The bridge's link button must have been pressed in the last 30 s."""
    resp = requests.post(
        f'https://{ip}/api',
        json={'devicetype': 'hue-record-sync#pi', 'generateclientkey': True},
        verify=False,
        timeout=10,
    ).json()[0]
    if 'error' in resp:
        raise SystemExit(f"Pairing failed: {resp['error'].get('description')} "
                         '(press the round button on the bridge, then retry within 30 s)')
    creds = resp['success']

    headers = {'hue-application-key': creds['username']}
    cfg = requests.get(f'https://{ip}/api/{creds["username"]}/config', verify=False, timeout=10).json()
    auth = requests.get(f'https://{ip}/auth/v1', headers=headers, verify=False, timeout=10)
    resources = requests.get(f'https://{ip}/clip/v2/resource/bridge', headers=headers,
                             verify=False, timeout=10).json()['data'][0]

    data = {
        'ip': ip,
        'username': creds['username'],
        'clientkey': creds['clientkey'],
        'hue_app_id': auth.headers['hue-application-id'],
        'bridge_id': cfg['bridgeid'],
        'bridge_rid': resources['id'],
        'name': cfg.get('name', 'Hue Bridge'),
        'swversion': int(cfg['swversion']),
    }
    BRIDGE_FILE.write_text(json.dumps(data, indent=2))
    BRIDGE_FILE.chmod(0o600)
    return data


def load_bridge_file() -> dict:
    if not BRIDGE_FILE.exists():
        raise SystemExit('No bridge.json found. Run `hue-record-sync pair <bridge-ip>` first.')
    return json.loads(BRIDGE_FILE.read_text())


def _make_bridge(data: dict):
    from hue_entertainment_pykit import create_bridge

    return create_bridge(
        identification=data['bridge_id'],
        rid=data['bridge_rid'],
        ip_address=data['ip'],
        swversion=data['swversion'],
        username=data['username'],
        hue_app_id=data['hue_app_id'],
        clientkey=data['clientkey'],
        name=data['name'],
    )


def list_areas() -> list[tuple[str, str, int]]:
    """Returns (id, name, channel count) for each entertainment area."""
    from hue_entertainment_pykit import Entertainment

    configs = Entertainment(_make_bridge(load_bridge_file())).get_entertainment_configs()
    return [(c.id, c.name, len(c.channels)) for c in configs.values()]


class HueStreamer:
    """Streams one RGB color per entertainment channel (i.e. per lamp position)."""

    def __init__(self, area_name: str):
        from hue_entertainment_pykit import Entertainment, Streaming

        # The library logs every color update at INFO; that's far too noisy at 30 fps.
        logging.getLogger('hue_entertainment_pykit').setLevel(logging.WARNING)

        bridge = _make_bridge(load_bridge_file())
        service = Entertainment(bridge)
        configs = service.get_entertainment_configs()
        matches = [c for c in configs.values() if c.name == area_name]
        if not matches:
            names = ', '.join(repr(c.name) for c in configs.values()) or 'none'
            raise SystemExit(f'Entertainment area {area_name!r} not found. Available: {names}')
        self.config = matches[0]
        self.channel_ids = sorted(ch.channel_id for ch in self.config.channels)
        self._streaming = Streaming(bridge, self.config, service.get_ent_conf_repo())

    @property
    def light_count(self) -> int:
        return len(self.channel_ids)

    def start(self):
        self._streaming.start_stream()
        self._streaming.set_color_space('rgb')

    def send(self, colors: list[RGB]):
        for channel_id, (r, g, b) in zip(self.channel_ids, colors):
            self._streaming.set_input((int(r), int(g), int(b), channel_id))

    def stop(self):
        self._streaming.stop_stream()
