# SPDX-License-Identifier: GPL-3.0-only
"""Check staging, reset and manual override without writing to the desktop."""
import sys
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import backend as b
from main import Settings

app = QApplication([])
profile = dict(values=b.DEFAULTS.copy(), raw={key:None for key in b.KEYS},
               profile="default", available=set(b.DEFAULTS), notes=[], mirror=True)
with patch.object(b,"current",return_value=profile):
    window = Settings()
    window.show()
    app.processEvents()
    assert window.mode.checkedId() == 0 and not window.edits
    assert "New York" in window.sun.text() and "Sunrise" in window.sun.text()
    window.mode.button(2).click()
    assert window.edits["automatic"] and window.mode.checkedId() == 2
    window.reset.click()
    assert not window.edits and window.mode.checkedId() == 0
    profile["values"]["automatic"] = True
    window.reload()
    assert window.mode.checkedId() == 2 and not window.edits
    window.mode.button(1).click()
    assert window.edits == {"automatic": False, "light": True}
    window.reset.click()
    window.mode.button(0).click()
    assert window.edits == {"automatic": False}
    window.reset.click()
    # Reapplying Automatic after a KDE Global Theme switch must not request
    # a manual override when Light itself is already correct.
    profile["profile"] = "MothershipGlassNightClearA"
    window.reload()
    window.sunlight = False
    window.mode.button(2).click()
    assert window.edits == {"automatic": True, "light": False}
    window.reset.click()
    # If one theme was removed the user must still be able to stop the service.
    profile["available"].remove("light")
    window.reload()
    assert not window.mode.button(1).isEnabled()
    window.mode.button(0).click()
    assert window.edits == {"automatic": False}
    window.reset.click()
    window.close()
