import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from common import address, certificate_fingerprint, config_directory, fingerprint, private_file

SERVICE = 'mothership-clipboard.service'


def initialize(directory):
    if directory.exists() or directory.is_symlink():
        raise ValueError('A pairing directory already exists. Credentials were not replaced.')
    openssl = shutil.which('openssl')
    if not openssl:
        raise ValueError('Install OpenSSL 3 or newer.')
    version = subprocess.check_output([openssl, 'version'], text=True)
    match = re.match(r'^OpenSSL ([0-9]+)\.', version)
    if not match or int(match.group(1)) < 3:
        raise ValueError('Install OpenSSL 3 or newer.')
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.mothership-clipboard-', dir=directory.parent) as temporary:
        stage = Path(temporary)
        stage.chmod(0o700)
        subprocess.run([
            openssl, 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes', '-sha256', '-days', '730', '-subj', '/CN=mothership-clipboard-linux',
            '-addext', 'basicConstraints=critical,CA:FALSE', '-addext', 'keyUsage=critical,digitalSignature', '-addext', 'extendedKeyUsage=clientAuth',
            '-keyout', str(stage / 'client.key'), '-out', str(stage / 'client.pem')
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for path in stage.iterdir():
            path.chmod(0o600)
        os.rename(stage, directory)


def identity(directory):
    private_file(directory, directory=True)
    private_file(directory / 'client.pem')
    return {'client_certificate': str(directory / 'client.pem'), 'client_sha256': certificate_fingerprint(directory / 'client.pem')}


def configure(directory, host, pin, port):
    private_file(directory, directory=True)
    private_file(directory / 'client.key')
    if not 1024 <= port <= 65535:
        raise ValueError('Use a TCP port from 1024 through 65535.')
    config = {'host': address(host), 'server_sha256': fingerprint(pin), 'port': port}
    with tempfile.NamedTemporaryFile(mode='w', prefix='.peer-', dir=directory, delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(config, output)
            output.write('\n')
            output.flush()
            os.fchmod(output.fileno(), 0o600)
            os.replace(temporary, directory / 'peer.json')
        finally:
            temporary.unlink(missing_ok=True)


def export_certificate(directory, destination):
    private_file(directory / 'client.pem')
    with destination.open('xb') as output:
        output.write((directory / 'client.pem').read_bytes())
    destination.chmod(0o600)


def systemctl(*arguments, check=True):
    return subprocess.run(['systemctl', '--user', *arguments], check=check)


def main():
    parser = argparse.ArgumentParser(prog='mothership-clipboard', description='Optional, paired text clipboard sync between Plasma Wayland and a Mac. Nothing starts until you run start.')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init', help='generate private per-user client credentials; do not start')
    commands.add_parser('identity', help='show the public certificate path and fingerprint')
    export = commands.add_parser('export-client', help='copy only the public certificate for pairing')
    export.add_argument('--output', required=True, type=Path)
    pairing = commands.add_parser('configure', help='save the verified Mac address and certificate fingerprint; do not start')
    pairing.add_argument('--host', required=True)
    pairing.add_argument('--server-sha256', required=True)
    pairing.add_argument('--port', type=int, default=48738)
    for operation in ('start', 'stop', 'status', 'ping'):
        commands.add_parser(operation)
    arguments = parser.parse_args()
    os.umask(0o077)
    directory = config_directory()
    try:
        if os.getuid() == 0:
            raise ValueError('Run as your regular graphical desktop user, not root.')
        if arguments.command == 'init':
            initialize(directory)
            print(json.dumps(identity(directory), indent=2))
            print('Prepared only. Verify fingerprints and configure the Mac before enabling either service.')
        elif arguments.command == 'identity':
            print(json.dumps(identity(directory), indent=2))
        elif arguments.command == 'export-client':
            export_certificate(directory, arguments.output)
            print('Public client certificate exported. The private key remains local.')
        elif arguments.command == 'configure':
            active = subprocess.run(['systemctl', '--user', 'is-active', '--quiet', SERVICE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if active:
                raise ValueError('Stop clipboard syncing before changing its pairing.')
            configure(directory, arguments.host, arguments.server_sha256, arguments.port)
            print('Pairing saved. Clipboard sync remains disabled until start.')
        elif arguments.command == 'start':
            fragment = subprocess.check_output(['systemctl', '--user', 'show', SERVICE, '--property=FragmentPath', '--value'], text=True).strip()
            if Path(fragment).resolve() != Path('/usr/lib/systemd/user/mothership-clipboard.service').resolve():
                raise ValueError('An existing user service overrides the packaged companion. Review that service before enabling this pairing.')
            for name in ('client.key', 'client.pem', 'peer.json'):
                private_file(directory / name)
            for executable in ('wl-paste', 'wl-copy'):
                if not shutil.which(executable):
                    raise ValueError('Install wl-clipboard before starting clipboard sync.')
            from session import session_snapshot
            from gi.repository import GLib
            if not os.environ.get('WAYLAND_DISPLAY') or not session_snapshot()[0]:
                raise ValueError('Start from an unlocked local Plasma Wayland graphical session.')
            environment_names = [name for name in ('WAYLAND_DISPLAY', 'XDG_CURRENT_DESKTOP', 'XDG_SESSION_TYPE', 'XDG_CONFIG_HOME') if name in os.environ]
            systemctl('import-environment', *environment_names)
            systemctl('enable', '--now', SERVICE)
        elif arguments.command == 'stop':
            systemctl('disable', '--now', SERVICE)
            print('Stopped; automatic startup disabled. Pairing credentials are retained.')
        elif arguments.command == 'status':
            systemctl('show', SERVICE, '--property=ActiveState,SubState,UnitFileState,StatusText', check=False)
        else:
            from client import connect, exchange
            private_file(directory, directory=True)
            for name in ('client.key', 'client.pem', 'peer.json'):
                private_file(directory / name)
            config = json.loads((directory / 'peer.json').read_text())
            with connect(config, directory) as connection, connection.makefile('rwb') as stream:
                exchange(stream, 'ping')
            print('Pinned mutual TLS and application ping verified; clipboard untouched.')
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Clipboard setup failed: {error}\n')


if __name__ == '__main__':
    main()
