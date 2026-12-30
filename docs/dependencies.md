# Mothership Glass dependencies

This guide covers the **current source build** on Arch Linux x86_64. For the published binary, use the [1.5.2 dependency list](https://github.com/jess309/mothership-glass/blob/v1.5.2/docs/dependencies.md).

Use an up-to-date system with Plasma 6 and a user D-Bus session for live controls. The project was tested with Plasma 6.8.4 on Wayland. Other distributions may split Qt, KDE libraries, headers and QML modules differently.

## Required by the complete Arch package

| Component | Arch packages and purpose |
| --- | --- |
| Shell, compositor and themes | `plasma-workspace>=6` supplies Plasma, KRunner and the apply tools. `kwin` supplies the compositor, effects and scripts. `aurorae` and `kvantum` provide window decorations and Qt styles. |
| Plasma widgets and configuration | `libplasma`, `kirigami`, `ksvg`, `kcmutils`, `kconfig`, `kservice`, `qt6-tools`. Includes the KConfig tools, kbuildsycoca6 and qdbus6. |
| Qt and settings | `python` (use 3.11 or later for tests), `python-pyqt6`, `qt6-base`, `qt6-declarative` (Qt Quick, Controls, Shapes, Effects, QtCore, QtQml.Models and Qt.labs.folderlistmodel), `qt6-svg`. |
| Files and Quick Look | `kio`, `kio-extras`, `kcoreaddons`, `kwidgetsaddons`, `kwindowsystem`, `kitemviews`, `kjobwidgets`, `qt6-webengine` (Qt PDF and PDF Widgets), `qt6-multimedia`, `libarchive`. |
| Native runtime | `glibc`, `gcc-libs`. |

The [package recipe](../PKGBUILD) lists the direct dependencies. Use `pacman -Qip ./mothership-glass-1.5.2-1-x86_64.pkg.tar.zst` to check a downloaded package before installing it.

## Optional features

The assistant's optional computer actions use the normal desktop account. Build both the voice and private browser helpers with `python3 tools/install-settings.py --voice`. Install the matching Control Center widget for Focus and windows. Volume uses PipeWire's `wpctl`, playback uses python-dbus and MPRIS, app launches use Gio, and accessibility uses python-gobject with AT-SPI 2 (`at-spi2-core`). PDF extraction uses `pdftotext` (`poppler`). The calendar reader uses `recurring-ical-events` and its dependencies. They can be installed in a user directory with `python3 -m pip install --target "${XDG_DATA_HOME:-$HOME/.local/share}/mothership-glass/calendar-libs" recurring-ical-events` from a virtual environment.

Install the extras for the features you use. For a desktop with all the panel controls, add the following packages.

```sh
sudo pacman -S --needed plasma-desktop systemsettings breeze plasma-pa plasma-nm powerdevil bluez-qt
```

| Feature | Requirements and limitations |
| --- | --- |
| ChatGPT assistant | Install the [Codex CLI](https://developers.openai.com/codex/cli/) with [App Server](https://developers.openai.com/codex/app-server/) support. A compatible ChatGPT account is required. Voice uses experimental version 3 WebRTC, Qt WebEngine, Qt Multimedia and PipeWire’s `pw-record`. For the user-only installer, add `--voice` with GCC, pkgconf and `qt6-webengine` installed. Global shortcuts require Plasma and `busctl`. |
| Hey, Aster | Optional on x86-64 Linux. Requires ChatGPT voice, GCC, Plasma screen lock, PipeWire, logind and systemd user services. Run `python3 tools/install-wake.py` from source. It downloads the [sherpa-onnx core 2.0.4](https://pypi.org/project/sherpa-onnx-core/2.0.4/) native libraries and [GigaSpeech English keyword model](https://k2-fsa.github.io/sherpa/onnx/kws/index.html), checks both SHA-256 digests and builds a per-user detector. No Python speech dependencies or cloud detection keys are required. |
| Aster voice orb | Qt Quick and `layer-shell-qt` position the indicator on Plasma Wayland. If the QML component is unavailable, voice continues in the regular chat window. |
| Aster terminal | Requires a systemd user session, Plasma screen lock, logind, coreutils and procps-ng. Git checks need Git, bubblewrap and unprivileged user namespaces. Interactive commands use Bash. See [terminal access](../README.md#terminal-access). |
| Mothership settings | `systemsettings` for the KDE entry. The standalone `mothership-settings` window also works directly. Light mode uses `breeze` (Breeze Light) and KvMojaveLight from `kvantum`. |
| Stacks, Trash and dock | `plasma-desktop` supplies Folder View, Icons-Only Task Manager, Trash and Application Dashboard. Use a bottom panel with one Icons-Only Task Manager. Desktop grouping needs the matching screen’s Folder View in the current activity. The Downloads path comes from Qt standard paths. No background file organizer is required. |
| Glass, glow and reflections | KDE Blur ships with KWin. Refraction requires the separately built [Glass effect](https://github.com/4v3ngR/kwin-effects-glass) (`kwin-effects-glass-git` on the AUR) compatible with your KWin build. Use a functioning GPU driver and hardware-accelerated Qt Quick and KWin for contour lighting and the shared dock hover animation. The shelf widget is included. Private widget interfaces can change across Plasma releases. |
| Control Center and optional top panel | Install **all four** QML providers before adding the widget or running `mothership-ux panels` — `plasma-pa`, `plasma-nm`, `powerdevil`, `bluez-qt`. Audio requires PulseAudio or PipeWire with PulseAudio support, wireless controls need NetworkManager and BlueZ services and corresponding hardware, and brightness requires supported displays. Media controls depend on a player exposing MPRIS. Keep Plasma’s tray with Notifications enabled. |
| Automatic appearance | `tzdata` supplies reference cities and local time rules. A `systemd` user session runs `mothership-solar.service` only for accounts that enable Automatic. Select Light or Dark and apply before uninstalling the settings helper. |
| Keyboard and workspaces | Plasma’s global shortcut service (`kglobalacceld`), `systemd` for busctl and KWin. KRunner ships with plasma-workspace. Enable Overview for Ctrl+Up. Add `guake` for F12. The floating thumbnail uses Spectacle’s saved screenshot signal, Qt Quick, `layer-shell-qt` and a systemd user service. Screenshot keys need `spectacle`, `libxkbcommon` and an active Plasma keyboard layout with usable shifted number keys. |
| Icons, cursors and wallpaper | Two original Orbit images are included. The chooser reads installed themes in XDG icon directories. Optional [WhiteSur icons](https://github.com/vinceliuice/WhiteSur-icon-theme) and [WhiteSur cursors](https://github.com/vinceliuice/WhiteSur-cursors) are separate downloads under their own licenses. Other installed themes work too. |
| Apple Notes, Apple Music and iCloud Photos | The current package builds `mothership-webapp`. Install `chromium` or Google Chrome (native or Flatpak) and enable XWayland (`xorg-xwayland`) on Plasma Wayland. The helper prefers native browsers. Each service signs in through its own browser profile. Apple Music playback may need a subscription and Widevine. To add the helper to a [user-only installation](../README.md#mothership-settings), install `gcc`, `pkgconf`, `qt6-base` and `kwindowsystem`, then run `python3 tools/install-settings.py --web-apps`. |
| Nextcloud | Access to your own server and a browser. Native `chromium` or Chrome, or their `flatpak` versions, can open app windows. Otherwise `xdg-utils` opens your default browser. Use an HTTPS host, optional port and simple path. No credentials belong in the address. |
| Steam Games menu | `flatpak`, Steam (`com.valvesoftware.Steam`), its generated game shortcuts and a running `systemd` user manager. Create a game shortcut in Steam first. The watcher needs the standard Steam Flatpak data location, /usr/bin/python3, /usr/bin/flatpak and sleep from coreutils. |
| AirPlay audio discovery | PipeWire with `pipewire-audio`, `pipewire-zeroconf` (RAOP discovery and sink modules), an active session manager such as WirePlumber, `avahi` with avahi-daemon running, multicast DNS on a trusted LAN and a compatible RAOP receiver. Some speakers require authentication or support only AirPlay 2. Discovery cannot guarantee playback. Select an output yourself after a new login. |
| Spacebar Preview in file pickers | The full package includes an optional Qt 6 generic plugin built with Qt 6 moc from qt6-base and KIO File Widgets. Requires `xdg-desktop-portal`, `xdg-desktop-portal-kde` using the KDE FileChooser backend and the `plasma-xdg-desktop-portal-kde.service` systemd user unit. Flatpak clients such as Telegram must use that backend. The user-only settings installer does not compile the plugin. |
| Previews | Install `qt6-multimedia-ffmpeg` or another Qt multimedia backend for playback. Qt image plugins such as `qt6-imageformats` add formats. `dolphin` is needed for Dolphin shortcuts. Downloads preview uses `plasma5support`. Desktop Spacebar preview also uses `plasma-desktop` and `plasma5support`. |
| Overview reordering | Optional in source builds with KWin 6.8.x and Qt 6.12 or newer. Uses the installed KWin headers, Qt Quick, Qt QML, Qt D-Bus, moc and a C++23 compiler. Enable Overview and the Mothership Overview Reorder script. A KWin upgrade may require a rebuild or port. |
| Gestures | KWin Overview and a supported touchpad for three-finger swipe. Five-finger pinch and two-finger notification history require the supported Magic Trackpad 2, Wayland, read access to that input device via udev and `acl`, `systemd` user services, `dbus` (dbus-send), Application Dashboard or the tray notification widget respectively. See the [trackpad setup](../README.md#magic-trackpad-setup). |
| Clipboard sync | Optional across computers. Linux needs Wayland, `wl-clipboard>=2.2`, `python-dbus`, `python-gobject`, `openssl>=3`, systemd user services, logind and Plasma screen locking. The Mac needs Python 3.10+, OpenSSL 3+, Apple Command Line Tools and an unlocked graphical session on the same trusted IPv4 LAN. See [pairing and removal](clipboard.md). |

## Source, testing and release builds

- Install Arch `base-devel` with makepkg, fakeroot, Bash, coreutils, findutils, sed, grep, gzip, binutils, `gcc` (C++20) and `pkgconf`, plus pacman, libarchive (bsdtar) and zstd. Run `makepkg -si` as an ordinary user in the complete checkout or extracted source. It resolves the package dependencies and runs the tests.
- For other distributions, install matching development headers for the Qt 6 modules listed above, Qt Network, Concurrent, D-Bus, Widgets, PDF Widgets, Multimedia Widgets and the KDE Frameworks 6 libraries in [the Files build script](../src-files/build.sh). The Arch build scripts assume Arch include paths.
- Tests use Python unittest, PyQt6 with Qt Quick and SVG, KSvg and OpenSSL 3 or newer. The clipboard tests use temporary certificates and loopback sockets. The isolated Wayland check also needs KWin, Mesa software rendering, `dbus-run-session` and the Linux clipboard dependencies.
- See [Contributing](../CONTRIBUTING.md) for test commands and tour rendering requirements. Release staging needs Git and a clean committed checkout. You can build from a source archive without a GitHub account.
