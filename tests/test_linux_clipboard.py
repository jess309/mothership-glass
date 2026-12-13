import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

MODULE = Path(__file__).resolve().parents[1] / 'share' / 'mothership-glass' / 'clipboard'
sys.path.insert(0, str(MODULE))
import client
import capture
import common
import control
sys.path.pop(0)


class LinuxClipboardTests(unittest.TestCase):
    def test_sensitive_or_locked_selection_is_not_read(self):
        for state, active in [('sensitive', True), ('data', False), ('nil', True)]:
            stream = mock.Mock()
            self.assertEqual(capture.capture(stream, {'CLIPBOARD_STATE': state}, lambda: active, lambda: 'text/plain'), b'')
            stream.read.assert_not_called()

    def test_password_markers_are_not_read(self):
        stream = mock.Mock()
        self.assertEqual(capture.capture(stream, {'CLIPBOARD_STATE': 'data'}, lambda: True, lambda: 'text/plain\napplication/x-kde-passwordManagerHint'), b'')
        stream.read.assert_not_called()

    def test_capture_rechecks_lock_after_read(self):
        states = iter([True, False])
        self.assertEqual(capture.capture(io.BytesIO(b'mock text'), {'CLIPBOARD_STATE': 'data'}, lambda: next(states), lambda: 'text/plain'), b'')

    def test_text_validation_and_limits(self):
        for value in ('', '\0', '\x01', '\ud800', '🙂' * 65537, None):
            self.assertFalse(common.valid_text(value))
        self.assertTrue(common.valid_text('🙂' * 65536))
        self.assertEqual(capture.capture(io.BytesIO('test\n🙂'.encode()), {'CLIPBOARD_STATE': 'data'}, lambda: True, lambda: 'text/plain'), 'test\n🙂'.encode())

    def test_first_watcher_event_is_baseline_even_if_delayed(self):
        watcher = object.__new__(client.Watch)
        watcher.baseline = False
        watcher.buffer = base64.b64encode(b'preexisting mock') + b'\n'
        self.assertEqual(watcher.read(0), (False, None))
        watcher.buffer = base64.b64encode(b'fresh mock') + b'\n'
        self.assertEqual(watcher.read(0), (True, 'fresh mock'))

    def test_echo_is_not_sent_back(self):
        ticks = [0]
        calls = [0]
        watcher = mock.Mock()
        def latest(timeout):
            calls[0] += 1
            ticks[0] += 1
            return (True, 'remote mock') if calls[0] == 3 else (False, None)
        watcher.latest.side_effect = latest
        watcher.pending.return_value = False
        guard = mock.Mock(epoch=0)
        guard.unlocked.side_effect = lambda: calls[0] < 4
        writer = mock.Mock()
        responses = [{'state': 'idle'}, {'state': 'text', 'text': 'remote mock'}, {'state': 'idle'}]
        with mock.patch.object(client, 'exchange', side_effect=responses) as exchange:
            client.sync_session(None, watcher, guard, writer=writer, clock=lambda: ticks[0])
        writer.assert_called_once_with('remote mock')
        self.assertTrue(all(call.args[1] == 'poll' for call in exchange.call_args_list))

    def test_local_lock_never_polls_or_reads(self):
        watcher = mock.Mock()
        guard = mock.Mock()
        guard.unlocked.return_value = False
        with mock.patch.object(client, 'exchange') as exchange:
            client.sync_session(None, watcher, guard)
        watcher.latest.assert_not_called()
        exchange.assert_not_called()

    def test_brief_lock_cycle_resets_session_before_send(self):
        watcher = mock.Mock()
        guard = mock.Mock(epoch=0)
        guard.unlocked.return_value = True
        reads = [0]
        def latest(timeout):
            reads[0] += 1
            if reads[0] == 2:
                guard.epoch += 2
            return True, 'mock changed during lock'
        watcher.latest.side_effect = latest
        with mock.patch.object(client, 'exchange', return_value={'state': 'idle'}) as exchange:
            client.sync_session(None, watcher, guard)
        self.assertEqual(exchange.call_count, 1)

    def test_configure_does_not_activate_service(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            key = directory / 'client.key'
            key.write_text('mock')
            key.chmod(0o600)
            with mock.patch.object(control.subprocess, 'run') as run:
                control.configure(directory, '10.1.2.3', 'ab' * 32, 48738)
            run.assert_not_called()
            self.assertEqual((directory / 'peer.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads((directory / 'peer.json').read_text())['host'], '10.1.2.3')

    def test_init_does_not_replace_existing_credentials(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                control.initialize(Path(temporary))

    def test_generated_linux_identity_is_accepted_by_mac_pairing(self):
        from test_macos_clipboard_installer import installer
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / 'identity'
            control.initialize(directory)
            public = control.identity(directory)
            pem = installer.validate_certificate(directory / 'client.pem', public['client_sha256'], control.shutil.which('openssl'))
            self.assertTrue(pem.startswith('-----BEGIN CERTIFICATE-----'))
            self.assertEqual((directory / 'client.key').stat().st_mode & 0o777, 0o600)
            self.assertFalse((directory / 'peer.json').exists())

    def test_start_refuses_to_replace_existing_user_override(self):
        with mock.patch.object(sys, 'argv', ['mothership-clipboard', 'start']), mock.patch.object(control.os, 'getuid', return_value=1000), mock.patch.object(control.subprocess, 'check_output', return_value='/tmp/custom-service'), mock.patch.object(control, 'systemctl') as systemctl, mock.patch.object(sys, 'stderr', io.StringIO()):
            with self.assertRaises(SystemExit):
                control.main()
            systemctl.assert_not_called()

    def test_export_only_writes_public_certificate_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            public = directory / 'client.pem'
            public.write_text('mock-public-certificate')
            public.chmod(0o600)
            destination = directory / 'export.pem'
            control.export_certificate(directory, destination)
            self.assertEqual(destination.read_text(), 'mock-public-certificate')
            with self.assertRaises(FileExistsError):
                control.export_certificate(directory, destination)

    def test_invalid_responses_are_rejected(self):
        for response in (b'[]\n', b'{"state":"text","text":""}\n', b'{"state":"pong"}', b'{"state":"ok"}\n'):
            stream = mock.Mock()
            stream.readline.return_value = response
            with self.assertRaises((ValueError, ConnectionError)):
                client.exchange(stream, 'poll')


class CombinedTLSClipboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_macos_clipboard import TLSMockTests, MockPasteboard, mac_server
        TLSMockTests.setUpClass()
        cls.certificates = TLSMockTests
        cls.directory = TLSMockTests.directory
        cls.pasteboard_class = MockPasteboard
        cls.mac_server = mac_server

    @classmethod
    def tearDownClass(cls):
        cls.certificates.tearDownClass()

    def start_server(self):
        context, expected = self.mac_server.tls_context(self.directory)
        pasteboard = self.pasteboard_class()
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        listener.settimeout(4)
        port = listener.getsockname()[1]
        def worker():
            try:
                raw, peer = listener.accept()
                with raw:
                    raw.settimeout(4)
                    with context.wrap_socket(raw, server_side=True) as secure:
                        self.mac_server.serve_connection(secure, expected, self.mac_server.ClipboardProtocol(pasteboard))
            except (OSError, ssl.SSLError):
                pass
            finally:
                listener.close()
        thread = threading.Thread(target=worker)
        thread.start()
        return pasteboard, port, thread

    def test_linux_and_mac_protocol_exchange(self):
        pasteboard, port, thread = self.start_server()
        config = {'host': '10.1.2.3', 'port': port, 'server_sha256': common.certificate_fingerprint(self.directory / 'server.pem')}
        try:
            with mock.patch.object(client, 'address', return_value='127.0.0.1'):
                with client.connect(config, self.directory) as secure, secure.makefile('rwb') as stream:
                    self.assertEqual(client.exchange(stream, 'ping'), {'state': 'pong'})
                    self.assertEqual(pasteboard.calls, 0)
                    self.assertEqual(client.exchange(stream, 'poll'), {'state': 'idle'})
                    pasteboard.text = 'Mac mock text'
                    self.assertEqual(client.exchange(stream, 'poll'), {'state': 'text', 'text': 'Mac mock text'})
                    self.assertEqual(client.exchange(stream, 'set', text='Linux mock text'), {'state': 'ok'})
                    self.assertEqual(pasteboard.text, 'Linux mock text')
                    self.assertEqual(client.exchange(stream, 'poll'), {'state': 'idle'})
                    pasteboard.locked = True
                    self.assertEqual(client.exchange(stream, 'set', text='blocked mock'), {'state': 'locked'})
                    self.assertEqual(pasteboard.text, 'Linux mock text')
        finally:
            thread.join(5)
        self.assertFalse(thread.is_alive())

    def test_wrong_server_pin_sends_no_application_request(self):
        pasteboard, port, thread = self.start_server()
        try:
            with mock.patch.object(client, 'address', return_value='127.0.0.1'):
                with self.assertRaises(ssl.SSLError):
                    client.connect({'host': '10.1.2.3', 'port': port, 'server_sha256': '00' * 32}, self.directory)
        finally:
            thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(pasteboard.calls, 0)


if __name__ == '__main__':
    unittest.main()
