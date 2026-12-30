#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Install the optional English wake detector. No service or microphone is started."""
from array import array
import hashlib
import io
import os
from pathlib import Path
import platform
import random
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile

MODEL = "sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01"
MODEL_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/" + MODEL + ".tar.bz2"
MODEL_SHA = "f170013b4716e41b62b9bfd809687c207cef798ef9bc6534d524e17af9b6561a"
CORE_URL = ("https://files.pythonhosted.org/packages/eb/49/72fc824414b42d3f0729f9b6ed7f43c1c506b085b0f927f6217ebcbe6c02/"
            "sherpa_onnx_core-2.0.4-py3-none-manylinux2014_x86_64.whl")
CORE_SHA = "085a997fd0d12f1b0dcc98c72dfeed8127be31d88399fb28122c524cb4585698"


def download(url, expected):
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(24000000)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unexpected wake detector download. Checksum mismatch.")
    return io.BytesIO(data)


def build(out):
    # Only copy the two required native libraries, header and model data.
    with zipfile.ZipFile(download(CORE_URL, CORE_SHA)) as wheel:
        for member in ("include/sherpa-onnx/c-api/c-api.h", "lib/libsherpa-onnx-c-api.so", "lib/libonnxruntime.so"):
            dest = out / member
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(wheel.read("sherpa_onnx/" + member))
    with tarfile.open(fileobj=download(MODEL_URL, MODEL_SHA), mode="r:bz2") as archive:
        for name in ("encoder", "decoder", "joiner", "tokens.txt", "README.md"):
            member = name if "." in name else name + "-epoch-12-avg-2-chunk-16-left-64.int8.onnx"
            (out / (name if "." in name else name + ".onnx")).write_bytes(archive.extractfile(MODEL + "/" + member).read())
    source = Path(__file__).resolve().parents[1] / "src-assistant/wake.c"
    subprocess.run(["gcc", "-O2", "-Wall", "-Wextra", "-Iinclude", source, "-Llib",
                    "-Wl,-rpath,$ORIGIN/lib", "-lsherpa-onnx-c-api", "-o", "detect"], cwd=out, check=True)
    # Silence alone never starts decoding. Exercise the quiet-speech gate
    # with deterministic low-level noise, then let the streams go idle.
    rng = random.Random(0)
    noise = array("h", (rng.randint(-180, 180) for _ in range(8000)))
    probe = bytes(32000) + noise.tobytes() + bytes(48000)
    result = subprocess.run(["./detect"], cwd=out, input=probe, capture_output=True, timeout=12, check=True)
    if result.stdout != b"listening\n":
        raise RuntimeError("Detector triggered unexpectedly or failed to start during the silence and noise check.")
    (out / ".mothership").write_text("sherpa-onnx-core 2.0.4\n" + MODEL + "\n")


def install():
    if os.geteuid() == 0 or platform.machine() != "x86_64":
        raise SystemExit("Run the optional wake installer as your desktop user on x86-64 Linux.")
    root = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share") / "mothership-glass"
    target = root / "wake"
    if target.is_symlink() or (target.exists() and not (target / ".mothership").is_file()):
        raise SystemExit("The detector directory is unmanaged. Left it unchanged.")
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        build(stage)
        old = Path(tmp) / "previous"
        if target.exists():
            target.rename(old)
        try:
            stage.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
    print("Wake detector installed. Enable Hey, Aster in ChatGPT settings.")


if __name__ == "__main__":
    install()
