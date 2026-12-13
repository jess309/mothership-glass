from pathlib import Path
import socket
import importlib.util
import shutil
import ssl
import subprocess
import tempfile
import threading
import unittest

specification = importlib.util.spec_from_file_location("mac_clipboard_server", Path(__file__).resolve().parents[1] / "macos" / "clipboard" / "server.py")
mac_server = importlib.util.module_from_spec(specification)
specification.loader.exec_module(mac_server)
ClipboardProtocol = mac_server.ClipboardProtocol
MAX_LINE = mac_server.MAX_LINE
decode_request = mac_server.decode_request
serve_connection = mac_server.serve_connection
tls_context = mac_server.tls_context
valid_text = mac_server.valid_text


class MockPasteboard:
    def __init__(self):
        self.text = "preexisting mock text"
        self.epoch = 0
        self.locked = False
        self.calls = 0

    def request(self, request):
        self.calls += 1
        if self.locked:
            return {"state": "locked", "epoch": self.epoch}
        if request["op"] == "set":
            self.text = request["text"]
            return {"state": "ok", "epoch": self.epoch}
        return {"state": "snapshot", "text": self.text, "epoch": self.epoch}


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.pasteboard = MockPasteboard()
        self.protocol = ClipboardProtocol(self.pasteboard)

    def poll(self):
        return self.protocol.handle({"op": "poll"})

    def test_ping_never_touches_clipboard(self):
        self.assertEqual(self.protocol.handle({"op": "ping"}), {"state": "pong"})
        self.assertEqual(self.pasteboard.calls, 0)

    def test_baseline_and_lazy_read_each_poll(self):
        self.assertEqual(self.poll(), {"state": "idle"})
        self.assertEqual(self.poll(), {"state": "idle"})
        self.assertEqual(self.pasteboard.calls, 2)
        self.pasteboard.text = "fresh mock text"
        self.assertEqual(self.poll(), {"state": "text", "text": "fresh mock text"})
        self.assertEqual(self.poll(), {"state": "idle"})

    def test_set_suppresses_echo(self):
        self.assertEqual(self.protocol.handle({"op": "set", "text": "Linux mock"}), {"state": "ok"})
        self.assertEqual(self.poll(), {"state": "idle"})

    def test_lock_unlock_baseline(self):
        self.poll()
        self.pasteboard.locked = True
        self.assertEqual(self.poll(), {"state": "locked"})
        self.assertEqual(self.protocol.handle({"op": "set", "text": "new"}), {"state": "locked"})
        self.pasteboard.locked = False
        self.pasteboard.epoch += 1
        self.pasteboard.text = "copied while locked"
        self.assertEqual(self.poll(), {"state": "idle"})

    def test_lock_cycle_between_polls_baselines(self):
        self.poll()
        self.pasteboard.epoch += 2
        self.pasteboard.text = "changed during unobserved lock"
        self.assertEqual(self.poll(), {"state": "idle"})

    def test_invalid_and_concealed_mock_values_ignored(self):
        self.poll()
        for value in [None, "", "bad\x00text", "\x01", "x" * 262145, "\ud800", 42]:
            self.pasteboard.text = value
            self.assertEqual(self.poll(), {"state": "idle"})
            calls = self.pasteboard.calls
            self.assertEqual(self.protocol.handle({"op": "set", "text": value}), {"state": "ok"})
            self.assertEqual(self.pasteboard.calls, calls)

    def test_utf8_size_limit(self):
        self.assertTrue(valid_text("🙂" * 65536))
        self.assertFalse(valid_text("🙂" * 65537))

    def test_framing_and_shapes(self):
        for line in [b'{}\n', b'[]\n', b'{"op":"ping"}', b'{"op":"poll","extra":1}\n', b'\xff\n', b'{"op":"shell"}\n', b'x' * MAX_LINE + b'\n']:
            with self.assertRaises((ValueError, UnicodeError)):
                decode_request(line)
        self.assertEqual(decode_request(b'{"op":"ping"}\n'), {"op": "ping"})
        self.assertEqual(decode_request(b' ' * (MAX_LINE - 14) + b'{"op":"ping"}\n'), {"op": "ping"})

    def test_exact_certificate_pin(self):
        class Connection:
            def getpeercert(self, binary_form):
                return b"wrong DER"
        serve_connection(Connection(), b"expected DER", self.protocol)
        self.assertEqual(self.pasteboard.calls, 0)


class TLSMockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="clipboard-tls-test-")
        cls.directory = Path(cls.temporary.name)
        for name, purpose in [("server", "serverAuth"), ("client", "clientAuth"), ("other", "clientAuth")]:
            subprocess.run([
                shutil.which("openssl"), "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "1", "-subj", f"/CN=mock-{name}",
                "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "keyUsage=critical,digitalSignature", "-addext", f"extendedKeyUsage={purpose}",
                "-keyout", str(cls.directory / f"{name}.key"), "-out", str(cls.directory / f"{name}.pem")
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def exchange(self, identity):
        context, expected = tls_context(self.directory)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        pasteboard = MockPasteboard()
        errors = []
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(3)
        def run_server():
            try:
                raw, _ = listener.accept()
                with raw:
                    raw.settimeout(3)
                    with context.wrap_socket(raw, server_side=True) as connection:
                        serve_connection(connection, expected, ClipboardProtocol(pasteboard))
            except ssl.SSLError:
                errors.append("TLS rejected")
            finally:
                listener.close()
        thread = threading.Thread(target=run_server)
        thread.start()
        client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        client.check_hostname = False
        client.load_verify_locations(str(self.directory / "server.pem"))
        if identity:
            client.load_cert_chain(self.directory / f"{identity}.pem", self.directory / f"{identity}.key")
        received = b""
        try:
            with socket.create_connection(listener.getsockname(), timeout=3) as raw:
                with client.wrap_socket(raw, server_hostname="mock-server") as connection:
                    connection.sendall(b'{"op":"ping"}\n')
                    received = connection.recv(100)
        except ssl.SSLError:
            errors.append("client rejected")
        except ConnectionResetError:
            # The server can reject the certificate before the client sends
            # its ping. Only a confirmed server-side TLS error counts below.
            pass
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(pasteboard.calls, 0)
        return received, errors

    def test_authenticated_ping(self):
        received, errors = self.exchange("client")
        self.assertEqual(received, b'{"state":"pong"}\n')
        self.assertEqual(errors, [])

    def test_missing_client_certificate(self):
        received, errors = self.exchange(None)
        self.assertEqual(received, b"")
        self.assertIn("TLS rejected", errors)

    def test_wrong_client_certificate(self):
        received, errors = self.exchange("other")
        self.assertEqual(received, b"")
        self.assertIn("TLS rejected", errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
