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

**This tour previews the source build.** Build from `main` for paged desktop stacks, drag and drop from both fans, Automatic appearance, separate Apple app profiles and [Overview reordering](#rearrange-desktops-in-overview). These changes came after version 1.5.2.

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

## Arch Linux · x86_64

**Current source (1.5.2-2).** Install `base-devel` and review the [package recipe](PKGBUILD) and [dependencies](docs/dependencies.md). Run `makepkg -si` as a regular user in a fresh checkout of `main`.

**Published 1.5.2 package.** Download the [package and SHA256SUMS](docs/release-1.5.2.md#download-and-install) into the same folder and run the following there.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.5.2-1-x86_64.pkg.tar.zst
```

Installation leaves your default file manager, shortcuts, gestures, device permissions and panels unchanged. [Apply the theme](#apply-the-theme) and choose the [integrations](#personalize-and-integrations) you want.

The [optional clipboard bridge](docs/clipboard.md) shares text between paired Linux and Mac computers on your LAN. It stays off until you pair and start both sides. An awake, unlocked Mac with Universal Clipboard can also relay text to an iPhone or iPad.

## Mothership Files

Open **Mothership Files** from the application launcher. You can also run `mothership-files` with a folder to browse or a filename to reveal. The browser uses Qt 6 and KDE KIO. It requests blur behind its translucent window from the compositor. Its file and folder icons come from your current KDE theme.

| Shortcut | View |
| --- | --- |
| Ctrl+1 | Icons with adjustable thumbnails |
| Ctrl+2 | List with sortable fields. Right-click a header to choose size, modification date and kind. |
| Ctrl+3 | Columns. Single-click a folder to show the next level, or a file to see a preview. Use the arrows to navigate. |
| Ctrl+4 | Gallery with a large preview and filmstrip |

While dragging, pause on a local folder for about two thirds of a second to open it. Repeat for nested folders, then drop. In Columns, move into the newly opened column. Canceling the drag leaves the original file in place.

**Ctrl+J** opens View Options. Choose two to five columns, drag the dividers to resize them and use the bottom slider to zoom. **Remember View per Folder** saves separate views. **Reset View Settings** clears those choices and returns to Columns.

| Shortcut | Action |
| --- | --- |
| Space | [Preview](#file-previews) selected local items |
| Ctrl+F / Ctrl+L | Filter the folder / edit the location |
| Ctrl+B / Ctrl+H | Toggle the sidebar / hidden files |
| Ctrl+T / Ctrl+Shift+N | Open a tab / create a folder |
| Ctrl+Shift+P | Toggle the preview pane in Icons and List |

Right-click for Favorites, Get Info, Rename, copy, move or Trash. Delete asks for confirmation before moving items to Trash. Files stores settings, pinned paths and hashed per-folder view keys in `$XDG_CONFIG_HOME/mothership-files.conf` (normally `~/.config/mothership-files.conf`).

## Apply the theme

Run the command you want from a terminal inside your Plasma session. The first change saves the current style names and the effect settings it manages. Save any custom edits to your color scheme under a name in System Settings before applying.

| Command | Result |
| --- | --- |
| `mothership-glass apply` | Apply the dark Plasma style, palette, Kvantum style and Aurorae decoration with KDE Blur. |
| `mothership-glass glass` | Apply the theme and refraction preset. Fall back to KDE Blur if the effect cannot load. |
| `mothership-glass blur` | Switch to KDE Blur without changing the theme. |
| `mothership-glass status` | Show the current style, active effects and backup status. |
| `mothership-glass restore` | Restore the previous named styles and managed effect settings. |

Reopen running Qt apps after a style change. For a **clear menu bar**, add **Mothership Clear Menu Bar** once to the top panel in Edit Mode. The [optional panel layout](#optional-desktop-features) already includes it. This zero-width widget only clears the top panel while a compatible Mothership Plasma style is active.

Choose Translucent in panel settings and enable Floating on the dock. Arrange window controls in **System Settings → Window Decorations**.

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

**Apply** saves changes. **Reset** discards pending edits. **Defaults** stages the default settings. **Undo last apply** restores the settings touched by the last successful change. Personalize and Integrations ask for confirmation separately, outside Apply and Undo. Finish pending edits before using either page.

The settings module is included in the package. For a user-only install on an existing Mothership desktop, run the following from the checkout.

```sh
python3 tools/install-settings.py
systemsettings kcm_mothership
```

The user installer adds the settings window, menu entries, icons, Orbit wallpapers, Dock Reflections and Stacks widgets. It needs PyQt6 (Widgets and SVG), KDE System Settings, Qt 6 D-Bus tools and KDE Frameworks 6 configuration tools. Reopen System Settings after installation. User-installed widgets override system copies. Update them too and log out and back in if Plasma still shows an older version.

### Appearance and dock preferences

Choose **Light**, **Dark** or **Automatic** in **Appearance → Theme** and click **Apply**. All three keep your [dock style](#dock-styles), transparency and panel layout. If a KDE Global Theme replaces your Plasma style, select Light or Dark again and click **Apply** to bring back your saved Mothership appearance.

Light uses Breeze Light and KvMojaveLight. Dark uses the Mothership Glass styles. Files follows the desktop colors in all four views. In Light mode, the tinted sidebar frames a brighter file area, and black titles sit above the toolbar. The Mothership decoration continues the title gradient into Files and standard Kvantum toolbars. Apps with custom headers may draw their own controls. Plasma’s Global Menu shows menus from apps that export them.

Mothership creates per-user Plasma, Kvantum and Aurorae variants without editing the original themes. It stores the last change under `$XDG_STATE_HOME/mothership-glass/settings` (normally `~/.local/state/mothership-glass/settings`).

**Automatic** switches to Light at sunrise and Dark at sunset. It’s off by default. A user service checks after login, sleep and time-zone changes. Select Light or Dark and apply to stop it.

The settings page shows the reference city and today’s estimated times. Mothership uses your time zone’s city in the local IANA database and [NOAA’s solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) offline. The times can differ from local sunrise and sunset. If your zone has no reference city, choose a city-based zone in KDE. During polar day or night the schedule follows the sun’s position.

Settings disables unavailable controls. It looks for one top panel with Control Center, or a single top panel, and its matching dock. It skips ambiguous layouts and never creates panels. The clear bar needs its widget. The Control Center page requires widget 1.3 or newer.

For user-only installations, see [removal instructions](#other-distributions-and-removal).

### Stacks and the Snow Leopard preset

In **Stacks**, start with a bottom panel that has one **Icons-Only Task Manager**. Desktop stacks use the matching screen’s **Folder View**. If your layout is ambiguous the corresponding controls are unavailable. Changes affect that panel and desktop only.

- **Downloads fan** shows up to eight recent items, newest nearest the dock. Highlight an item and press **Space** for Quick Look (requires `plasma5support`). Close the preview to return to that download. Click or press Enter to open it. Escape closes the fan. Hidden and incomplete downloads are skipped.
- **Desktop stacks** group files by kind. Click a stack to fan out its files. Scroll or use the page arrows for longer stacks. Click a file to open it or right-click for file actions. Escape or a click outside closes the fan. Turning grouping off restores the individual icons in their original positions.
- **Custom categories** in Stacks lets you name groups by extension. For example, enter **Spreadsheets** and `xls, xlsx, ods`. Extensions ignore case. Each extension belongs to one group. Unmatched files and folders keep their built-in categories. Choose **Use built-in groups**, then **OK** and **Apply** to remove custom rules. Grouping never moves files.
- In **either fan**, drag a thumbnail or filename to a folder or an app. The destination chooses how to handle the file. Text fields that accept plain text can insert its path.
- **Trash** adds or removes Plasma’s native dock widget. Removing the widget never empties Trash. The fan sits beside Trash when both are enabled.
- **Quiet hover** suppresses automatic task labels and popups while preserving click actions and highlighting. The Dock page controls window thumbnails separately.

Choose **Appearance → Preview Snow Leopard setup** to stage the preset. Review the changes before selecting **Apply**.

- **Appearance** switches to Dark, turns off Automatic, and sets window and menu transparency to 60% and dock and popup transparency to 65%.
- **Panels** use a clear top bar where supported and a 66-pixel floating shelf with Stacks, app grouping and quiet hover.
- **Desktop** uses a floating KRunner, double-click, Overview, left window controls, no borders and 80% animation duration.

The preset skips unavailable controls and preserves shortcuts, launchers, wallpaper and network preferences. The optional [panel layout](#optional-desktop-features) adds a centered clock to a new top panel.

**Desktop** can add Meta+Space for KRunner, Ctrl+Up for Overview and Meta+M for Minimize. Each shortcut preserves existing keys, refuses conflicts and can be disabled separately. Already assigned shortcuts are shown as checked and left under your control in KDE Shortcuts. Some programs read click, icon or KRunner preferences at startup.

### Personalize and integrations

**Personalize** includes two original 4K Orbit wallpapers from the project preview and a chooser for installed icon and cursor themes, including WhiteSur if installed. Wallpaper changes apply to all screens. The workspace action creates enough virtual desktops for a total of four, keeps any additional desktops and sets one row. Pin installed launchers by desktop file name. For custom URL or activity-specific lists, use Plasma’s native pinning menu.

**Apple apps.** Install [Chromium or Google Chrome](docs/dependencies.md#optional-features) and enable XWayland on Plasma Wayland. The current source package includes `mothership-webapp`. For a user-only build, run `python3 tools/install-settings.py --web-apps` with the [build dependencies](docs/dependencies.md#optional-features) installed.

1. In **Integrations**, add Apple Notes, iCloud Photos or Apple Music. If you already have an older Mothership launcher for that app, remove it and add it again.
2. Open the app and sign in with Apple. Each runs in browser app mode with a separate profile, window and dock identity. Launching it again brings its window forward. Notes and Photos show iCloud content. Full Music playback may require a subscription and Widevine.
3. To pin an app, choose **Personalize → Pin an application** and select `local.mothership.notes.desktop`, `local.mothership.photos.desktop` or `local.mothership.music.desktop`.

**Removing a launcher keeps its profile.** Sign out in the app first to end a saved session. Profiles live in `$XDG_DATA_HOME/Mothership/<app>/browser` (normally under `~/.local/share/Mothership`). Keep them out of source checkouts and bug reports.

**Other integrations.** For Nextcloud, enter only your server’s HTTPS address. Sign in directly in the browser. Choose **Pin an application** and select `local.mothership.nextcloud.desktop` to add it to your dock. The themed Files icon uses the current theme’s file manager icon. Guake uses F12 when available.

The Steam option mirrors the game shortcuts created by Steam Flatpak into KDE’s Games menu. A systemd user path and service refresh the entries. AirPlay discovery adds a user PipeWire configuration for compatible RAOP speakers such as HomePod on your LAN. Sign out and back in for discovery changes. Click the **Sound** heading in Control Center to switch between available speakers, headphone ports and discovered AirPlay outputs. A check mark identifies the active choice. The speaker button still toggles mute. No audio route, firewall or network setting is switched automatically.

To reverse these choices, remove pins from the dock, choose another wallpaper or theme, or adjust virtual desktops in KDE. Use **Remove** on the Integrations page to remove generated files and the optional Steam watcher. The full [dependency and compatibility guide](docs/dependencies.md) lists each prerequisite.

### Screenshot shortcuts

Enable **Show a floating thumbnail for saved screenshots** in the Screenshots page and apply. After Spectacle saves a capture, drag its thumbnail into an app or choose **Annotate**. The preview closes after six seconds away from the pointer. Closing it leaves the file intact. This opt-in user service works independently of the shortcut settings and ignores clipboard-only captures.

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

With one Icons-Only Task Manager, enabling Auto-hide stops background apps from holding the dock open. Their badges and attention glow still appear when you reveal the dock. Turning Auto-hide off restores the previous attention preference on that widget. If an older setup still pops open, switch Auto-hide off, click **Apply**, then switch it on and apply again.

![Snow Leopard Glass with the glow following the Files folder tab and the rounded compass icon](docs/dock-glow.png)

With one Icons-Only Task Manager on the dock, applying a dock style or changing appearance adds the zero-width **Mothership Dock Reflections** widget. Both styles use it to adjust icon contrast. The widget samples the configured local wallpaper behind each icon and blends it with the panel artwork. Simple symbols can switch between light and dark. Dark, detailed icons get a subtle lift on dark backgrounds. The original icon files stay untouched. Animated wallpapers and windows behind the dock can differ from the sampled background.

To keep a custom System Settings icon in its original colors, place your SVG at `~/.local/share/icons/hicolor/scalable/apps/mothership-gear.svg` and start a new Plasma session. The dock uses it for both the pinned launcher and the running app. Other apps keep their theme icons.

With KWin’s **Present Windows** effect enabled, press and hold an app icon with the mouse or trackpad to see that app’s windows. Move before the hold completes to reorder the icon. A short click still activates the app.

On Snow Leopard Glass the widget also mirrors the icons on the shelf. Trash uses the same resting scale as the other icons in the current source build. Hovering over an app, Application Dashboard, Downloads or Trash adds a blue glow and enlarges the artwork by 8% over 130 milliseconds. Turn on **Magnify neighboring icons** in Dock settings for a gentle wave that follows the pointer across nearby icons. Icon spacing and drop targets stay fixed. An app requesting attention glows without enlarging. Badges and running lights remain separate. Liquid Glass turns off reflections and hover zoom while retaining automatic contrast.

New docks created by `mothership-ux panels` hide window thumbnails on hover. Existing docks keep their settings. To change this on any dock, open **Configure Icons-Only Task Manager → Appearance** and toggle **Show small window previews when hovering over tasks**. Text labels, media controls and clicks on grouped apps still work.

Without a compatible task manager or GPU rendering, the shelf uses a radial highlight and skips live reflections and the shared hover animation. Downloads keeps its own animation. After upgrading an existing shelf, sign out and back in. Apply **Liquid Glass** and then **Snow Leopard Glass** to regenerate the artwork.

## ChatGPT assistant

Open **System Settings → ChatGPT**, or run `mothership-settings --chatgpt`. Sign in through the browser with a ChatGPT account. This uses a separate Codex profile. Choose any voice offered by the account, preview it where available, and use **Use for ChatGPT** to change the account voice. The voice is AI-generated. Changes to this preference can affect other ChatGPT clients.

Choose an unused shortcut and click **Save shortcut**. To remove it, clear the field and save. No key is reserved by default. If Plasma has not registered the launcher yet, sign out of Plasma and back in. You can also open **Mothership Assistant** from the app launcher or run `mothership-settings --assistant`.

Type a message or choose **Start voice** to send microphone audio to OpenAI. During voice, Aster appears as a small glowing orb at the top right of the active screen. It pulses blue with microphone input, shows rotating arcs while thinking and glows pink when speaking. **Hey, Aster** opens the orb directly. Voice activation is off by default.

Click the orb to open chat, or use your normal assistant shortcut. The **↗** button returns to the orb. Hover over it and click the square to stop voice, or right-click the orb. In chat, **Stop** interrupts a reply and ends capture. Typing ends voice mode and continues in text. **Esc** or closing chat ends the session and clears its in-memory history. Action approvals and terminal activity still have their own windows.

The experimental voice transport uses WebRTC and requires an eligible ChatGPT account and compatible Codex version. Text and voice share recent conversation context inside the bubble. Voice runs in a separate read-only session with no project startup context. This is independent of your existing chats, desktop projects and Dot. See [dependencies](docs/dependencies.md#optional-features).

### Computer use

Choose **System Settings → ChatGPT → Computer use…**. Permissions start off on a new installation. Enable the groups you want, then reopen the assistant. Disabling a permission takes effect on subsequent action checks. Voice needs a Codex version that supports realtime delegation.

* **Desktop controls** can find and launch installed apps, open standard folders, control sound and media, select a Focus mode, and activate, minimize, maximize or restore windows. Focus and windows need the updated Mothership Control Center on the panel. Try “Turn on Work Focus” or “Set speaker volume to 30 percent.”
* **Files, calendar and drafts** can find recent files in Desktop, Documents and Downloads, read supported documents, show the events in a selected local calendar and create notes and unsent email drafts under **Documents/Aster**. Select a local .ics file in Computer use. A calendar export is a snapshot. File searches skip hidden paths and symbolic links. Document extraction has size and format limits.
* **Web and app interaction** can open HTTPS pages, work through multiple steps in a visible private browser, and inspect, click or fill supported controls through Linux accessibility. The private browser uses a temporary profile. It does not reuse your regular browser sign-in. Custom controls and some apps do not expose accessibility actions. Handle sign-in and sensitive fields yourself.

Each approved computer action returns its result to ChatGPT. A confirmation shows the requested operation and its arguments. **Run routine desktop actions hands-free** skips that step for volume, playback, standard folders, Focus and window controls. Anyone near the microphone can make requests. Review destinations and typed content carefully. Choosing **Cancel** declines the action. **Stop** cancels remaining work but cannot undo a completed step. Close the bubble to close its private browser.

### Terminal access

Open **Computer use… → Terminal**, check **Allow terminal commands**, select a level, save and reopen Aster. Terminal permissions are separate from routine desktop actions.

* **Read-only** automatically checks free disk space, memory, uptime and system information. Review file listings, process summaries, Git status, scans for modified repositories and Mothership service status or logs before they run.
* **Standard** (the default level) adds reviewed restarts of the clipboard, pinch and solar user services and Python unittest discovery in a chosen project. Tests run project code. Approve only projects you trust.
* **Interactive** asks before every command, including diagnostics. Review the exact working folder and Bash command before choosing **Run once**. This runs a single non-interactive command with your account's access to files and the network. It can make permanent changes. There is no administrator or password prompt.

Try “How much disk space is free?” or “Show me which Git repositories in Documents have uncommitted changes.” Choose a visible folder inside Home without symlinks. Repository scans check up to 32 standalone checkouts and 2,000 folders. Git checks use a read-only view with repository configuration hidden, so results can differ for custom filters and worktrees.

Open **Terminal** in the bubble to see commands and output from this session or stop a running job. Commands have a two-minute and 64 KiB output limit. Automatic checks send their results to ChatGPT. For reviewed commands, only the exit status is shared unless you check **Share output with ChatGPT**. Check for sensitive data before authorizing sharing. Locking the desktop, closing Aster or revoking permission cancels pending and running commands. This cannot undo a change or stop work already handed off to another service.

Turning **Hey, Aster** off in Control Center also cancels spoken terminal work and blocks new spoken terminal commands, even in manually started voice. Typed terminal requests remain available. After turning the switch back on, start a new voice session.

### Hands-free voice with “Hey, Aster”

Use the **Hey, Aster** tile in Control Center to turn local listening off when guests are present. Wait for **Off**. The same setting applies at the next login. Click again to resume, or use the arrow to open ChatGPT settings. **Edit Controls** can move or hide the tile. This switch leaves system mute and the keyboard shortcut alone. End any manually started ChatGPT voice session with **Stop**.

On x86-64 Linux, install the [optional local detector](docs/dependencies.md#optional-features) by running `python3 tools/install-wake.py` from the source checkout as your desktop user. Sign in and enable **Listen for “Hey, Aster”** in **System Settings → ChatGPT**. The switch starts detection now and at future desktop logins. Clear it to stop the listener without affecting your shortcut. Signing out through this pane also turns it off.

Say **“Hey, Aster”** at your normal speaking volume. If Aster misses it, try a short pause after “Hey”. Wait for the rotating arcs to disappear and the orb to pulse blue before asking your question. Detection can miss a phrase or respond to similar speech, including audio from other people and speakers. Check the microphone indicator if you hear an unexpected response.

The detector boosts quiet speech locally. Your microphone volume and ChatGPT voice audio stay unchanged. To update an existing detector from source, rerun `python3 tools/install-wake.py` and, if listening is enabled, run `systemctl --user try-restart mothership-wake.service`.

To finish, tell Aster in your own words that you are done. Try **“Please stop listening”** or **“End this conversation.”** Aster can end voice directly, and the app also checks completed transcripts for a direct stop request or a commitment to end this session. When voice ends, the orb disappears and the chat status reads **Voice ended**. Local wake detection resumes only if enabled. The shortcut brings back typed chat. If speech is missed, use **Stop**.

The bubble, tray microphone and ChatGPT settings show **Listening locally** when the detector is receiving audio. **Waiting for local detector…** means detection is enabled but the assistant has no connection to the service. An unexpected exit triggers a restart after three seconds. If you enabled detection before this update, switch it off and back on once to update the service. Control Center shows the microphone's system mute setting separately.

The local service processes the microphone in memory with internet sockets disabled. On a match it discards the detector audio and opens or raises the assistant. ChatGPT uses a separate microphone stream that starts once voice connects. The bubble then shows **Listening · ChatGPT voice**. **Stop** ends voice and resumes local detection. Locking the desktop pauses detection and ends hands-free voice. To remove the detector, turn it off first and remove only the managed `mothership-glass/wake` folder under your user data directory.

## Control Center

**Mothership Control Center** puts display brightness, sound, microphone, Wi-Fi, Bluetooth, Focus modes and media controls in a single popup. The tray section follows running apps. Right-click an app for its menu. The popup uses the Plasma theme and KWin compositor for transparency and blur.

Select **Edit Controls** to drag controls into order or use the Up and Down keys on a focused handle. The plus and minus buttons show or hide controls without changing device settings. Your account remembers the layout. **Restore default layout** clears these customizations. The tray and media controls still require a tray host and enabled media controls respectively.

Use the arrows to open a menu inside Control Center. Choose Wi-Fi networks, saved connections and VPNs, paired Bluetooth devices, microphones and audio outputs. The Display menu offers brightness presets, Dark Mode, a Night Light pause and keyboard backlighting where supported. The System Tray menu filters apps and tools. Press **Esc** or click the arrow again to close a menu. The gear and explicit Settings actions open System Settings.

Open the **Focus** arrow to choose Work, Personal, Sleep, Gaming or Reading, or create a named mode. **Edit** lets you allow or silence selected apps known to Plasma. Work starts with recognized calendar apps and an optional Monday–Friday 09:00–17:00 schedule. All schedules and app triggers start disabled. Critical alerts and system services follow Plasma settings.

Choose a duration before starting a mode, or use the moon button for one hour of Do Not Disturb. **Off** restores your previous popup exceptions and pauses active triggers until their window closes or the current time period ends. Schedules run in local time while the widget is loaded, including overnight. An app trigger follows its open windows. A manual choice takes priority.

The widget uses private Plasma APIs that may change between versions. On Arch, install [all four QML providers](docs/dependencies.md#optional-features) before adding it or creating the optional panel layout.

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

Select a local file in Mothership Files and press **Space**. Press **Space** again or **Esc** to close, or use **←** and **→** to browse a selection or nearby files. You can also run `mothership-quicklook path/to/file`.

Quick Look previews images, PDFs, plain text, audio, video, directories and archive listings. For several Office and OpenDocument formats, it extracts text. Installed Qt codecs determine media support.

**Dolphin and Desktop.** Dolphin uses a KIO service menu. The [Desktop shortcut](#optional-desktop-features) uses a per-user override of Plasma Folder View. It checks for existing customizations and leaves system files alone. Space works when a selection has focus outside the rename editor and quick search. Run `mothership-ux desktop-off` before a Plasma upgrade, then enable it again if the new version is compatible.

**KDE portal file pickers.** For Telegram Flatpak and other apps using the KDE portal, select **Integrations → Add Spacebar Preview in file pickers** and sign out and back in. Focus the file list in an Open or upload dialog and select a local file. Press **Space** to preview it without accepting the upload. Search, file name entry, modified shortcuts and Save dialogs keep their normal keys.

The optional plugin loads only in the KDE portal service through a per-user `80-mothership-preview.conf` drop-in. It uses no global shortcut and needs no changes to Telegram or Flatpak permissions. Built-in app pickers, other portal backends and remote URLs are outside its scope. Remove the integration before uninstalling and sign out and back in to release the plugin.

### Magic Trackpad setup

For notification history, enable the listener with `mothership-ux pinch`, then run `mothership-ux notification-swipe`. On upgrades, restart an older listener with `systemctl --user restart mothership-pinch.service`.

The zero-width **Mothership Notification Gesture** widget needs a top panel and a tray with Notifications enabled. It works when Control Center has collapsed the tray. Swipe two fingers inward about two centimeters from the right edge. The helper ignores extra contacts, vertical scrolling and gestures near the center. Apps may still receive horizontal scrolling. Remove just the gesture widget with `mothership-ux notification-swipe-off`.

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

For refraction, install the [Glass KWin effect](https://github.com/4v3ngR/kwin-effects-glass), distributed separately as [kwin-effects-glass-git](https://aur.archlinux.org/packages/kwin-effects-glass-git). Review its recipe and build it against the installed KWin version. Avoid installing multiple packages providing the same plugin. Apps that paint their own opaque surfaces may stay opaque.

Glass mode adds a per-user check at login. If the effect is unavailable after Plasma starts, the check switches to KDE Blur. It cannot recover a compositor crash before login. After a KWin upgrade, rebuild the plugin before enabling Glass again. To disable it from a text console, run as your desktop user before logging back in.

```sh
kwriteconfig6 --file kwinrc --group Plugins --key glassEnabled false
kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled true
```

## Other distributions and removal

The files in [share](share) follow the standard data directories for Plasma, Aurorae and Kvantum. For a manual install, copy the theme folders into the corresponding user data directories and select each component via System Settings and Kvantum Manager. The command-line controller requires Python 3, Qt 6 D-Bus tools, KConfig and the Plasma apply tools.

Before uninstalling, undo the features you enabled while their helpers are still installed.

1. In Mothership settings, switch **Automatic** to Light or Dark. Disable the screenshot thumbnail, managed shortcuts, [screenshot shortcuts](#screenshot-shortcuts), Overview reordering and the Stacks options you added. Click **Apply**. Keep native Trash enabled if you want to retain its widget.
2. Remove managed integrations, including the file picker plugin. Sign out of Apple apps first if you want to end their sessions. Stop clipboard sync on both computers using the [removal guide](docs/clipboard.md).
3. Use the matching [`mothership-ux` disable commands](#optional-desktop-features) and remove the optional [trackpad rule](#magic-trackpad-setup) if you installed it. In Plasma Edit Mode, remove any remaining Mothership widgets, including Dock Reflections, Stacks, Control Center and Clear Menu Bar.
4. Run `mothership-glass restore` if you applied the theme with the command-line tool. Otherwise select replacement styles in KDE and Kvantum before removing generated themes. On Arch, remove the package with `sudo pacman -R mothership-glass`.

<details>
<summary>Remove a user-only settings installation</summary>

Close the settings window and reset the launcher icon if you selected the planet. Under `$XDG_DATA_HOME` (normally `~/.local/share`), remove only the copies you installed with the helper.

- `mothership-glass/settings`, `mothership-glass/mothership-webapp` if built, and `mothership-glass/wallpapers/Orbit-Day.jpg` and `Orbit-Night.jpg` after switching wallpaper
- `plasma/plasmoids/local.mothership.shelf` and `plasma/plasmoids/local.mothership.stacks`
- `applications/local.mothership.settings.desktop` and `plasma/systemsettings/externalmodules/kcm_mothership.desktop`
- `mothership-menu-symbolic.svg` and `mothership-notes.svg` in `icons/hicolor/scalable/apps`

</details>

See [contributing](CONTRIBUTING.md) for the tests and [credits](CREDITS.md) for the artwork and license. Licensed under [GPL-3.0-only](LICENSE).
