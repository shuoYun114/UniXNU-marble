"""One board, one installed system and one development image."""
import hashlib
import json
import os
from pathlib import Path
import tomllib

DEVICE = Path(__file__).resolve().parents[1]
# Keep the workspace launcher compatible while supporting an independent clone.
WORKSPACE = DEVICE.parents[1] if (DEVICE.parent.name == 'work' and
    (DEVICE.parents[1] / 'marble').resolve() == (DEVICE / 'marble').resolve()) else DEVICE
DEFAULT_ROOT = DEVICE / 'out' if WORKSPACE == DEVICE else WORKSPACE / 'outputs/UniXNU_marble'
ROOT = Path(os.environ.get('MARBLE_OUTPUT', DEFAULT_ROOT)).expanduser().resolve()
INPUTS = Path(os.environ.get('MARBLE_INPUTS', ROOT / 'inputs')).expanduser().resolve()
BUILD = ROOT / 'build'
OUTPUT = ROOT / 'development'
SDK = INPUTS / 'sdk'
PROFILE = DEVICE / 'profiles/os/kernel'
BOARD = tomllib.loads((DEVICE / 'board.toml').read_text())
PAGE_SIZE = int(os.environ.get('UNIXNU_PAGE_SIZE') or BOARD.get('arch', {}).get('page_size', 16384))
if PAGE_SIZE != 16384:
    raise ValueError(f'Only 16384-byte PAGE_SIZE is supported (got {PAGE_SIZE})')
_DEFAULT_XNU_16K = (INPUTS / 'xnu-16k'
                    if (INPUTS / 'xnu-16k').exists() or not (BUILD / 'xnu-16k').exists()
                    else BUILD / 'xnu-16k')
XNU_16K_DIR = Path(os.environ.get('MARBLE_XNU_16K', _DEFAULT_XNU_16K)).expanduser().resolve()
STORAGE = DEVICE / 'profiles/storage.json'
SYSTEM = json.loads((DEVICE / 'profiles/system.json').read_text())
KERNEL = tomllib.loads((PROFILE / 'profile.toml').read_text())
DEPLOYMENT_TARGET = KERNEL['ipsw']['version']
IOS_TARGET = 'arm64e-apple-ios' + DEPLOYMENT_TARGET
OS_VOLUME = INPUTS / 'system/os'
DYLD_CACHE = INPUTS / 'system/cryptex/System/Library/Caches/com.apple.dyld'
IMAGE = 'marble.img'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n')


def storage():
    board = json.loads((INPUTS / 'board.json').read_text())
    spec = json.loads(STORAGE.read_text())
    if (board['storage_profile_sha256'] != digest(STORAGE)
            or board['data_logical_bytes'] != spec['data_logical_bytes']
            or board['data_uuid'].upper() != spec['data_volume_uuid'].upper()):
        raise ValueError('Data identity differs from the installed storage profile')
    return spec
