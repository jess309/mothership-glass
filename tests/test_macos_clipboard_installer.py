import argparse
import importlib.util
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest import mock

specification = importlib.util.spec_from_file_location("mac_clipboard_installer", Path(__file__).resolve().parents[1] / "macos" / "clipboard" / "installer.py")
installer = importlib.util.module_from_spec(specification)
specification.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def test_current_and_newer_openssl_versions(self):
        self.assertTrue(installer.supported_openssl("OpenSSL 3.6.0"))
        self.assertTrue(installer.supported_openssl("OpenSSL 4.1.0"))
        self.assertFalse(installer.supported_openssl("OpenSSL 1.1.1"))
        self.assertFalse(installer.supported_openssl("LibreSSL 3.3.6"))

    def test_lan_address_rejects_public_wildcard_and_loopback(self):
        for value in ("0.0.0.0", "127.0.0.1", "::1", "8.8.8.8", "192.0.2.1", "example.com"):
            with self.assertRaises(argparse.ArgumentTypeError):
                installer.lan_address(value)
        self.assertEqual(installer.lan_address("10.1.2.3"), "10.1.2.3")

    def test_fingerprint_normalization(self):
        self.assertEqual(installer.fingerprint(":".join(["AB"] * 32)), "ab" * 32)
        for value in ("", "a" * 63, "z" * 64):
            with self.assertRaises(argparse.ArgumentTypeError):
                installer.fingerprint(value)

    def test_private_key_rejected_as_client_certificate(self):
        with tempfile.TemporaryDirectory() as temporary:
            certificate = Path(temporary) / "client.pem"
            certificate.write_text("-----BEGIN PRIVATE KEY-----\nnot-a-certificate\n")
            with mock.patch.object(installer.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    installer.validate_certificate(certificate, "a" * 64, "openssl")
                run.assert_not_called()

    def test_wrong_fingerprint_rejected_before_openssl(self):
        with tempfile.TemporaryDirectory() as temporary:
            certificate = Path(temporary) / "client.pem"
            certificate.write_text(installer.ssl.DER_cert_to_PEM_cert(b"mock-public-DER"))
            with mock.patch.object(installer.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    installer.validate_certificate(certificate, "a" * 64, "openssl")
                run.assert_not_called()

    def test_existing_pairing_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                installer.prepare(argparse.Namespace(), Path(temporary))

    def test_prepare_never_enables_agent(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "MothershipClipboard"
            arguments = argparse.Namespace(bind="10.1.2.3", client_ip="10.1.2.4", client_cert=Path(temporary) / "client.pem", client_sha256="a" * 64, port=48738)
            calls = []
            def run(command, **options):
                calls.append(command)
                if "-keyout" in command:
                    Path(command[command.index("-keyout") + 1]).write_text("mock-key")
                    Path(command[command.index("-out") + 1]).write_text("mock-public-cert")
                if "-o" in command:
                    Path(command[command.index("-o") + 1]).write_text("mock-helper")
                return subprocess.CompletedProcess(command, 0, stdout="OpenSSL 3.6.0\n")
            with mock.patch.object(installer.shutil, "which", side_effect=lambda name: name), mock.patch.object(installer, "validate_certificate", return_value="mock-public-cert"), mock.patch.object(installer.socket, "socket"), mock.patch.object(installer.subprocess, "run", side_effect=run), mock.patch.object(installer, "report"):
                installer.prepare(arguments, destination)
            self.assertTrue((destination / "agent.plist").exists())
            self.assertFalse(any("launchctl" in str(part) for command in calls for part in command))
            self.assertEqual(destination.stat().st_mode & 0o777, 0o700)
            for path in destination.iterdir():
                self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_stop_removes_login_startup_and_retains_pairing(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "data"
            directory.mkdir(mode=0o700)
            agent = Path(temporary) / "agent.plist"
            contents = plistlib.dumps(installer.make_agent(directory, "/usr/bin/python3"))
            agent.write_bytes(contents)
            agent.chmod(0o600)
            (directory / "agent.plist").write_bytes(contents)
            (directory / "server.key").write_text("mock-key")
            with mock.patch.object(installer, "loaded", return_value=True), mock.patch.object(installer.subprocess, "run") as run, mock.patch("builtins.print"):
                installer.stop(directory, agent)
            self.assertFalse(agent.exists())
            self.assertTrue((directory / "server.key").exists())
            self.assertIn("bootout", run.call_args.args[0])

    def test_stop_refuses_unrelated_agent(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            agent = directory / "installed.plist"
            agent.write_bytes(plistlib.dumps({"Label": "unrelated"}))
            agent.chmod(0o600)
            (directory / "agent.plist").write_bytes(plistlib.dumps({"Label": installer.LABEL}))
            with mock.patch.object(installer.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    installer.stop(directory, agent)
                run.assert_not_called()
            self.assertTrue(agent.exists())

    def test_private_file_validation_rejects_shared_permissions(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "key"
            target.write_text("mock-key")
            target.chmod(0o644)
            with self.assertRaises(ValueError):
                installer.check_private(target)
            target.chmod(0o600)
            installer.check_private(target)


if __name__ == "__main__":
    unittest.main()
