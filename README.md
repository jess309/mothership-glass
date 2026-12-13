# Mothership Glass

A dark theme for KDE Plasma 6. The top menu bar lets the wallpaper show through. Drop-down menus keep a denser tint for legibility, while the floating dock picks up the colors beneath it. Pair it with standard KDE Blur or the optional [Glass KWin effect](https://github.com/4v3ngR/kwin-effects-glass) for refraction.

![Theme preview with the transparent menu bar, menu and glass dock](docs/preview.png)

*Preview rendered from the theme's Plasma frames. The live refraction depends on your compositor.*

The source build includes [Control Center](#control-center), [Mothership Files](#mothership-files) and [optional gestures, window placement, a panel layout and Spacebar file previews](#optional-desktop-features). The appearance and desktop integrations can be used independently.

## Arch Linux · x86_64

Use the package and checksum file from the same build. The [GitHub releases](https://github.com/jess309/mothership-glass/releases) list the features in each published build. Mothership Files requires version 1.1.0 or later. For Control Center, build from this checkout or use a package version 1.2.0 or later.

```sh
sha256sum --check SHA256SUMS
sudo pacman -U ./mothership-glass-1.1.0-1-x86_64.pkg.tar.zst
```

To build from a complete source archive or checkout with base-devel installed, review [PKGBUILD](PKGBUILD) and run `makepkg -si` in the project directory as a regular user.

Installation adds Mothership Files, Plasma widgets, theme assets, disabled KWin scripts, a Quick Look service menu in Dolphin and the commands below. It leaves your default file manager, gestures, device permissions and panels unchanged.

## Mothership Files

Open **Mothership Files** from the application launcher. You can also run `mothership-files` with a folder to browse or a filename to reveal. The browser uses Qt 6 and KDE KIO. It requests blur behind its translucent window from the compositor. Its file and folder icons come from your current KDE theme.

| Shortcut | View |
| --- | --- |
| Ctrl+1 | Icons with adjustable thumbnails |
| Ctrl+2 | List with sortable fields. Right-click a header to choose size, modification date and kind. |
| Ctrl+3 | Columns. Single-click a folder to show the next level, or a file to see a preview. Use the arrows to navigate. |
| Ctrl+4 | Gallery with a large preview and filmstrip |

**Ctrl+J** opens View Options. Choose two to five columns, drag the dividers to resize them and use the bottom slider to zoom. Turn on **Remember View per Folder** for separate view choices. The browser saves settings and pinned local folders in `$XDG_CONFIG_HOME/mothership-files.conf` (normally `~/.config/mothership-files.conf`). Per-folder views use a hash of the folder URL. Favorites store their paths locally.

**Space** opens Quick Look on selected local items. **Ctrl+F** filters names in the current folder. **Ctrl+L** edits the location, **Ctrl+H** shows hidden files, **Ctrl+T** opens a tab and **Ctrl+Shift+N** creates a folder. Use the context menu for Favorites, Get Info, Rename, copy and move operations, or Move to Trash. Delete requests confirmation before moving local items to Trash.

## Apply the theme

Run the command you want from a terminal inside your Plasma session. The first change saves the current style names and the effect settings it manages. Save any custom edits to your color scheme under a name in System Settings before applying.

| Command | Result |
| --- | --- |
| `mothership-glass apply` | Apply the dark Plasma style, palette, Kvantum style and Aurorae decoration with KDE Blur. |
| `mothership-glass glass` | Apply the theme and refraction preset. Fall back to KDE Blur if the effect cannot load. |
| `mothership-glass blur` | Switch to KDE Blur without changing the theme. |
| `mothership-glass status` | Show the current style, active effects and backup status. |
| `mothership-glass restore` | Restore the previous named styles and managed effect settings. |

Reopen running apps to pick up the Qt style. For a **clear menu bar**, enter panel edit mode and add **Mothership Clear Menu Bar** once to the top panel. Skip this step if you used the included panel layout to create your top bar. The widget takes no space. Its background rule applies only to the top edge while the Mothership Glass Plasma style is selected. The dock, popups and individual window title bars retain their own backgrounds. The widget leaves your layout, wallpaper, shortcuts and icons alone.

For the glass look, choose Translucent in panel settings. For the dock, also enable Floating. Use **System Settings → Window Decorations** to arrange window controls.

## Control Center

**Mothership Control Center** puts display brightness, sound, microphone, Wi-Fi, Bluetooth, one-hour Focus and media controls in a single popup. The tray section follows running apps. Right-click an app for its menu. The popup uses the Plasma theme and KWin compositor for transparency and blur.

Tested on Plasma 6.8.4 with Wayland. The widget uses private Plasma APIs that can change between versions. On Arch, install `plasma-pa`, `plasma-nm`, `powerdevil` and `bluez-qt` before adding it or creating the optional panel layout.

On an existing top panel, enter **Edit Mode** and add **Mothership Control Center** once, immediately to the right of **System Tray**. Keep the tray widget installed. It supplies the live icons and native menus. Its separate row of icons disappears when you leave Edit Mode and returns if you remove Control Center.

For a centered time and date, enable **Show date** in Digital Clock settings and put an expanding panel spacer on each side of the clock. Keep the tray and Control Center to the right of the second spacer.

## Optional desktop features

Enable only the pieces you want as your desktop user. Each feature except the panel layout has a matching disable command, such as `mothership-ux swipe-off`.

| Command | Behavior |
| --- | --- |
| `mothership-ux panels` | Add a 32-pixel global menu bar and 66-pixel floating, window-dodging dock on screen 0. Skip any edge with a panel already on it. |
| `mothership-ux swipe` | Swipe up with three fingers to open KWin Overview, with desktops above the spread-out windows. Enable the Overview effect in System Settings first. |
| `mothership-ux pinch` | Pinch inward with five fingers to toggle the full-screen Application Dashboard. See the hardware setup below. |
| `mothership-ux height` | Center new, resizable windows and cap their initial height at 80% of the usable screen. You can resize them afterward. This can restore a window that would normally open maximized. |
| `mothership-ux dolphin` | Bind Space to Quick Look and Shift+Space to selection mode in Dolphin's default shortcut scheme. Close Dolphin windows first. |
| `mothership-ux desktop` | Bind Space to Quick Look for selected local files in Plasma Desktop Folder View. Log out and back in after changing this option. |

The optional top panel puts the application launcher and Global Menu on the left, the time and date in the center and Control Center on the right. It includes the tray host and clear-bar widget. The dock uses Icons-only Task Manager and Application Dashboard. On a desktop with an existing bottom panel, configure that panel manually or add an **Application Dashboard** widget to it. You can remove new panels in Plasma Edit Mode. No personal launchers, account settings, wallpapers or shortcuts are imported.

### File previews

Select a local file and press **Space**. Press **Space** again or **Esc** to close, or use **←** and **→** to browse a selection or nearby files. Preview images, PDFs, plain text, audio, video, directories and archive listings. Several Office and OpenDocument formats show extracted text rather than full document layout. Installed Qt codecs determine media support. The viewer also runs directly as `mothership-quicklook path/to/file`.

Dolphin uses a KIO service menu. The Desktop feature needs `plasma-desktop`, `plasma5support` and `python-pyqt6`. It generates a per-user override of the installed Folder View, checks for existing customizations and leaves the system files alone. It only binds Space when a selection has focus outside the rename editor and quick search. Run `mothership-ux desktop-off` before a Plasma upgrade, then enable it again if the new version is compatible. Existing third-party Folder View overrides must be managed separately.

### Five-finger trackpad setup

This opt-in helper targets the Apple Magic Trackpad 2 model with vendor and product IDs `05ac:0265`. These two IDs identify a hardware model. No serial number or Bluetooth address is used. The three-finger swipe uses KWin directly and requires no input-device permissions.

The helper reads multitouch events on the matching device without grabbing it. It runs as your user, verifies the device after opening it, and calls the local Plasma session over D-Bus. It does not record touches. It needs the Application Dashboard widget on a panel and read access to the trackpad. If the device is already readable, run `mothership-ux pinch` directly.

Otherwise, install `acl`, generate the rule as your desktop user and inspect it before installing it. It grants that Linux account read access to every matching trackpad even when the session is inactive. Use this only on a machine where that is appropriate. No membership in the input group is needed.

```sh
mothership-ux trackpad-rule > 71-mothership-trackpad.rules
cat 71-mothership-trackpad.rules
sudo cp --no-clobber 71-mothership-trackpad.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
```

Reconnect the trackpad and run `mothership-ux pinch`. The user service starts now and at login. Use `systemctl --user status mothership-pinch.service` to check it. To undo, run `mothership-ux pinch-off`. If you installed the rule above, remove only that rule, reload udev rules and reconnect the trackpad to clear the device permission.

## Refraction and compatibility

The optional native plugin is distributed separately as [kwin-effects-glass-git](https://aur.archlinux.org/packages/kwin-effects-glass-git). Review its recipe and build it against the installed KWin version. Avoid installing multiple packages providing the same plugin. The theme was tested with Plasma 6.8.4 on Wayland. Apps that paint their own opaque surfaces may stay opaque.

Glass mode adds a per-user check at login. If the effect is unavailable after Plasma starts, the check switches to KDE Blur. It cannot recover a compositor crash before login. After a KWin upgrade, rebuild the plugin before enabling Glass again. To disable it from a text console, run as your desktop user before logging back in.

```sh
kwriteconfig6 --file kwinrc --group Plugins --key glassEnabled false
kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled true
```

## Other distributions and removal

The files in [share](share) follow the standard data directories for Plasma, Aurorae and Kvantum. For a manual install, copy the theme folders into the corresponding user data directories and select each component via System Settings and Kvantum Manager. The command-line controller requires Python 3, Qt 6 D-Bus tools, KConfig and the Plasma apply tools.

Before uninstalling, disable any integrations you enabled with the corresponding `-off` commands. Remove the optional trackpad rule if you installed it. Then run `mothership-glass restore` and remove Control Center and the clear menu bar widget if you added them. On Arch, run `sudo pacman -R mothership-glass`.

See [contributing](CONTRIBUTING.md) for the tests and [credits](CREDITS.md) for the artwork and license. Licensed under [GPL-3.0-only](LICENSE).
