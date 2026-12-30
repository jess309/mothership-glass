# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the settings widget in its own QApplication, without a live desktop."""
import sys
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share/mothership-glass/settings"))
import backend as b
from main import Settings, StackGroups

app = QApplication([])
profile = dict(values=b.DEFAULTS.copy(), raw={key:None for key in b.KEYS},
               profile="default", available=set(b.DEFAULTS), notes=[], mirror=True)
with patch.object(b, "current", return_value=profile):
    window = Settings()
    window.nav.setCurrentRow(3)
    window.show()
    QTest.qWait(30)
    for off in ("none","dodgewindows"):
        profile["values"]["dockhiding"] = off
        window.reload()
        assert not window.edits and not window.autoHide.isChecked()
        assert window.whenOff.isEnabled() and window.whenOff.currentData() == off
        QTest.mouseClick(window.autoHide, Qt.MouseButton.LeftButton)
        assert window.edits == {"dockhiding":"autohide"} and not window.whenOff.isEnabled()
        QTest.keyClick(window.autoHide, Qt.Key.Key_Space)
        assert not window.edits and window.whenOff.isEnabled()
        profile["raw"]["dockWhenOff"] = off
        profile["values"]["dockhiding"] = "autohide"
        window.reload()
        assert window.autoHide.isChecked() and not window.whenOff.isEnabled()
        window.autoHide.click()
        assert window.edits == {"dockhiding":off}
        window.reset.click()
        assert not window.edits and window.autoHide.isChecked()
    profile["available"].discard("dockhiding")
    window.reload()
    assert not window.autoHide.isEnabled() and not window.whenOff.isEnabled()
    groups = StackGroups(window, "")
    groups.table.item(0, 0).setText("Sheets")
    groups.table.item(0, 1).setText("xlsx, .ods")
    groups.append("Other sheets", "XLSX")
    groups.accept()
    assert "already belongs" in groups.error.text()
    groups.table.selectRow(1)
    groups.remove_rows()
    groups.accept()
    assert b.stack_rows(groups.value) == [("Sheets", "xlsx, ods")]
    window.close()
