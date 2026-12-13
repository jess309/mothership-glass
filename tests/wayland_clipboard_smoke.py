import base64
import os
from pathlib import Path
import subprocess
import sys
import time

module = Path(__file__).resolve().parents[1] / 'share/mothership-glass/clipboard'
sys.path.insert(0, str(module))
import client
import capture


def main():
    if '--capture' in sys.argv:
        data = capture.capture(sys.stdin.buffer, os.environ, lambda: True, lambda: subprocess.check_output(['wl-paste', '--list-types'], timeout=2).decode())
        sys.stdout.buffer.write(base64.b64encode(data) + b'\n')
        return
    if os.environ.get('WAYLAND_DISPLAY') != 'mothership-clipboard-test':
        raise SystemExit('This test must run in the isolated test compositor.')
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    if not (runtime / 'compositor.log').exists():
        raise SystemExit('Isolated runtime guard failed.')
    client.write_text('baseline synthetic fixture')
    watch = client.Watch([sys.executable, '-B', str(Path(__file__).resolve()), '--capture'])
    try:
        deadline = time.monotonic() + 5
        while not watch.baseline and time.monotonic() < deadline:
            changed, text = watch.latest(0.2)
            assert not changed
        assert watch.baseline, 'No initial selection offered by the compositor'
        client.write_text('fresh synthetic fixture')
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            changed, text = watch.latest(0.2)
            if changed:
                assert text == 'fresh synthetic fixture'
                break
        else:
            raise AssertionError('No fresh Wayland selection event')
        subprocess.run(['wl-copy', '--sensitive', '--type', 'text/plain'], input=b'sensitive synthetic fixture', check=True)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            changed, text = watch.latest(0.2)
            if changed:
                assert text is None
                break
        else:
            raise AssertionError('No sensitive selection event')
    finally:
        watch.close()
    print('Isolated Wayland clipboard test passed: baseline, fresh text, and sensitive selection filtering.')


if __name__ == '__main__':
    main()
