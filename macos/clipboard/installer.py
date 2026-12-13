import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile

LABEL = "org.mothership.clipboard"
PRIVATE_NETWORKS = tuple(ipaddress.IPv4Network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def lan_address(value):
    try:
        address = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError as error:
        raise argparse.ArgumentTypeError("Use a private LAN IPv4 address.") from error
    if not any(address in network for network in PRIVATE_NETWORKS):
        raise argparse.ArgumentTypeError("Use a private LAN IPv4 address.")
    return str(address)


def fingerprint(value):
    normalized = value.replace(":", "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", normalized):
        raise argparse.ArgumentTypeError("Use the certificate's 64-digit SHA256 fingerprint.")
    return normalized


def supported_openssl(version):
    match = re.match(r"^OpenSSL ([0-9]+)\.", version)
    return match is not None and int(match.group(1)) >= 3


def validate_certificate(path, expected_fingerprint, openssl):
    with path.open("rb") as certificate_file:
        data = certificate_file.read(16385)
    if len(data) > 16384 or data.count(b"-----BEGIN CERTIFICATE-----") != 1 or b"PRIVATE KEY" in data:
        raise ValueError("Supply one public client certificate in PEM format.")
    pem = data.decode("ascii")
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
    if digest != expected_fingerprint:
        raise ValueError("Client certificate fingerprint does not match. Pairing was not prepared.")
    extensions = subprocess.run([openssl, "x509", "-in", str(path), "-noout", "-ext", "extendedKeyUsage"], check=True, capture_output=True, text=True).stdout
    if "TLS Web Client Authentication" not in extensions:
        raise ValueError("Client certificate must explicitly allow client authentication.")
    subprocess.run([openssl, "verify", "-trusted", str(path), "-partial_chain", "-purpose", "sslclient", str(path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return pem


def check_private(path, directory=False):
    if path.is_symlink() or not path.exists():
        raise ValueError("Prepared service files are missing or unsafe.")
    information = path.stat()
    if information.st_uid != os.getuid() or information.st_mode & 0o077:
        raise ValueError("Service files must be owned by you and inaccessible to other users.")
    if directory != path.is_dir():
        raise ValueError("Unexpected service file type.")


def make_agent(directory, interpreter):
    return {
        "Label": LABEL,
        "ProgramArguments": [interpreter, "-B", str(directory / "server.py"), "--directory", str(directory)],
        "WorkingDirectory": str(directory),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 10,
        "LimitLoadToSessionType": "Aqua",
        "ProcessType": "Background",
        "Umask": 0o077,
        "StandardOutPath": "/dev/null",
        "StandardErrorPath": "/dev/null",
    }


def prepare(arguments, directory):
    if directory.exists() or directory.is_symlink():
        raise ValueError("A prepared companion already exists. Use status or remove it explicitly before re-pairing.")
    if arguments.bind == arguments.client_ip:
        raise ValueError("The Mac and Linux addresses must be different.")
    openssl = shutil.which("openssl")
    compiler = shutil.which("swiftc")
    if not openssl or not compiler:
        raise ValueError("Install OpenSSL 3 or newer and Apple's Command Line Tools before preparing the companion.")
    version = subprocess.run([openssl, "version"], check=True, capture_output=True, text=True).stdout
    if not supported_openssl(version):
        raise ValueError("OpenSSL 3 or newer must be on PATH; macOS's bundled LibreSSL is not supported by this installer.")
    client_pem = validate_certificate(arguments.client_cert.resolve(), arguments.client_sha256, openssl)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((arguments.bind, 0))
    source = Path(__file__).resolve().parent
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".mothership-clipboard-", dir=directory.parent) as temporary:
        stage = Path(temporary)
        stage.chmod(0o700)
        (stage / "client.pem").write_text(client_pem)
        subprocess.run([
            openssl, "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-sha256", "-days", "730", "-subj", "/CN=mothership-clipboard-mac",
            "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "keyUsage=critical,digitalSignature", "-addext", "extendedKeyUsage=serverAuth", "-addext", f"subjectAltName=IP:{arguments.bind}",
            "-keyout", str(stage / "server.key"), "-out", str(stage / "server.pem")
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([
            compiler, "-swift-version", "5", "-O", "-module-cache-path", str(stage / "module-cache"),
            "-o", str(stage / "pasteboard-bridge"), str(source / "PasteboardBridge.swift"),
            "-framework", "AppKit", "-framework", "CoreGraphics"
        ], check=True)
        subprocess.run([str(stage / "pasteboard-bridge"), "--self-test"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if (stage / "module-cache").exists():
            shutil.rmtree(stage / "module-cache")
        shutil.copyfile(source / "server.py", stage / "server.py")
        shutil.copyfile(source / "installer.py", stage / "manage.py")
        (stage / "config.json").write_text(json.dumps({"bind": arguments.bind, "port": arguments.port, "client": arguments.client_ip}) + "\n")
        with (stage / "agent.plist").open("wb") as output:
            plistlib.dump(make_agent(directory, sys.executable), output)
        for path in stage.iterdir():
            path.chmod(0o700 if path.name == "pasteboard-bridge" else 0o600)
        os.rename(stage, directory)
    report(directory, "prepared; disabled until you run start")


def report(directory, state):
    check_private(directory, directory=True)
    for name in ("config.json", "server.pem"):
        check_private(directory / name)
    config = json.loads((directory / "config.json").read_text())
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert((directory / "server.pem").read_text())).hexdigest()
    print(json.dumps({"state": state, "address": config["bind"], "port": config["port"], "server_sha256": digest, "directory": str(directory)}, indent=2))


def loaded():
    return subprocess.run(["/bin/launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def start(directory, agent):
    check_private(directory, directory=True)
    for name in ("server.py", "pasteboard-bridge", "server.key", "server.pem", "client.pem", "config.json", "agent.plist"):
        check_private(directory / name)
    if loaded():
        check_private(agent)
        if agent.read_bytes() != (directory / "agent.plist").read_bytes():
            raise ValueError("An unrelated agent uses this service label; review it before proceeding.")
        report(directory, "enabled; use launchctl to inspect running state")
        return
    if agent.exists() or agent.is_symlink():
        raise ValueError("A login-agent file already exists. Stop this companion or review that file before starting.")
    config = json.loads((directory / "config.json").read_text())
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((config["bind"], config["port"]))
    agent.parent.mkdir(parents=True, exist_ok=True)
    with agent.open("xb") as output:
        output.write((directory / "agent.plist").read_bytes())
    agent.chmod(0o600)
    result = subprocess.run(["/bin/launchctl", "bootstrap", f"gui/{os.getuid()}", str(agent)], capture_output=True)
    if result.returncode:
        agent.unlink()
        raise ValueError("Could not start the graphical login agent. Run this from your logged-in Mac account.")
    report(directory, "enabled for this graphical login and future logins")


def stop(directory, agent):
    if agent.exists() or agent.is_symlink():
        check_private(agent)
        if plistlib.loads(agent.read_bytes()) != plistlib.loads((directory / "agent.plist").read_bytes()):
            raise ValueError("The login-agent file differs from this companion; review it before removal.")
    if loaded():
        subprocess.run(["/bin/launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if agent.exists():
        agent.unlink()
    print("Stopped. Automatic login startup is disabled. Local pairing keys are retained.")


def main():
    parser = argparse.ArgumentParser(description="Optional Mac companion for Mothership Clipboard. Preparation never starts clipboard sync.")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("prepare", help="create private local pairing files; do not start")
    setup.add_argument("--bind", required=True, type=lan_address)
    setup.add_argument("--client-ip", required=True, type=lan_address)
    setup.add_argument("--client-cert", required=True, type=Path)
    setup.add_argument("--client-sha256", required=True, type=fingerprint)
    setup.add_argument("--port", type=int, default=48738)
    for command in ("start", "stop", "status", "session-status"):
        commands.add_parser(command)
    arguments = parser.parse_args()
    if sys.platform != "darwin" or os.getuid() == 0 or sys.version_info < (3, 10):
        parser.error("Run as your regular logged-in Mac user with Python 3.10 or newer.")
    os.umask(0o077)
    directory = Path.home() / "Library" / "Application Support" / "MothershipClipboard"
    agent = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    try:
        if arguments.command == "prepare":
            if not 1024 <= arguments.port <= 65535:
                raise ValueError("Use an unprivileged TCP port from 1024 through 65535.")
            prepare(arguments, directory)
        elif arguments.command == "start":
            start(directory, agent)
        elif arguments.command == "stop":
            stop(directory, agent)
        elif arguments.command == "status":
            report(directory, "enabled" if loaded() else "disabled")
        else:
            check_private(directory / "pasteboard-bridge")
            subprocess.run([str(directory / "pasteboard-bridge"), "--status"], check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Setup failed: {error}\n")


if __name__ == "__main__":
    main()
