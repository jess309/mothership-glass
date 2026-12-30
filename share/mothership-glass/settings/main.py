#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
import sys
from PyQt6.QtCore import QTimer, QLocale, QTime, Qt, QLockFile, QSize, QRectF, QVariantAnimation
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut, QColor, QPainter
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QHeaderView, QTableWidget, QTableWidgetItem,
    QApplication, QButtonGroup, QCheckBox, QComboBox,
    QFormLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton,
    QRadioButton, QScrollArea, QSlider, QStackedWidget, QInputDialog, QListWidget, QVBoxLayout, QWidget)
import backend as b
import solar
import integrations as extra
from preview import Preview


class DockSwitch(QCheckBox):
    """A keyboard-accessible switch that uses the desktop accent."""
    def __init__(self):
        super().__init__()
        self.setAccessibleName("Auto-hide Dock")
        self.setFixedSize(50, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.motion = QVariantAnimation(self)
        self.motion.valueChanged.connect(lambda _: self.update())
        self.toggled.connect(self.slide)

    def slide(self, checked):
        start = self.motion.currentValue() if self.motion.state() == self.motion.State.Running else float(not checked)
        self.motion.stop()
        self.motion.setDuration(125 if self.isVisible() else 0)
        self.motion.setStartValue(start)
        self.motion.setEndValue(float(checked))
        self.motion.start()

    def hitButton(self, point):
        return self.rect().contains(point)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        palette = self.palette()
        accent = palette.highlight().color()
        if not self.isEnabled():
            p.setOpacity(.5)
        if self.hasFocus():
            p.setBrush(accent)
            p.drawRoundedRect(QRectF(0,0,50,30),15,15)
            p.setBrush(palette.window())
            p.drawRoundedRect(QRectF(2,2,46,26),13,13)
        track = palette.windowText().color()
        track.setAlpha(88)
        p.setBrush(accent if self.isChecked() else track)
        p.drawRoundedRect(QRectF(4,4,42,22),11,11)
        progress = self.motion.currentValue() if self.motion.state() == self.motion.State.Running else float(self.isChecked())
        x = 6 + 20 * (1-progress if self.isRightToLeft() else progress)
        p.setBrush(QColor(0,0,0,48))
        p.drawEllipse(QRectF(x-0.5,6.5,19,19))
        p.setBrush(Qt.GlobalColor.white)
        p.drawEllipse(QRectF(x,6,18,18))


class StackGroups(QDialog):
    def __init__(self, parent, value):
        super().__init__(parent)
        self.setWindowTitle("Custom desktop groups")
        self.resize(530, 330)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Use one row per group. Unmatched files keep their built-in groups."))
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Group name", "Extensions (comma separated)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        for title, action in (("Add group", self.add_row), ("Remove selected", self.remove_rows),
                              ("Use built-in groups", lambda: self.table.setRowCount(0))):
            button = QPushButton(title)
            button.setAutoDefault(False)
            button.clicked.connect(action)
            actions.addWidget(button)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        try:
            for title, items in b.stack_rows(value):
                self.append(title, items)
        except ValueError:
            self.error.setText("Cannot read the saved groups. Cancel to keep them or enter new groups.")
        if not self.table.rowCount():
            self.append("", "")

    def append(self, name, items):
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column, text in enumerate((name, items)):
            self.table.setItem(row, column, QTableWidgetItem(text))

    def add_row(self):
        self.append("", "")
        self.table.setCurrentCell(self.table.rowCount()-1, 0)
        self.table.editItem(self.table.currentItem())

    def remove_rows(self):
        for row in sorted({item.row() for item in self.table.selectedItems()}, reverse=True):
            self.table.removeRow(row)

    def accept(self):
        try:
            self.value = b.stack_groups((self.table.item(i, 0).text(), self.table.item(i, 1).text())
                                        for i in range(self.table.rowCount()))
        except ValueError as exc:
            self.error.setText(str(exc))
            return
        super().accept()


class Settings(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mothership Glass")
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-theme"))
        self.resize(870,min(785,int(self.screen().availableGeometry().height()*.91)))
        self.setMinimumSize(660,495)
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
        body = QHBoxLayout()
        self.nav = QListWidget()
        self.nav.setAccessibleName("Settings pages")
        self.nav.setFixedWidth(164)
        self.nav.setSpacing(3)
        self.tabs = QStackedWidget()
        self.nav.currentRowChanged.connect(self.tabs.setCurrentIndex)
        body.addWidget(self.nav)
        body.addWidget(self.tabs,1)
        root.addLayout(body,1)
        self.page("Appearance","Choose app and Plasma colors. Higher transparency reveals more of the desktop.")
        box = QHBoxLayout()
        self.mode = QButtonGroup(self)
        for n, title in enumerate(("Dark","Light","Automatic")):
            button = QRadioButton(title)
            self.mode.addButton(button,n)
            box.addWidget(button)
        box.addStretch()
        self.form.addRow("Theme",box)
        self.mode.idClicked.connect(self.choose_theme)
        self.controls["light"] = (self.mode, lambda v: self.mode.button(2 if self.values["automatic"] else int(v)).setChecked(True))
        self.sun = QLabel()
        self.sun.setWordWrap(True)
        self.sun.setTextFormat(Qt.TextFormat.PlainText)
        self.form.addRow(self.sun)
        self.sun_timer = QTimer(self, interval=60000)
        self.sun_timer.timeout.connect(self.tick_sun)
        self.sun_timer.start()
        self.section("Transparency")
        for k,label in [("windows","Kvantum windows"),("menus","Kvantum menus"),
                        ("panels","Top bar"),("popups","Plasma popups")]:
            self.slider(k,label,"%")
        self.check("clear","Make the top menu bar completely clear")
        self.hint("Kvantum changes appear when you reopen apps. The wallpaper and icon theme stay unchanged.")
        self.section("Preset")
        self.immediate_button("Preview Snow Leopard setup", self.preset)
        self.hint("Stage dark glass, a reflective shelf, Stacks, quiet hover, left window buttons and faster animations. Apply saves them.")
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
        self.page("Dock","Choose a style for bottom panels. The same dock style is used in Light and Dark.")
        self.combo("dockStyle","Dock style",["Liquid Glass", "Snow Leopard Glass"],b.DOCK_STYLES)
        self.controls["dockStyle"][0].setAccessibleName("Dock style")
        self.dockNote = QLabel()
        self.dockNote.setWordWrap(True)
        self.form.addRow(self.dockNote)
        self.dock_visibility()
        self.section("Glass")
        self.slider("dockGlass","Transparency","%")
        self.check("BlurDocks","Blur dock backgrounds")
        self.slider("DockBlurStrength","Dock blur")
        self.section("Layout")
        self.slider("dockheight","Dock height"," px")
        self.check("dockfloating","Float the dock")
        self.check("dockWave","Magnify neighboring icons on Snow Leopard Glass")
        self.section("Task Manager")
        self.combo("groupingStrategy","Grouping",["Do not group","Group by application"])
        self.check("onlyGroupWhenFull","Group only when the dock is full")
        self.combo("iconSpacing","Icon spacing",["Small","Normal","Large"],[0,1,3])
        self.check("fill","Use all available panel space")
        self.check("showOnlyCurrentDesktop","Show windows on this desktop only")
        self.check("showOnlyCurrentScreen","Show windows on this screen only")
        self.check("showToolTips","Show window previews on hover")
        self.page("Stacks","Dock options need one Icons-Only Task Manager on a bottom panel. Desktop stacks need Folder View.")
        self.section("Dock")
        self.check("downloadsFan","Show the Downloads fan")
        self.hint("Click a recent item to open it, or drag it into a folder or app. Press Escape to close the fan.")
        self.check("trash","Show Trash in the dock")
        self.hint("Turning this off removes the Plasma widget. Files in Trash stay there.")
        self.check("quietHover","Quiet hover")
        self.hint("Hide task labels and previews on hover. Clicking a grouped app still opens its windows.")
        self.section("Desktop")
        self.check("desktopStacks","Group desktop files by kind")
        groups = QPushButton("Edit file extension groups…")
        groups.clicked.connect(self.edit_groups)
        self.form.addRow("Custom categories", groups)
        self.controls["stackGroups"] = (groups, lambda value: groups.setText(
            "Edit custom groups…" if value else "Add custom groups…"))
        self.hint("Click a stack to fan out its files. Drag a thumbnail or name to a folder or app. Scroll to see more files.")
        self.page("Desktop","Customize KRunner, window decorations and how applications open files.")
        self.check("freeFloating","Open KRunner in the middle of the screen")
        self.check("doubleClick","Double-click to open files and folders")
        self.check("overview","Enable KWin Overview")
        self.check("overviewReorder","Rearrange desktops in Overview")
        self.reorderNote = QLabel()
        self.reorderNote.setWordWrap(True)
        self.form.addRow(self.reorderNote)
        self.slider("animation","Animation duration","%")
        self.hint("100% is normal speed. Set 80% for faster transitions or 0% for no animation.")
        self.section("Window decorations")
        self.check("leftButtons","Place Close, Minimize and Maximize on the left")
        self.check("borderless","Remove window borders")
        self.hint("Turning either option off selects KDE defaults. Undo last apply restores your previous layout.")
        self.section("Keyboard shortcuts")
        self.check("runnerKey","Meta + Space opens KRunner")
        self.check("overviewKey","Ctrl + Up opens Overview")
        self.check("minimizeKey","Meta + M minimizes the active window")
        self.hint("Checked, unavailable shortcuts are already assigned outside Mothership. Only added keys are removed when you switch them off.")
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
        self.section("After capture")
        self.check("screenshotThumbnail","Show a floating thumbnail for saved screenshots")
        self.hint("Drag the preview into an app or click Annotate to open Spectacle. Dismissing it keeps the saved file.")
        self.shortcutNote = QLabel()
        self.shortcutNote.setWordWrap(True)
        self.shortcutNote.setTextFormat(Qt.TextFormat.PlainText)
        self.form.addRow(self.shortcutNote)
        self.page("Personalize","These actions take effect after confirmation. Finish any pending edits first. Use Plasma settings to change them again.")
        self.section("Orbit wallpapers")
        for mode in ("Night", "Day"):
            btn = QPushButton("Use Orbit " + mode)
            btn.setIcon(QIcon(str(extra.WALLPAPERS / ("Orbit-" + mode + ".jpg"))))
            btn.setIconSize(QSize(112,63))
            btn.clicked.connect(lambda _, m=mode: self.immediate(
                "Apply Orbit " + m + " to all screens?", lambda: extra.wallpaper(m)))
            self.form.addRow(btn)
        self.section("Installed themes")
        self.hint("Install WhiteSur separately to make it available here. Icon changes may need a new session.")
        self.immediate_button("Choose icon theme", lambda: self.pick_theme("icons"))
        self.immediate_button("Choose cursor theme", lambda: self.pick_theme("cursor"))
        self.section("Workspaces and dock")
        self.immediate_button("Arrange desktops in one row", lambda: self.immediate(
            "Create enough desktops to reach four and put all desktops in one row? Existing desktops are kept.",
            extra.four_desktops))
        self.immediate_button("Pin an application", self.pin_app)
        self.hint("Choose an installed launcher, including your own web apps. Right-click a dock icon to unpin it.")
        self.page("Integrations","Optional actions run after confirmation and are separate from Apply and Undo. Use the same button again to remove a managed integration.")
        self.managed = {}
        for key, title, hint in (
            ("picker","Spacebar Preview in file pickers","Select local files in a KDE portal Open dialog, including Telegram uploads. Space opens Quick Look. Sign out and back in after changes."),
            ("music","Apple Music","Open Music in its own window and dock icon. Full playback may require Widevine and a subscription."),
            ("photos","iCloud Photos","Browse iCloud Photos in a separate app with its own sign-in."),
            ("notes","Apple Notes","Open iCloud Notes in a separate app with its own sign-in."),
            ("nextcloud","Nextcloud","Use your own HTTPS server. The address stays in your local launcher."),
            ("files","Themed Files icon","Use the file manager icon from your current theme for Mothership Files."),
            ("guake","Guake on F12","Add a Plasma shortcut for Guake. Requires a free F12 key and Guake."),
            ("steam","Steam Games menu","Mirror Steam Flatpak game shortcuts and watch for changes with a systemd user service."),
            ("airplay","AirPlay discovery","Enable local network discovery for compatible AirPlay speakers at next login. Requires PipeWire RAOP and Avahi.")):
            self.managed[key] = (self.immediate_button(title, lambda _, k=key: self.integration(k)), title, hint)
            self.hint(hint)
        from assistant_settings import AssistantSettings
        self.page("ChatGPT", "Assistant changes take effect separately from Apply and Undo.")
        self.form.addRow(AssistantSettings())
        self.nav.setCurrentRow(0)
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

    def choose_theme(self, index):
        self.values["automatic"] = index == 2
        self.change("light", self.sunlight if index == 2 else bool(index))

    def tick_sun(self):
        self.refresh_sun()
        if self.values["automatic"] and self.sunlight is not None and self.values["light"] != self.sunlight:
            if not self.edits:
                # The background service may still be applying the transition.
                # Reload at most once per tick without losing a manual edit.
                self.reload()
            elif not self.start["values"]["automatic"]:
                self.change("light", self.sunlight)

    def refresh_sun(self):
        self.sunlight = None
        try:
            place, self.sunlight, events = solar.schedule()
            def clock(instant):
                value = QTime(instant.hour, instant.minute).addSecs(60 if instant.second >= 30 else 0)
                return QLocale().toString(value, QLocale.FormatType.ShortFormat)
            times = [("Sunrise " if rising else "Sunset ") + clock(t) for rising, t in events]
            if not times:
                times = ["Light all day" if self.sunlight else "Dark all day"]
            self.sun.setText("  ·  ".join([place.city, *times]) +
                             "\nLight at sunrise, Dark at sunset. Times use your time zone’s reference city.")
        except (ValueError, OSError) as exc:
            self.sun.setText(str(exc))
        self.refresh()

    def preset(self):
        edits = {k:v for k,v in b.desktop.SHELF.items() if k in self.start["available"]}
        if "light" in edits:
            edits["automatic"] = False
        self.fill(self.values | edits)
        self.notice("Snow Leopard preset staged for available controls. Review the Dock, Stacks and Desktop pages before applying.")

    def immediate_button(self, label, fn):
        btn = QPushButton(label)
        btn.clicked.connect(fn)
        self.form.addRow(btn)
        return btn

    def immediate(self, question, fn, note="Done."):
        if self.edits or b.PENDING.exists():
            self.notice("Apply, reset or restore pending changes first.")
            return
        if QMessageBox.question(self,"Mothership Glass",question) == QMessageBox.StandardButton.Yes:
            self.execute(fn, note)

    def pick_theme(self, kind):
        names = extra.themes(kind)
        if not names:
            self.notice("No installed themes found.")
            return
        choice, ok = QInputDialog.getItem(self,"Installed themes","Theme",names,0,False)
        if ok:
            self.immediate("Use " + choice + "?", lambda: extra.select_theme(kind, choice))

    def pin_app(self):
        ids = sorted({p.name for root in extra.ROOTS for p in (root/"applications").glob("*.desktop")
                      if p.is_file()})
        if not ids:
            self.notice("No installed launchers found.")
            return
        choice, ok = QInputDialog.getItem(self,"Pin an application","Installed launcher",ids,0,True)
        if ok and choice in ids:
            self.immediate("Pin " + choice + " to the dock?", lambda: extra.pin(choice, self.start["targets"]))
        elif ok:
            self.notice("Choose a launcher from the list.")

    def integration(self, key):
        button, title, hint = self.managed[key]
        enable = button.property("install")
        site = ""
        if enable and key == "nextcloud":
            site, ok = QInputDialog.getText(self, "Nextcloud", "HTTPS server address without credentials")
            if not ok:
                return
        detail = hint if enable else "Only files managed by this integration will be removed."
        if key in extra.APPLE and not enable:
            detail = "Only the launcher will be removed. Sign out in the app first to end its saved session."
        note = "Discovery settings take effect at next login." if key == "airplay" else "Integration updated."
        if key == "picker":
            note = "File picker previews will update at your next login."
        self.immediate(button.text() + "?\n\n" + detail, lambda: extra.configure(key, enable, site), note)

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
        self.nav.addItem(title.replace("&&", "&"))
        self.tabs.addWidget(scroller)
        self.form=QFormLayout(content)
        self.form.setContentsMargins(16,14,18,14)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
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

    def dock_visibility(self):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        toggle = self.autoHide = DockSwitch()
        choice = self.whenOff = QComboBox()
        choice.setAccessibleName("Dock visibility when auto-hide is off")
        choice.addItem("Always visible", "none")
        choice.addItem("Dodge windows", "dodgewindows")
        layout.addWidget(toggle)
        layout.addSpacing(10)
        label = QLabel("When off")
        label.setBuddy(choice)
        layout.addWidget(label)
        layout.addWidget(choice)
        layout.addStretch()
        self.form.addRow("Auto-hide Dock", row)

        def display(value):
            off = self.start["raw"].get("dockWhenOff") if value == "autohide" else value
            choice.setCurrentIndex(choice.findData(off if off in ("none","dodgewindows") else "dodgewindows"))
            toggle.setChecked(value == "autohide")

        toggle.toggled.connect(choice.setDisabled)
        toggle.toggled.connect(label.setDisabled)
        toggle.clicked.connect(lambda on: self.change("dockhiding", "autohide" if on else choice.currentData()))
        choice.activated.connect(lambda i: self.change("dockhiding", choice.itemData(i)))
        self.controls["dockhiding"] = (row, display)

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
        for key,(btn,title,hint) in self.managed.items():
            install = not extra.owned(key)
            btn.setProperty("install", install)
            btn.setText(("Add " if install else "Remove ") + title)
        self.shortcutNote.setText(self.start.get("shortcut_note", ""))
        self.shortcutNote.setVisible(bool(self.shortcutNote.text()))
        self.fill(self.start["values"])
        self.refresh_sun()
        self.notice(" ".join(self.start["notes"]))

    def notice(self,text):
        self.message.setText(text)
        self.message.setVisible(bool(text))

    def fill(self,values):
        self.loading=True
        self.reapply=set()
        self.values=values.copy()
        for k,(control,setter) in self.controls.items():
            setter(values[k])
        self.loading=False
        self.refresh()

    def change(self,key,value):
        self.values[key]=value
        # KDE can already be light while using Breeze instead of Mothership.
        # Explicitly choosing the current mode or dock should restore our style.
        if key in ("light", "dockStyle") and not b.profile_active(self.start):
            self.reapply.add(key)
        self.refresh()

    def refresh(self):
        allowed=self.start["available"]
        clear_active="clear" in allowed and self.values["clear"]
        for k,(control,_) in self.controls.items():
            enabled=k in allowed and not (k=="panels" and clear_active) and not (k=="dateDisplayFormat" and not self.values["showDate"]) and not (k=="BodyRefractionStrength" and not self.values["BodyRefraction"])
            for widget in (control.buttons() if k=="light" else [control]):
                widget.setEnabled(enabled)
                widget.setToolTip("Unavailable with the current desktop configuration" if k not in allowed else "")
        auto = self.mode.button(2)
        auto.setEnabled("automatic" in allowed and "light" in allowed and getattr(self, "sunlight", None) is not None)
        auto.setToolTip("Approximate local times. Updates when your time zone changes." if auto.isEnabled()
                        else "Requires a city-based time zone, both Mothership themes and a systemd user session.")
        if "light" not in allowed and "automatic" in allowed and self.start["values"]["automatic"]:
            manual = self.mode.button(int(self.start["values"]["light"]))
            manual.setEnabled(True)
            manual.setToolTip("Stop automatic switching and keep the current appearance.")
        reorder = self.controls["overviewReorder"][0]
        if "overviewReorder" not in allowed:
            self.reorderNote.setText("Requires KWin 6.8 and the Mothership Overview Reorder script with its native helper.")
        elif not self.values["overview"]:
            reorder.setEnabled(False)
            self.reorderNote.setText("Enable KWin Overview to use desktop dragging.")
        else:
            self.reorderNote.setText("Drag a desktop thumbnail to its new position. Release outside the strip to cancel.")
        self.edits={k:v for k,v in self.values.items() if k in allowed and
                    (v!=self.start["values"][k] or k in self.reapply)}
        if "light" in self.edits and self.values["automatic"]:
            # A Light/Dark edit alone means manual override to the backend.
            self.edits["automatic"] = True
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

    def edit_groups(self):
        dialog = StackGroups(self, self.values["stackGroups"])
        if dialog.exec():
            self.controls["stackGroups"][1](dialog.value)
            self.change("stackGroups", dialog.value)
        dialog.deleteLater()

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
            if (b.desktop.DEFAULTS.keys() & self.edits.keys()) - {"overview", "overviewReorder"}:
                note+=" Some apps and KRunner may need a new session."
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
    if "--assistant" in sys.argv:
        from assistant import run
        return run(app)
    if "--chatgpt" in sys.argv:
        from assistant_settings import AssistantSettings
        settings = AssistantSettings()
        settings.resize(530, 550)
        settings.show()
        return app.exec()
    try:
        window=Settings()
    except Exception as exc:
        QMessageBox.critical(None,"Mothership Glass",str(exc))
        return 1
    window.show()
    return app.exec()


if __name__=="__main__":
    sys.exit(main())
