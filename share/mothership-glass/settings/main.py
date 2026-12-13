#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
import sys
from PyQt6.QtCore import Qt, QLockFile
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox,
    QFormLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton,
    QRadioButton, QScrollArea, QSlider, QTabWidget, QVBoxLayout, QWidget)
import backend as b
from preview import Preview


class Settings(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mothership Glass")
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-theme"))
        self.resize(780,min(785,int(self.screen().availableGeometry().height()*.91)))
        self.setMinimumSize(550,480)
        self.controls = {}
        self.setCentralWidget(QWidget())
        root = QVBoxLayout(self.centralWidget())
        root.setContentsMargins(20,16,20,15)
        root.setSpacing(12)
        head = QHBoxLayout()
        brand = QLabel("Mothership Glass")
        brand.setStyleSheet("font-size: 21px; font-weight: 600;")
        head.addWidget(brand)
        head.addStretch()
        self.status = QLabel()
        head.addWidget(self.status)
        root.addLayout(head)
        self.preview = Preview()
        self.preview.setToolTip("Illustration only. Actual refraction depends on KWin. Changes take effect on Apply.")
        root.addWidget(self.preview)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs,1)
        self.page("Appearance","Choose app and Plasma colors. Higher transparency reveals more of the desktop.")
        box = QHBoxLayout()
        self.mode = QButtonGroup(self)
        for n, title in enumerate(("Dark","Light")):
            button = QRadioButton(title)
            self.mode.addButton(button,n)
            box.addWidget(button)
        box.addStretch()
        self.form.addRow("Theme",box)
        self.mode.idClicked.connect(lambda n:self.change("light",bool(n)))
        self.controls["light"] = (self.mode,lambda v:self.mode.button(int(v)).setChecked(True))
        self.section("Transparency")
        for k,label in [("windows","Kvantum windows"),("menus","Kvantum menus"),
                        ("panels","Top bar"),("popups","Plasma popups")]:
            self.slider(k,label,"%")
        self.check("clear","Make the top menu bar completely clear")
        self.hint("Kvantum changes appear when you reopen apps. The wallpaper and icon theme stay unchanged.")
        self.page("Liquid Glass","Tune the active Glass effect. The preview illustrates the style. KWin renders the live effect after Apply.")
        self.section("Blur and refraction")
        self.slider("BlurStrength","Window blur")
        self.slider("RefractionStrength","Edge refraction")
        self.check("BodyRefraction","Refract the interior of glass surfaces")
        self.slider("BodyRefractionStrength","Interior refraction")
        self.section("Light and color")
        for k in ("Brightness","Contrast","Saturation"):
            self.slider(k,k,"%")
        self.check("RimGlow","Glow around the rim")
        self.check("RimSpecular","Reflect light on the rim")
        self.check("EdgeLighting","Illuminate window edges")
        self.check("BlurMenus","Blur menu backgrounds")
        self.page("Menu bar && clock","Adjust the existing top panel and its digital clock.")
        self.section("Top bar")
        self.slider("topheight","Bar height"," px")
        self.check("topfloating","Float the top bar")
        self.check("showDate","Show the date with the time")
        self.combo("dateDisplayFormat","Date position",["Automatic","Beside time","Below time"])
        self.combo("showSeconds","Seconds",["Never","On hover","Always"])
        self.page("Dock","Choose a style for bottom panels. The preview changes immediately. Use Apply to switch.")
        self.combo("dockStyle","Dock style",["Liquid Glass", "Snow Leopard Glass"],b.DOCK_STYLES)
        self.controls["dockStyle"][0].setAccessibleName("Dock style")
        self.dockNote = QLabel()
        self.dockNote.setWordWrap(True)
        self.form.addRow(self.dockNote)
        self.section("Glass")
        self.slider("dockGlass","Transparency","%")
        self.check("BlurDocks","Blur dock backgrounds")
        self.slider("DockBlurStrength","Dock blur")
        self.section("Layout")
        self.slider("dockheight","Dock height"," px")
        self.check("dockfloating","Float the dock")
        self.combo("dockhiding","Visibility",["Always visible","Dodge windows","Auto-hide"],b.DOCK)
        self.page("Control Center","Arrange the popup and decide where tray icons appear. The tray host stays available for native app menus.")
        self.check("integrateTray","Show tray icons only inside Control Center")
        self.check("showMedia","Show media playback controls")
        self.check("showTools","Show system tools below tray apps")
        self.check("showLabels","Show names below icons")
        self.slider("trayColumns","Icons per row")
        self.hint("To keep the clock centered, place an expanding spacer on each side in Plasma Edit Mode.")
        self.page("Screenshots","Use Spectacle from the keyboard. Meta is the Windows or Command key on most keyboards.")
        self.check("screenshotShortcuts","Manage macOS-style screenshot shortcuts")
        self.form.addRow("Meta + Shift + 3", QLabel("Capture the entire desktop"))
        self.form.addRow("Meta + Shift + 4", QLabel("Select a rectangular region"))
        self.form.addRow("Meta + Shift + 5", QLabel("Open Spectacle"))
        self.hint("Apply adds missing shortcuts alongside your current bindings. Turn this off and apply to remove only the shortcuts Mothership added.")
        self.shortcutNote = QLabel()
        self.shortcutNote.setWordWrap(True)
        self.shortcutNote.setTextFormat(Qt.TextFormat.PlainText)
        self.form.addRow(self.shortcutNote)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        root.addWidget(self.message)
        actions = QHBoxLayout()
        root.addLayout(actions)
        self.defaults = self.action(actions,"Defaults",self.set_defaults,"document-revert")
        self.undo = self.action(actions,"Undo last apply",self.revert,"edit-undo")
        actions.addStretch()
        self.reset = self.action(actions,"Reload",self.reload,"view-refresh")
        self.action(actions,"Close",self.close,"window-close")
        self.apply = self.action(actions,"Apply",self.commit,"dialog-ok-apply")
        self.apply.setDefault(True)
        QShortcut(QKeySequence.StandardKey.Save,self,activated=self.commit)
        QShortcut(QKeySequence.StandardKey.Close,self,activated=self.close)
        self.reload()

    def action(self,layout,label,slot,icon):
        btn = QPushButton(QIcon.fromTheme(icon),label)
        btn.clicked.connect(slot)
        layout.addWidget(btn)
        return btn

    def page(self,title,helptext):
        scroller=QScrollArea()
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QScrollArea.Shape.NoFrame)
        content=QWidget()
        scroller.setWidget(content)
        self.tabs.addTab(scroller,title)
        self.form=QFormLayout(content)
        self.form.setContentsMargins(16,14,18,14)
        self.form.setHorizontalSpacing(22)
        self.form.setVerticalSpacing(11)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.hint(helptext)

    def hint(self,text):
        label=QLabel(text)
        label.setWordWrap(True)
        self.form.addRow(label)

    def section(self,text):
        label=QLabel(text)
        label.setStyleSheet("font-weight:600; padding-top:4px;")
        self.form.addRow(label)

    def check(self,key,text):
        c=QCheckBox(text)
        self.form.addRow(c)
        c.clicked.connect(lambda v:self.change(key,v))
        self.controls[key]=(c,c.setChecked)

    def combo(self,key,text,choices,values=None):
        c=QComboBox()
        values=values or list(range(len(choices)))
        for label,value in zip(choices,values):
            c.addItem(label,value)
        c.activated.connect(lambda i:self.change(key,c.itemData(i)))
        self.form.addRow(text,c)
        self.controls[key]=(c,lambda v:c.setCurrentIndex(c.findData(v)))

    def slider(self,key,text,unit=""):
        layout=QHBoxLayout()
        s=QSlider(Qt.Orientation.Horizontal)
        s.setAccessibleName(text)
        s.setRange(*b.RANGES[key])
        number=QLabel()
        number.setMinimumWidth(64)
        number.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        def display(v):
            s.setValue(v)
            number.setText(str(v)+unit)
        def changed(v):
            number.setText(str(v)+unit)
            if not self.loading:
                self.change(key,v)
        s.valueChanged.connect(changed)
        layout.addWidget(s,1)
        layout.addWidget(number)
        self.form.addRow(text,layout)
        self.controls[key]=(s,display)

    def reload(self):
        self.start=b.current()
        self.shortcutNote.setText(self.start.get("shortcut_note", ""))
        self.shortcutNote.setVisible(bool(self.shortcutNote.text()))
        self.fill(self.start["values"])
        self.notice(" ".join(self.start["notes"]))

    def notice(self,text):
        self.message.setText(text)
        self.message.setVisible(bool(text))

    def fill(self,values):
        self.loading=True
        self.values=values.copy()
        for k,(control,setter) in self.controls.items():
            setter(values[k])
        self.loading=False
        self.refresh()

    def change(self,key,value):
        self.values[key]=value
        self.refresh()

    def refresh(self):
        allowed=self.start["available"]
        for k,(control,_) in self.controls.items():
            enabled=k in allowed and not (k=="panels" and self.values["clear"]) and not (k=="dateDisplayFormat" and not self.values["showDate"]) and not (k=="BodyRefractionStrength" and not self.values["BodyRefraction"])
            for widget in (control.buttons() if k=="light" else [control]):
                widget.setEnabled(enabled)
                widget.setToolTip("Unavailable with the current desktop configuration" if k not in allowed else "")
        self.edits={k:v for k,v in self.values.items() if k in allowed and v!=self.start["values"][k]}
        self.apply.setEnabled(bool(self.edits) and not b.PENDING.exists())
        self.undo.setEnabled(b.PENDING.exists() or b.UNDO.exists())
        self.undo.setText("Restore interrupted change" if b.PENDING.exists() else "Undo last apply")
        self.reset.setText("Reset" if self.edits else "Reload")
        self.status.setText("Unsaved changes" if self.edits else ("Glass active" if "BlurStrength" in allowed else "Plasma appearance"))
        if self.values["dockStyle"] == "snow":
            note = "A sloped glass shelf with blue running lights."
            if self.start.get("mirror") is not None:
                note += " A small panel widget mirrors the task icons on the shelf."
            else:
                note += " Icon reflections are unavailable with this layout."
            self.dockNote.setText(note)
        else:
            self.dockNote.setText("A rounded glass panel with a softly illuminated rim.")
        self.preview.mirror = self.start.get("mirror") is not None
        self.preview.values=self.values
        self.preview.update()

    def set_defaults(self):
        self.fill(self.values | {k:b.DEFAULTS[k] for k in self.start["available"]})

    def execute(self,fn,message):
        b.STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        lock=QLockFile(str(b.STATE/"apply.lock"))
        if not lock.tryLock():
            self.notice("Another settings window is applying changes. Please reload in a moment.")
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            fn()
            self.reload()
            self.notice(message)
        except Exception as exc:
            self.refresh()
            self.notice(str(exc))
        finally:
            QApplication.restoreOverrideCursor()
            lock.unlock()

    def commit(self):
        if self.apply.isEnabled():
            note="Settings applied."
            if b.APPS.intersection(self.edits):
                note+=" Reopen applications to refresh Kvantum."
            self.execute(lambda:b.save(self.start,self.edits),note)

    def revert(self):
        if QMessageBox.question(self,"Restore settings","Restore the previous values for the settings changed by the last Apply? This discards any unsaved edits.") == QMessageBox.StandardButton.Yes:
            self.execute(b.restore,"Previous settings restored. Reopen applications if their style changed.")

    def closeEvent(self,event):
        if self.edits and QMessageBox.question(self,"Unsaved changes","Discard these changes?")!=QMessageBox.StandardButton.Yes:
            event.ignore()
            return
        event.accept()


def main():
    app=QApplication(sys.argv)
    app.setApplicationName("Mothership Glass")
    app.setDesktopFileName("local.mothership.settings")
    try:
        window=Settings()
    except Exception as exc:
        QMessageBox.critical(None,"Mothership Glass",str(exc))
        return 1
    window.show()
    return app.exec()


if __name__=="__main__":
    sys.exit(main())
