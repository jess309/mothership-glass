# SPDX-License-Identifier: GPL-3.0-only
"""Send local Plasma Folder View items to the installed Quick Look viewer."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PyQt6.QtCore import QStandardPaths

base = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation))
app = Path("/usr/bin/mothership-quicklook")
if not os.access(app, os.X_OK):
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    app = Path(data) / "dolphin/quicklook/quicklook"
paths = []
for url in json.loads(unquote(sys.argv[1])):
    part = urlsplit(url)
    if part.netloc or part.query or part.fragment or part.scheme not in ("file", "desktop"):
        continue
    path = Path(unquote(part.path))
    if not path.is_absolute() or ".." in path.parts:
        continue
    if part.scheme == "desktop":
        path = base / path.relative_to("/")
    if path.is_file() or path.is_dir():
        paths.append(str(path))
if paths:
    os.execv(app, [str(app), *paths])
