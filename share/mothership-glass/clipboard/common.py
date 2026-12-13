import hashlib
import ipaddress
import os
from pathlib import Path
import re
import ssl

LIMIT = 262144
MAX_LINE = 2097152
NETWORKS = tuple(ipaddress.IPv4Network(value) for value in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


def config_directory():
    return Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'mothership-clipboard'


def private_file(path, directory=False):
    if path.is_symlink() or not path.exists():
        raise ValueError('Pairing files are missing or unsafe.')
    information = path.stat()
    if information.st_uid != os.getuid() or information.st_mode & 0o077 or path.is_dir() != directory:
        raise ValueError('Pairing files must be owner-only files owned by this user.')


def address(value):
    parsed = ipaddress.IPv4Address(value)
    if not any(parsed in network for network in NETWORKS):
        raise ValueError('Use a private LAN IPv4 address.')
    return str(parsed)


def fingerprint(value):
    normalized = value.replace(':', '').lower()
    if not re.fullmatch('[0-9a-f]{64}', normalized):
        raise ValueError('Use the 64-digit SHA256 certificate fingerprint.')
    return normalized


def certificate_fingerprint(path):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(path.read_text())).hexdigest()


def valid_text(value):
    if not isinstance(value, str) or not value:
        return False
    try:
        return len(value.encode('utf-8')) <= LIMIT and not any(ord(character) < 32 and character not in '\t\n\r' for character in value)
    except UnicodeError:
        return False
