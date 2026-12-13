import argparse
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import resource
import select
import signal
import socket
import ssl
import subprocess
import time

MAX_LINE = 2 * 1024 * 1024
MAX_TEXT = 262144
PRIVATE_NETWORKS = tuple(ipaddress.IPv4Network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def valid_text(value):
    if not isinstance(value, str) or not value or "\x00" in value:
        return False
    try:
        return len(value.encode("utf-8")) <= MAX_TEXT and not any(
            ord(character) < 32 and character not in "\t\n\r" for character in value
        )
    except UnicodeError:
        return False


def decode_request(line):
    if not line.endswith(b"\n") or len(line) > MAX_LINE:
        raise ValueError("invalid framing")
    request = json.loads(line.decode("utf-8"))
    if not isinstance(request, dict):
        raise ValueError("invalid request")
    operation = request.get("op")
    if operation not in ("ping", "poll", "set"):
        raise ValueError("invalid operation")
    if set(request) != ({"op", "text"} if operation == "set" else {"op"}):
        raise ValueError("invalid fields")
    return request


class NativePasteboard:
    def __init__(self, executable):
        self.process = subprocess.Popen(
            [str(executable)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

    def request(self, request):
        payload = json.dumps(request, ensure_ascii=True, separators=(",", ":")).encode() + b"\n"
        self.process.stdin.write(payload)
        self.process.stdin.flush()
        response = bytearray()
        deadline = time.monotonic() + 8
        while b"\n" not in response:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.process.stdout], [], [], remaining)[0]:
                raise RuntimeError("native helper timeout")
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk or len(response) + len(chunk) > MAX_LINE:
                raise RuntimeError("native helper unavailable")
            response.extend(chunk)
        return json.loads(response)

    def close(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()


class ClipboardProtocol:
    def __init__(self, pasteboard):
        self.pasteboard = pasteboard
        self.epoch = None
        self.initialized = False
        self.digest = None

    def reset(self):
        self.initialized = False
        self.digest = None

    def handle(self, request):
        operation = request["op"]
        if operation == "ping":
            return {"state": "pong"}
        if operation == "set" and not valid_text(request.get("text")):
            return {"state": "ok"}
        result = self.pasteboard.request(
            {"op": "snapshot"} if operation == "poll" else request
        )
        epoch = result.get("epoch")
        if epoch != self.epoch:
            self.reset()
            self.epoch = epoch
        if result.get("state") == "locked":
            self.reset()
            return {"state": "locked"}
        if operation == "set":
            if result.get("state") != "ok":
                raise RuntimeError("pasteboard write failed")
            self.digest = hashlib.sha256(request["text"].encode("utf-8")).digest()
            self.initialized = True
            return {"state": "ok"}
        if result.get("state") != "snapshot":
            raise RuntimeError("pasteboard read failed")
        text = result.get("text")
        digest = hashlib.sha256(text.encode("utf-8")).digest() if valid_text(text) else None
        changed = digest != self.digest
        was_initialized = self.initialized
        self.digest = digest
        self.initialized = True
        if was_initialized and changed and digest is not None:
            return {"state": "text", "text": text}
        return {"state": "idle"}


def tls_context(directory):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_mode = ssl.CERT_REQUIRED
    context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    context.load_cert_chain(directory / "server.pem", directory / "server.key")
    context.load_verify_locations(cafile=str(directory / "client.pem"))
    context.options |= ssl.OP_NO_COMPRESSION
    context.num_tickets = 0
    expected_der = ssl.PEM_cert_to_DER_cert((directory / "client.pem").read_text())
    return context, expected_der


def serve_connection(connection, expected_der, protocol):
    actual_der = connection.getpeercert(binary_form=True)
    if not actual_der or not hmac.compare_digest(actual_der, expected_der):
        return
    protocol.reset()
    with connection.makefile("rb") as stream:
        while True:
            line = stream.readline(MAX_LINE + 1)
            if not line:
                return
            try:
                request = decode_request(line)
            except (ValueError, UnicodeError, RecursionError):
                connection.sendall(b'{"state":"error","error":"invalid_request"}\n')
                return
            response = protocol.handle(request)
            connection.sendall(json.dumps(response, ensure_ascii=True, separators=(",", ":")).encode() + b"\n")


def terminate(signum, frame):
    raise SystemExit(0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    arguments = parser.parse_args()
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGTERM, terminate)
    directory = arguments.directory.resolve()
    config = json.loads((directory / "config.json").read_text())
    address = ipaddress.IPv4Address(config["bind"])
    allowed = ipaddress.IPv4Address(config["client"])
    if not all(any(value in network for network in PRIVATE_NETWORKS) for value in (address, allowed)):
        raise ValueError("Private LAN addresses required")
    context, expected_der = tls_context(directory)
    pasteboard = NativePasteboard(directory / "pasteboard-bridge")
    protocol = ClipboardProtocol(pasteboard)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((str(address), config["port"]))
            listener.listen(8)
            while True:
                connection, peer = listener.accept()
                with connection:
                    if peer[0] != str(allowed):
                        continue
                    connection.settimeout(10)
                    try:
                        with context.wrap_socket(connection, server_side=True) as secure:
                            serve_connection(secure, expected_der, protocol)
                    except (ssl.SSLError, OSError, ValueError, RecursionError):
                        protocol.reset()
    finally:
        pasteboard.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(1)
