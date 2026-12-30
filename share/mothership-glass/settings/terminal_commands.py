# SPDX-License-Identifier: GPL-3.0-only
"""Build a closed command plan. Only Interactive can request a shell."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import pwd
import shlex
import subprocess
import sys

MODES = {"read-only": "Read-only", "standard": "Standard", "interactive": "Interactive"}
SERVICES = ("mothership-clipboard", "mothership-pinch", "mothership-solar")
ROUTINE = {
    "disk": ("/usr/bin/df", "-h", "--output=size,used,avail,pcent", "--", "."),
    "memory": ("/usr/bin/free", "-h"),
    "uptime": ("/usr/bin/uptime", "-p"),
    "system": ("/usr/bin/uname", "-srm"),
}
INSPECT = ("processes", "list", "git", "repositories", "logs", "service")
GIT = ("/usr/bin/git", "--no-optional-locks", "-c", "safe.directory=/work",
       "-c", "core.fsmonitor=false", "status", "--porcelain=v1")
OUTPUT_LIMIT = 65536


def description(mode):
    text = (f"{MODES[mode]} terminal. Set target to " + ", ".join((*ROUTINE, *INSPECT)) +
            ". list, git (status) and repositories (find dirty projects, default Documents) "
            "accept directory relative to home. For logs or service (status) set text to " +
            ", ".join(SERVICES) + ". If output is kept local, refer the user to the Terminal window.")
    if mode != "read-only":
        text += " Also restart (same services) and tests (Python unittest, requires project directory)."
    if mode == "interactive":
        text += " Or shell with one exact Bash command in text and optional directory. Always reviewed."
    return text


@dataclass(frozen=True)
class Plan:
    mode: str
    target: str
    cwd: Path
    argv: tuple
    identity: tuple

    @property
    def review(self):
        return self.mode == "interactive" or self.target not in ROUTINE

    def display(self):
        if self.target == "repositories":
            command = "Find modified Git repositories (up to 32 repositories)\n" + shlex.join(GIT)
        elif self.target == "shell":
            command = "Bash (without startup files)\n" + self.argv[-1]
        else:
            command = shlex.join(self.argv)
        return f"{self.cwd}\n{command}"


def directory(name):
    home = Path.home()
    path = Path(name).expanduser() if name.startswith("~/") or name == "~" else Path(name)
    path = home / path
    if (not path.is_relative_to(home) or any(p.startswith(".") for p in path.relative_to(home).parts)
            or not path.is_dir() or path.resolve(strict=True) != path):
        raise ValueError("Choose an existing, non-hidden folder under Home without symbolic links.")
    return path


def plan(mode, args):
    if (mode not in MODES or not isinstance(args, dict) or args.get("action") != "terminal"
            or any(not isinstance(v, str) or not v.isprintable() or len(v) > 2000 for v in args.values())):
        raise ValueError("Invalid terminal request or terminal permission disabled.")
    op = args.get("target")
    fields = {"action", "target"}
    if op in ("list", "git", "repositories", "tests", "shell"):
        fields.add("directory")
    if op in ("logs", "service", "restart", "shell"):
        fields.add("text")
    if args.keys() - fields:
        raise ValueError("Unexpected terminal arguments.")
    text = args.get("text", "")
    if op in ("logs", "service", "restart"):
        name = text.removesuffix(".service")
        if name not in SERVICES:
            raise ValueError("Choose a supported Mothership user service.")
        unit = name + ".service"
    if op in ROUTINE:
        argv = ROUTINE[op]
    elif op == "processes":
        argv = ("/usr/bin/ps", "-u", str(os.getuid()), "-o", "pid,comm,rss,pcpu", "--sort=-rss")
    elif op == "list":
        argv = ("/usr/bin/ls", "-lh", "--quoting-style=escape", "--", ".")
    elif op in ("git", "repositories"):
        argv = GIT
    elif op == "logs":
        argv = ("/usr/bin/journalctl", "--user", "--no-pager", "-n", "40", "-u", unit)
    elif op == "service":
        argv = ("/usr/bin/systemctl", "--user", "show", "-p", "ActiveState,SubState", unit)
    elif op == "restart" and mode != "read-only":
        argv = ("/usr/bin/systemctl", "--user", "--no-ask-password", "restart", unit)
    elif op == "tests" and mode != "read-only" and args.get("directory"):
        argv = ("/usr/bin/python3", "-I", "-B", "-m", "unittest", "discover", "-s", "tests")
    elif op == "shell" and mode == "interactive" and text.strip():
        argv = ("/usr/bin/bash", "--noprofile", "--norc", "-c", text)
    else:
        raise ValueError("Command unavailable at this permission level or missing required arguments.")
    cwd = directory(args.get("directory") or ("Documents" if op == "repositories" else "."))
    if op == "tests" and not (cwd / "tests").is_dir():
        raise ValueError("Choose a Python project containing a tests folder.")
    stat = cwd.stat()
    return Plan(mode, op, cwd, argv, (stat.st_dev, stat.st_ino))


def git_command(path):
    # Never let a project's Git configuration run filters, hooks or fsmonitor.
    metadata = path / ".git"
    config = metadata / "config"
    if (not metadata.is_dir() or metadata.is_symlink() or config.is_symlink() or not config.is_file()
            or (metadata / "commondir").exists()):
        raise ValueError("Requires a standalone Git checkout with a local .git directory.")
    return ("/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
            "--dev", "/dev", "--proc", "/proc", "--ro-bind", str(path), "/work",
            "--ro-bind-data", "0", "/work/.git/config", "--chdir", "/work", *GIT)


def repositories(root, env):
    checked = 0
    for index, (base, dirs, _) in enumerate(os.walk(root)):
        if checked >= 32 or index >= 2000:
            print("Scan limit reached. Choose a smaller folder for more results.")
            break
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__"))
        path = Path(base)
        if not (path / ".git").is_dir():
            continue
        checked += 1
        try:
            with subprocess.Popen(git_command(path), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env) as proc:
                dirty = bool(proc.stdout.read(1))
                while proc.stdout.read(8192):
                    pass
                status = "unavailable" if proc.wait() else ("modified" if dirty else "clean")
        except (OSError, ValueError):
            status = "unavailable"
        print(f"{status}  {path.relative_to(root)}", flush=True)
    print(f"Checked {checked} repositories.")


def worker():
    # Wait for the UI's final permission check. Never put the request in the unit description.
    if os.geteuid() == 0:
        raise ValueError("Run Aster as a desktop user.")
    print("ready", flush=True)
    data = json.loads(sys.stdin.buffer.readline(65536))
    command = plan(data["mode"], data["args"])
    if list(command.identity) != data["identity"] or str(command.cwd) != data["cwd"]:
        raise ValueError("Working directory changed.")
    os.chdir(command.cwd)
    env = {"HOME": str(Path.home()), "USER": pwd.getpwuid(os.getuid()).pw_name,
           "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "QT_QPA_PLATFORM": "offscreen"}
    if command.target in ("service", "logs", "restart", "tests", "shell"):
        env["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
    if command.target == "repositories":
        repositories(command.cwd, env)
        return
    argv = git_command(command.cwd) if command.target == "git" else command.argv
    os.execve(argv[0], argv, env)


if __name__ == "__main__":
    try:
        worker()
    except (ValueError, OSError, RuntimeError) as exc:
        sys.exit(f"Terminal unavailable. {exc}")
