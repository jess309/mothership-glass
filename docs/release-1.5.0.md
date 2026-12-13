# Mothership Glass 1.5.0

Open **System Settings → Colors & Themes → Mothership Glass → Stacks**. Switch on the **Downloads fan**, **desktop stacks**, **Trash** and **quiet hover** individually, then choose **Apply**. Downloads shows up to eight recent items. Stacks groups the desktop by kind without moving files. Turning off Trash removes its dock widget and leaves its contents intact.

**Appearance → Preview Snow Leopard setup** stages the dark glass shelf, transparency, Stacks, window controls and animation speed. Review changes before applying. Desktop adds keyboard shortcuts and window preferences. Personalize offers Orbit wallpapers, installed icons and cursors, dock pins and a single row of workspaces. Integrations adds optional web launchers, Guake, Steam Flatpak game shortcuts and PipeWire AirPlay discovery. This release also corrects the bottom shadow on Aurorae windows.

**Spacebar Preview for uploads** is available in Integrations. Enable it and sign in again to preview selected local files in KDE portal Open dialogs, including Telegram Flatpak. Previewing keeps the picker open and sends nothing.

## Download and install

- [Arch Linux x86_64 package](https://github.com/jess309/mothership-glass/releases/download/v1.5.0/mothership-glass-1.5.0-1-x86_64.pkg.tar.zst)
- [SHA256 checksums](https://github.com/jess309/mothership-glass/releases/download/v1.5.0/SHA256SUMS)
- [Complete source archive](https://github.com/jess309/mothership-glass/releases/download/v1.5.0/mothership-glass-1.5.0-source.tar.gz)
- [All dependencies by feature](https://github.com/jess309/mothership-glass/blob/v1.5.0/docs/dependencies.md) · [Setup and removal](https://github.com/jess309/mothership-glass/blob/v1.5.0/README.md)

Download the package and checksum file into the same folder and run the following there.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.5.0-1-x86_64.pkg.tar.zst
```

Use a current Arch-compatible Plasma 6 session. Stacks needs plasma-desktop, a bottom Icons-Only Task Manager and Folder View for desktop grouping. Install systemsettings for the KDE entry. For Control Center, install plasma-pa, plasma-nm, powerdevil and bluez-qt. The external KWin Glass effect is optional. Tested on Plasma 6.8.4 Wayland.

On upgrades, refresh older user-installed widgets and settings that take precedence over the system package. Reopen System Settings and sign out and back in if Plasma has cached an older widget. Installation leaves the active layout, apps, services, shortcuts and personal files alone. Personalize and Integrations actions use separate confirmations and are outside Undo last apply.
