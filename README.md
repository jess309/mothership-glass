# Mothership Glass

**[▶ Watch the 38-second tour with sound](https://cdn.jsdelivr.net/gh/jess309/mothership-glass@01257067f42e12ea923ef17802cbf8cc74f49b9d/docs/mothership-glass.mp4)** · [Download MP4](https://raw.githubusercontent.com/jess309/mothership-glass/01257067f42e12ea923ef17802cbf8cc74f49b9d/docs/mothership-glass.mp4) · 1080p · Original piano jazz

<a href="https://cdn.jsdelivr.net/gh/jess309/mothership-glass@01257067f42e12ea923ef17802cbf8cc74f49b9d/docs/mothership-glass.mp4">
<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="docs/effects.webp">
  <img src="docs/preview.png" alt="Play the Mothership Glass tour with sound. An open desktop stack sits above the reflective Snow Leopard Glass dock.">
</picture>
</a>

A glass desktop for KDE Plasma 6. Fan out a stack, drag a photo into Mothership Files and press **Space** for a full preview. Choose a reflective shelf or a rounded dock, with a clear menu bar and Control Center above.

**[Download the latest release](https://github.com/jess309/mothership-glass/releases/latest)** · [1.5.2 release notes](docs/release-1.5.2.md) · [Dependencies by feature](docs/dependencies.md)

[View the still](docs/preview.png) · [Compare the docks](#dock-styles) · [Open the settings guide](#mothership-settings)

The tour shows the current source build. [Desktop reordering](#rearrange-desktops-in-overview) requires KWin 6.8 with Qt 6.12 or newer. Check the [release notes](https://github.com/jess309/mothership-glass/releases) for packaged features.

<details>
<summary>Tour chapters and setup guides</summary>

| Time | Try it |
| --- | --- |
| 0:02 | Page through [desktop stacks](#stacks-and-the-snow-leopard-preset) and drag a photo into a folder. |
| 0:07 | Open the [Downloads fan](#stacks-and-the-snow-leopard-preset) from the dock and drag a second photo into the folder. |
| 0:10 | Switch between Icons, List, Columns and Gallery in [Mothership Files](#mothership-files). |
| 0:15 | Press **Space** for [Quick Look](#file-previews), then use the arrow keys to browse. |
| 0:18 | Capture a region with the optional [Spectacle shortcuts](#screenshot-shortcuts). |
| 0:21 | Drag a desktop thumbnail in [KWin Overview](#rearrange-desktops-in-overview). |
| 0:25 | Drop a file into a compatible text field to insert its path. |
| 0:27 | Copy text from Linux to a paired Mac with the [optional clipboard bridge](docs/clipboard.md). |
| 0:30 | [Swipe inward with two fingers](#magic-trackpad-setup) to open notification history. |
| 0:33 | Adjust sound in [Control Center](#control-center) and compare [Snow Leopard Glass and Liquid Glass](#dock-styles). |

The tour uses sample files, the project's QML components and offscreen renders of Files and Quick Look. Gestures, window movement and clipboard transfers are illustrated. Live blur and refraction depend on your compositor.

</details>

**New in 1.5.2** · On the [Snow Leopard Glass dock](#dock-styles), a soft blue glow follows each icon's outline. Apps, Application Dashboard, Downloads and Trash grow by 8% on hover. Trash uses the same scale as the other dock icons and keeps its full drop target. New docks start with window thumbnails turned off.

**Copy across Linux and Mac.** The [optional clipboard bridge](docs/clipboard.md) shares text between paired computers on your LAN. If your Mac already uses Universal Clipboard with an iPhone or iPad, it can bridge that text too. It is disabled by default, uses your own locally generated credentials, and needs an awake, unlocked Mac.

Use [KDE Blur](#refraction-and-compatibility) or add the [Glass KWin effect](https://github.com/4v3ngR/kwin-effects-glass) for refraction. Choose your [desktop and app integrations](#personalize-and-integrations) independently. [Window placement, gestures and a panel layout](#optional-desktop-features) are optional.

## Arch Linux · x86_64

See the [dependency guide](docs/dependencies.md) for required packages, optional services, hardware and source builds. Use the package and checksum file from the same build. Substitute the filename you downloaded in the example below. The [GitHub releases](https://github.com/jess309/mothership-glass/releases) list the features in each published build. Mothership Files requires version 1.1.0 or later. Control Center requires 1.2.0 or later. For the settings, dock styles and notification gesture shown here, build from this checkout or use version 1.3.0 or later. [Screenshot shortcuts](#screenshot-shortcuts) require 1.3.1 or later.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.5.2-1-x86_64.pkg.tar.zst
```

To build from a complete source archive or checkout with base-devel installed, review [PKGBUILD](PKGBUILD) and run `makepkg -si` in the project directory as a regular user.

Installation adds Mothership Files, Plasma widgets, theme assets, disabled KWin scripts, a Quick Look service menu in Dolphin and the commands below. It leaves your default file manager, gestures, device permissions and panels unchanged.

Since version 1.4.0, the package also installs `mothership-clipboard` and an inactive Linux user service. Clipboard sync stays off until you pair and explicitly start both computers. Follow the [setup, privacy and removal guide](docs/clipboard.md); no Mac is required for the rest of the product.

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

## Mothership settings

Open **System Settings → Colors & Themes → Mothership Glass** or search for **Mothership Glass**. KDE opens the controls in a dedicated window. The application launcher also lists **Mothership Glass Settings**. The packaged command is `mothership-settings`.

| Page | Controls |
| --- | --- |
| Appearance | Choose Light, Dark or Automatic. Adjust transparency separately for Kvantum windows, Kvantum menus, the top bar and Plasma popups. Turn off the fully clear bar to adjust its tint. |
| Liquid Glass | Adjust blur, refraction, brightness, saturation, contrast, edge lighting and highlights when the compatible Glass effect is loaded. |
| Menu bar & clock | Change the top panel height, floating behavior, date position and seconds. |
| Dock | Choose Liquid Glass or Snow Leopard Glass. Set transparency, dock blur, height, floating behavior, auto-hide, grouping, spacing, window filters and thumbnails. |
| Stacks | Toggle the Downloads fan, desktop file grouping, native Trash and quiet hover independently. |
| Desktop | Configure KRunner, Overview, desktop reordering, click behavior, keyboard shortcuts, animation duration and window borders and buttons. |
| Control Center | Keep tray icons inside the popup or show the panel tray too. Choose the column count and toggle labels, media and system tools. |
| Screenshots | Add or remove three macOS-style Spectacle shortcuts without replacing your existing bindings. |
| Personalize | Choose a wallpaper, installed icons and cursors, arrange workspaces and pin installed apps. |
| Integrations | Add or remove optional app launchers, the Files icon override, Steam Games watcher, Guake shortcut and AirPlay discovery. |

The preview is an illustration. **Apply** saves changes. **Reset** discards pending edits. **Defaults** stages the Mothership defaults. **Undo last apply** restores the settings touched by the last successful change. Reopen running apps to refresh Kvantum. Applications that draw their own backgrounds may ignore transparency. Personalize and Integrations run separate confirmed actions outside Apply and Undo. Finish any pending edits before using those pages.

The settings module is included in the package. For a user-only install on an existing Mothership desktop, run the following from the checkout.

```sh
python3 tools/install-settings.py
systemsettings kcm_mothership
```

The user installer adds the settings window, menu entries, ringed-planet icon, Orbit wallpapers, Dock Reflections and Stacks widgets. It leaves the active desktop unchanged. It requires Python 3 with PyQt6 (Qt Widgets and Qt SVG), KDE System Settings, Qt 6 D-Bus tools and KDE Frameworks 6 configuration tools. The full package also installs the assets and widgets. For manual installs, update the Mothership widgets you use from `share/plasma/plasmoids` and log out and back in if Plasma has cached an older copy. A user-installed widget takes precedence over its system package. Close and reopen System Settings after installation.

Light mode uses Breeze Light and the installed KvMojaveLight Kvantum theme. Dark mode uses the Mothership Glass styles. The module generates user-owned variants under the XDG Plasma theme and Kvantum directories and leaves the source themes untouched. The last change is saved privately under `$XDG_STATE_HOME/mothership-glass/settings` (normally `~/.local/state/mothership-glass/settings`). Undo restores named styles and changed settings. Save custom palette edits as a named scheme first.

**Automatic appearance.** In **Appearance → Theme**, select **Automatic** and click **Apply**. Mothership switches to Light at sunrise and Dark at sunset, checks again after login or sleep, and follows changes to your time zone. Select Light or Dark and apply to stop automatic switching. The schedule is off by default and applies only to your desktop account.

The settings page shows the reference city and today’s estimated times. Mothership looks up the session’s named time zone in the local IANA time-zone database, then uses [NOAA’s solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) offline. Times can differ from your location within the same zone. If your time zone has no reference city, choose a city-based time zone in KDE. During polar day or night, the current mode stays in effect until the sun crosses the horizon.

**Switching appearance.** Choose Light or Dark in Mothership settings to keep your dock style, transparency and panel layout. Applying a KDE Global Theme can replace the active Plasma style. To bring back the saved dock and panels, select Light or Dark again in Mothership settings and click **Apply**, even if that mode is already selected.

Mothership Files follows the desktop colors across all four views. Light mode uses a tinted sidebar and a brighter surface behind filenames. Mothership window decorations align the title bar, sides and corner mask in both modes. In Light mode, Files and standard Kvantum windows continue the title gradient beneath menus and toolbars. Apps that paint their own backgrounds control that transition. If you change window transparency while using this decoration, Settings also saves a matching Aurorae variant under `$XDG_DATA_HOME/aurorae/themes` (normally `~/.local/share/aurorae/themes`). Reopen running Qt apps to refresh their toolbars. In Light mode, window titles and the Files toolbar title use black text. Plasma’s Global Menu shows menus from apps that export them. Apps that draw their own headers may keep their menus and window buttons inside the window.

Controls are disabled when their dependencies are missing. The module looks for a single top panel containing Control Center or a single top panel, then a corresponding dock. Ambiguous panels are skipped. No panels are created by the settings window. Clear-bar support requires the Mothership Clear Menu Bar widget. The Control Center page requires widget 1.3 or newer.

To remove a user-only installation, turn off screenshot shortcut management, select Liquid Glass, apply the changes and close the settings window. In Plasma Edit Mode, remove Mothership Dock Reflections from the dock. Reset the launcher icon if you selected the planet. Remove `icons/hicolor/scalable/apps/mothership-menu-symbolic.svg`, `plasma/plasmoids/local.mothership.shelf`, `mothership-glass/settings`, `applications/local.mothership.settings.desktop` and `plasma/systemsettings/externalmodules/kcm_mothership.desktop` under your XDG data home (normally `~/.local/share`). Select other styles before removing any generated themes.

### Stacks and the Snow Leopard preset

In **Stacks**, start with a bottom panel that has one **Icons-Only Task Manager**. Desktop stacks use the matching screen’s **Folder View**. If your layout is ambiguous the corresponding controls are unavailable. Changes affect that panel and desktop only.

- **Downloads fan** shows up to eight recent items, newest nearest the dock. Click an item, or use the arrows and Enter. Escape closes the fan. Hidden and incomplete downloads are skipped.
- **Desktop stacks** group files by kind. Click a stack to fan out its files. Scroll or use the page arrows for longer stacks. Click a file to open it or right-click for file actions. Escape or a click outside closes the fan. Turning grouping off restores the individual icons in their original positions.
- In **either fan**, drag a thumbnail or filename to a folder or an app. The destination chooses how to handle the file. Text fields that accept plain text can insert its path.
- **Trash** adds or removes Plasma’s native dock widget. Removing the widget never empties Trash. The fan sits beside Trash when both are enabled.
- **Quiet hover** suppresses automatic task labels and popups while preserving click actions and highlighting. The Dock page controls window thumbnails separately.

For the complete visual preset, choose **Appearance → Preview Snow Leopard setup**. Review the staged options, then Apply. It chooses dark glass, 60% window and menu transparency, 65% dock and popup transparency, a clear top bar where supported, a 66-pixel floating shelf, Stacks, grouping by app, quiet hover, floating KRunner, double-click, Overview, left window controls, no borders and 80% animation duration. It skips unavailable controls. Use the optional [panel layout](#optional-desktop-features) for a centered clock on a new top panel. The preset keeps your shortcuts, launchers, wallpaper and network preferences.

**Desktop** can add Meta+Space for KRunner, Ctrl+Up for Overview and Meta+M for Minimize. Each shortcut preserves existing keys, refuses conflicts and can be disabled separately. Already assigned shortcuts are shown as checked and left under your control in KDE Shortcuts. Some programs read click, icon or KRunner preferences at startup.

### Personalize and integrations

**Personalize** includes two original 4K Orbit wallpapers from the project preview and a chooser for installed icon and cursor themes, including WhiteSur if installed. Wallpaper changes apply to all screens. The workspace action creates enough virtual desktops for a total of four, keeps any additional desktops and sets one row. Pin installed launchers by desktop file name. For custom URL or activity-specific lists, use Plasma’s native pinning menu.

**Apple apps.** In **Integrations**, add Apple Notes, iCloud Photos or Apple Music. Each uses Chromium or Chrome in app mode with its own profile, window and dock icon. On Plasma Wayland, XWayland gives each window a separate identity. Launching an app again brings its existing window forward. Sign in with Apple in each app. Only notes and photos synced to iCloud are available. Music playback may require a subscription and Widevine.

The package includes the helper. For a user-only build, install the [build dependencies](docs/dependencies.md) and run `python3 tools/install-settings.py --web-apps`. Use **Personalize → Pin an application** to pin `local.mothership.notes.desktop`, `local.mothership.photos.desktop` or `local.mothership.music.desktop`. If you previously added a browser launcher through Integrations, remove it and add the app again. To end a saved session, sign out before removing its launcher. Profiles stay local in `$XDG_DATA_HOME/Mothership/<app>/browser` (normally under `~/.local/share/Mothership`). Keep these directories out of source checkouts and bug reports.

**Other integrations.** For Nextcloud, enter only your server’s HTTPS address. Sign in directly in the browser. Choose **Pin an application** and select `local.mothership.nextcloud.desktop` to add it to your dock. The themed Files icon uses the current theme’s file manager icon. Guake uses F12 when available.

The Steam option mirrors the game shortcuts created by Steam Flatpak into KDE’s Games menu. A systemd user path and service refresh the entries. AirPlay discovery adds a user PipeWire configuration for compatible RAOP speakers such as HomePod on your LAN. Sign out and back in for discovery changes. Select an output in the audio menu. No audio route, firewall or network setting is switched automatically.

To reverse these choices, remove pins from the dock, choose another wallpaper or theme, or adjust virtual desktops in KDE. Use **Remove** on the Integrations page to remove generated files and the optional Steam watcher. The full [dependency and compatibility guide](docs/dependencies.md) lists each prerequisite.

### Screenshot shortcuts

Install **Spectacle**, then open **System Settings → Colors & Themes → Mothership Glass → Screenshots**. Check **Manage macOS-style screenshot shortcuts** and select **Apply**. The option starts off. Meta is usually the Windows or Command key.

| Keys | Spectacle action |
| --- | --- |
| Meta + Shift + 3 | Capture the entire desktop |
| Meta + Shift + 4 | Select a rectangular region |
| Meta + Shift + 5 | Open Spectacle |

Mothership adds only missing bindings. Print Screen and other shortcuts stay available. If a key is in use by another action, resolve the conflict in **System Settings → Shortcuts** and try again. Plasma may show shifted symbols such as `Meta+#`, `Meta+$` and `Meta+%` on a US keyboard. The shifted keys come from the layout active when you enable the option.

To restore the previous shortcuts, clear the checkbox and select **Apply**. This removes only the bindings Mothership added. Shortcuts you already had and unrelated edits made later stay in place. A private backup in `$XDG_STATE_HOME/mothership-glass/settings/spectacle-shortcuts.json` is separate from **Undo last apply**, so changing other settings does not discard it. Leave Spectacle installed until you turn this option off. For manual installations, this feature uses Plasma’s keyboard and global shortcut services, `busctl` and `libxkbcommon`.

### Dock styles

![Snow Leopard Glass above Liquid Glass, with identical sample launchers](docs/docks.png)

In **Dock → Dock style**, choose **Snow Leopard Glass** for a sloped glass shelf with a polished front lip and blue running lights. **Liquid Glass** is the default rounded dock. Select **Apply** to switch or **Undo last apply** to revert. For the full effect, use a translucent floating bottom panel and enable KWin Glass. The shelf also works with KDE Blur. Like other Plasma styles, the artwork applies to all bottom panels.

Turn on **Dock → Auto-hide Dock** and click **Apply** to hide the dock until the pointer reaches the screen edge. With the switch off, choose **Always visible** or **Dodge windows**. The switch remembers the last applied off mode when you reopen Settings.

![Snow Leopard Glass with the glow following the Files folder tab and the rounded compass icon](docs/dock-glow.png)

With one Icons-Only Task Manager on the dock, applying a dock style or changing appearance adds the zero-width **Mothership Dock Reflections** widget. Both styles use it to adjust icon contrast. The widget samples the configured local wallpaper behind each icon and blends it with the panel artwork. Simple symbols can switch between light and dark. Dark, detailed icons get a subtle lift on dark backgrounds. The original icon files stay untouched. Animated wallpapers and windows behind the dock can differ from the sampled background.

To keep a custom System Settings icon in its original colors, place your SVG at `~/.local/share/icons/hicolor/scalable/apps/mothership-gear.svg` and start a new Plasma session. The dock uses it for both the pinned launcher and the running app. Other apps keep their theme icons.

On Snow Leopard Glass the widget also mirrors the icons on the shelf. Hovering over an app, Application Dashboard, Downloads or Trash adds a blue glow and enlarges the artwork by 8% over 130 milliseconds. Icon spacing and drop targets stay fixed. An app requesting attention glows without enlarging. Badges and running lights remain separate. Liquid Glass turns off reflections and hover zoom while retaining automatic contrast.

New docks created by `mothership-ux panels` hide window thumbnails on hover. Existing docks keep their settings. To change this on any dock, open **Configure Icons-Only Task Manager → Appearance** and toggle **Show small window previews when hovering over tasks**. Text labels, media controls and clicks on grouped apps still work.

Without a compatible task manager or GPU rendering, the shelf uses a soft radial highlight and skips live reflections and the shared hover animation. Downloads keeps its own animation. If you already use the shelf, sign out and back in after upgrading. Apply **Liquid Glass** and then **Snow Leopard Glass** to regenerate the artwork. If you installed the settings and widget for your account with `tools/install-settings.py`, update that copy too. Plasma loads it before the system package.

## Control Center

**Mothership Control Center** puts display brightness, sound, microphone, Wi-Fi, Bluetooth, one-hour Focus and media controls in a single popup. The tray section follows running apps. Right-click an app for its menu. The popup uses the Plasma theme and KWin compositor for transparency and blur.

Tested on Plasma 6.8.4 with Wayland. The widget uses private Plasma APIs that can change between versions. On Arch, install `plasma-pa`, `plasma-nm`, `powerdevil` and `bluez-qt` before adding it or creating the optional panel layout.

On an existing top panel, enter **Edit Mode** and add **Mothership Control Center** once, immediately to the right of **System Tray**. Keep the tray widget installed. It supplies the live icons and native menus. Its separate row of icons disappears when you leave Edit Mode and returns if you remove Control Center.

For a centered time and date, enable **Show date** in Digital Clock settings and put an expanding panel spacer on each side of the clock. Keep the tray and Control Center to the right of the second spacer.

## Optional desktop features

Enable only the pieces you want as your desktop user. Each command except the panel layout has a matching disable command, such as `mothership-ux swipe-off`.

| Command | Behavior |
| --- | --- |
| `mothership-ux panels` | Add a 32-pixel global menu bar and 66-pixel floating, window-dodging dock on screen 0. Skip any edge with a panel already on it. |
| `mothership-ux swipe` | Swipe up with three fingers to open KWin Overview, with desktops above the spread-out windows. Enable the Overview effect in System Settings first. |
| `mothership-ux pinch` | Start the Magic Trackpad listener and pinch inward with five fingers to toggle the full-screen Application Dashboard. See the hardware setup below. |
| `mothership-ux notification-swipe` | Add a two-finger right-edge swipe to the running trackpad listener. Swipe left from the right edge to open Plasma notification history. Repeat to close it. |
| `mothership-ux height` | Center new, resizable windows and cap their initial height at 80% of the usable screen. You can resize them afterward. This can restore a window that would normally open maximized. |
| `mothership-ux dolphin` | Bind Space to Quick Look and Shift+Space to selection mode in Dolphin's default shortcut scheme. Close Dolphin windows first. |
| `mothership-ux desktop` | Bind Space to Quick Look for selected local files in Plasma Desktop Folder View. Log out and back in after changing this option. |

The optional top panel puts the ringed-planet application launcher and Global Menu on the left, the time and date in the center and Control Center on the right. It includes the tray host and clear-bar widget. The dock uses Icons-only Task Manager and Application Dashboard. On a desktop with an existing bottom panel, configure that panel manually or add an **Application Dashboard** widget to it. You can remove new panels in Plasma Edit Mode. No personal launchers, account settings, wallpapers or shortcuts are imported.

Existing launchers keep their icon. To use the planet on an existing panel, right-click **Application Launcher**, choose **Configure Application Launcher**, click the icon and search for `mothership-menu-symbolic`. Use the icon picker’s reset action to return to the default.

### Rearrange desktops in Overview

Source builds on KWin 6.8 with Qt 6.12 or newer include **Mothership Overview Reorder**. In **Mothership Glass → Desktop**, check **Enable KWin Overview** and **Rearrange desktops in Overview**, then click **Apply**. Open Overview with **Meta+W** or your usual gesture. Drag a desktop thumbnail in the top strip and release it over the desired position. The other desktops slide aside. Release outside the strip to cancel.

Names and windows stay with their desktop. Clicking a thumbnail still switches desktops, and clicking its name lets you rename it. Clear the reordering checkbox and click **Apply** to turn off dragging and keep the current order.

### File previews

For **Telegram Flatpak and other KDE portal file pickers**, open **Mothership Glass → Integrations → Add Spacebar Preview in file pickers** and sign out and back in once. Select a local file in an Open or upload dialog with the file list focused. Press **Space** to preview, then **Space** or **Esc** to close Quick Look. This keeps the selection without accepting the upload. Search, file name entry, modified shortcuts and Save dialogs keep their normal keys.

The optional Qt plugin loads only in the KDE portal service through its per-user `80-mothership-preview.conf` drop-in. It has no global shortcut and requires no changes to Telegram or Flatpak permissions. Built-in app pickers, other portal backends and remote URLs are outside its scope. Remove the integration before uninstalling and sign out and back in to release the plugin.

Select a local file and press **Space**. Press **Space** again or **Esc** to close, or use **←** and **→** to browse a selection or nearby files. Preview images, PDFs, plain text, audio, video, directories and archive listings. Several Office and OpenDocument formats show extracted text rather than full document layout. Installed Qt codecs determine media support. The viewer also runs directly as `mothership-quicklook path/to/file`.

Dolphin uses a KIO service menu. The Desktop feature needs `plasma-desktop`, `plasma5support` and `python-pyqt6`. It generates a per-user override of the installed Folder View, checks for existing customizations and leaves the system files alone. It only binds Space when a selection has focus outside the rename editor and quick search. Run `mothership-ux desktop-off` before a Plasma upgrade, then enable it again if the new version is compatible. Existing third-party Folder View overrides must be managed separately.

### Magic Trackpad setup

For notification history, enable the listener with `mothership-ux pinch` and run `mothership-ux notification-swipe`. On upgrades, restart an older listener with `systemctl --user restart mothership-pinch.service`. The gesture uses a zero-width **Mothership Notification Gesture** widget on the top panel. It requires Plasma's system tray with Notifications enabled and works when Control Center has collapsed the tray. It uses the existing history without a keyboard binding. Remove just the gesture widget with `mothership-ux notification-swipe-off`.

Start with two fingers near the right edge and swipe inward together about two centimeters. The helper ignores extra contacts, vertical scrolling and gestures starting near the center. Applications can still receive horizontal scrolling during a swipe. The helper leaves the trackpad available to Plasma.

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

Before uninstalling, remove managed integrations, disable managed Desktop shortcuts and turn off the Stacks options you added. Remove remaining Mothership Stacks helpers in Edit Mode. Keep any native Trash widget you want to retain. Turn off [screenshot shortcut management](#screenshot-shortcuts) and apply the change. If you enabled clipboard sync, run `mothership-clipboard stop` and stop its Mac companion; see the [clipboard removal instructions](docs/clipboard.md). Disable any integrations you enabled with the corresponding `-off` commands. Remove the optional trackpad rule if you installed it. Then run `mothership-glass restore` and remove Control Center and the clear menu bar widget if you added them. On Arch, run `sudo pacman -R mothership-glass`.

See [contributing](CONTRIBUTING.md) for the tests and [credits](CREDITS.md) for the artwork and license. Licensed under [GPL-3.0-only](LICENSE).
