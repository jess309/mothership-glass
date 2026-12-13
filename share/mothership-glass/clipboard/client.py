import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import resource
import selectors
import signal
import socket
import ssl
import subprocess
import sys
import time

from common import MAX_LINE, address, config_directory, fingerprint, private_file, valid_text


def connect(config, directory):
    host = address(config['host'])
    pin = bytes.fromhex(fingerprint(config['server_sha256']))
    port = config.get('port', 48738)
    if not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError('Invalid port.')
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    context.load_cert_chain(directory / 'client.pem', directory / 'client.key')
    raw = socket.create_connection((host, port), timeout=4)
    secure = None
    try:
        secure = context.wrap_socket(raw)
        if not hmac.compare_digest(hashlib.sha256(secure.getpeercert(binary_form=True)).digest(), pin):
            raise ssl.SSLError('Server certificate fingerprint mismatch.')
        secure.settimeout(10)
        return secure
    except BaseException:
        (secure if secure is not None else raw).close()
        raise


def exchange(stream, operation, **fields):
    message = json.dumps(dict(op=operation, **fields), ensure_ascii=True, separators=(',', ':')).encode('utf-8') + b'\n'
    if len(message) > MAX_LINE:
        raise ValueError('Request too large.')
    stream.write(message)
    stream.flush()
    line = stream.readline(MAX_LINE + 1)
    if not line.endswith(b'\n') or len(line) > MAX_LINE:
        raise ConnectionError('Invalid response framing.')
    response = json.loads(line.decode('utf-8'))
    states = {'ping': {'pong'}, 'set': {'ok', 'locked'}, 'poll': {'idle', 'locked', 'text'}}
    if not isinstance(response, dict) or response.get('state') not in states[operation]:
        raise ValueError('Invalid response state.')
    if response['state'] == 'text' and not valid_text(response.get('text')):
        raise ValueError('Invalid response text.')
    return response


class Watch:
    def __init__(self, capture_command=None):
        command = capture_command or [sys.executable, '-B', str(Path(__file__).with_name('capture.py'))]
        self.process = subprocess.Popen(['wl-paste', '--type', 'text', '--watch', *command], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.events = selectors.DefaultSelector()
        self.events.register(self.process.stdout, selectors.EVENT_READ)
        self.buffer = b''
        self.baseline = False

    def read(self, timeout):
        if b'\n' not in self.buffer and not self.events.select(max(0, timeout)):
            return False, None
        while b'\n' not in self.buffer:
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk or len(self.buffer) + len(chunk) > MAX_LINE:
                raise ConnectionError('Wayland clipboard watcher stopped.')
            self.buffer += chunk
        line, self.buffer = self.buffer.split(b'\n', 1)
        try:
            text = base64.b64decode(line, validate=True).decode('utf-8')
        except (ValueError, UnicodeError):
            text = None
        if not self.baseline:
            self.baseline = True
            return False, None
        return True, text if valid_text(text) else None

    def latest(self, timeout):
        changed, text = self.read(timeout)
        while b'\n' in self.buffer or self.events.select(0):
            newest_changed, newest_text = self.read(0)
            if newest_changed:
                changed, text = newest_changed, newest_text
        return changed, text

    def pending(self):
        return bool(self.buffer or self.events.select(0))

    def close(self):
        self.events.close()
        self.process.terminate()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()


def write_text(text):
    subprocess.run(['wl-copy', '--type', 'text/plain;charset=utf-8'], input=text.encode('utf-8'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, check=True)


def status(message):
    target = os.environ.get('NOTIFY_SOCKET')
    if not target:
        return
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notification:
            notification.setblocking(False)
            notification.sendto(('STATUS=' + message).encode('utf-8'), '\0' + target[1:] if target.startswith('@') else target)
    except OSError:
        pass


def sync_session(stream, watch, guard, writer=write_text, clock=time.monotonic):
    if not guard.unlocked():
        return
    epoch = guard.epoch
    watch.latest(0.45)
    response = exchange(stream, 'poll')
    paused = response['state'] == 'locked'
    echo = None
    due = clock() + 0.8
    while True:
        changed, text = watch.latest(min(0.2, max(0, due - clock())))
        if not guard.unlocked() or guard.epoch != epoch:
            return
        digest = hashlib.sha256(text.encode('utf-8')).digest() if valid_text(text) else None
        if changed and digest is not None and not paused and digest != echo:
            reply = exchange(stream, 'set', text=text)
            paused = reply['state'] == 'locked'
        if changed:
            echo = None
        if clock() < due:
            continue
        response = exchange(stream, 'poll')
        due = clock() + 0.8
        was_paused = paused
        paused = response['state'] == 'locked'
        if was_paused and not paused:
            watch.latest(0)
        if response['state'] == 'text' and not was_paused and guard.unlocked() and guard.epoch == epoch and not watch.pending():
            echo = hashlib.sha256(response['text'].encode('utf-8')).digest()
            writer(response['text'])
        status('Mac is locked or asleep' if paused else 'Connected to paired Mac')


def run(config, directory):
    from session import SessionGuard
    guard = SessionGuard()
    delay = 1
    try:
        while True:
            try:
                if not guard.unlocked():
                    status('Paused: local session locked or unavailable')
                    time.sleep(1)
                    continue
                with connect(config, directory) as secure, secure.makefile('rwb') as stream:
                    exchange(stream, 'ping')
                    delay = 1
                    watch = Watch()
                    try:
                        sync_session(stream, watch, guard)
                    finally:
                        watch.close()
            except Exception:
                status('Waiting for paired Mac or local session')
                time.sleep(delay)
                delay = min(12, delay * 2)
    finally:
        guard.close()


def terminate(signum, frame):
    raise SystemExit(0)


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGTERM, terminate)
    directory = config_directory()
    private_file(directory, directory=True)
    for name in ('peer.json', 'client.pem', 'client.key'):
        private_file(directory / name)
    run(json.loads((directory / 'peer.json').read_text()), directory)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)
