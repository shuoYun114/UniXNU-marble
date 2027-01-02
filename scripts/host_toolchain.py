"""Cross-platform host compiler, OpenSSL and libusb discovery helpers."""
import ctypes.util
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


def host_tool(name: str) -> list[str]:
    if sys.platform == 'darwin' and shutil.which('xcrun'):
        return ['xcrun', name]
    resolved = shutil.which(name)
    if not resolved:
        raise FileNotFoundError(f'Missing host tool: {name}')
    return [resolved]


def host_cc() -> list[str]:
    return host_tool('clang')


def host_cxx() -> list[str]:
    return host_tool('clang++')


def openssl_flags() -> list[str]:
    if shutil.which('pkg-config'):
        probe = subprocess.run(['pkg-config', '--cflags', '--libs', 'libcrypto'],
                               capture_output=True, text=True)
        if probe.returncode == 0 and probe.stdout.strip():
            return shlex.split(probe.stdout)
    homebrew = Path('/opt/homebrew')
    if (homebrew / 'include').is_dir():
        return ['-I', str(homebrew / 'include'), f'-L{homebrew / "lib"}', '-lcrypto']
    return ['-lcrypto']


def find_libusb() -> str:
    found = ctypes.util.find_library('usb-1.0')
    if found:
        return found
    homebrew = Path('/opt/homebrew/lib/libusb-1.0.dylib')
    if homebrew.is_file():
        return str(homebrew)
    return '/opt/homebrew/lib/libusb-1.0.dylib' if sys.platform == 'darwin' else 'libusb-1.0.so.0'
