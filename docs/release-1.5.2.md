# Mothership Glass 1.5.2

On the Snow Leopard Glass dock, apps, Application Dashboard, Downloads and Trash now grow by **8% over 130 milliseconds** when the pointer enters. A soft blue glow follows the outline of each icon. Moving the pointer away restores its resting size.

- Trash uses the same scale as the other dock icons. Its entire original area still accepts clicks and file drops. Hover works even when KDE sends the first pointer event to the tooltip.
- Downloads keeps its own animation, including while the fan is open. The shelf applies no second zoom.
- App icons stay in their slots. An app that needs attention glows without growing until you hover over it.

## Automatic appearance

Choose **Appearance → Theme → Automatic** to switch at sunrise and sunset. The schedule uses the reference city for each user’s time zone. The optional feature uses local time-zone data and a systemd user service.

## Upgrading from 1.5.1

No new dependencies or settings are required. The shared animation uses the **Snow Leopard Glass** dock with Dock Reflections, one Icons-Only Task Manager and GPU rendering. The Liquid Glass dock is unchanged.

If you installed the widgets with the user-only installer, update that copy too. Plasma gives it priority over the system package. From the extracted 1.5.2 source folder, run `python3 tools/install-settings.py` as your desktop user. Sign out and back in once to load the updated widget.

## Download and install

- [Arch Linux x86_64 package](https://github.com/jess309/mothership-glass/releases/download/v1.5.2/mothership-glass-1.5.2-1-x86_64.pkg.tar.zst)
- [SHA256 checksums](https://github.com/jess309/mothership-glass/releases/download/v1.5.2/SHA256SUMS)
- [Complete source archive](https://github.com/jess309/mothership-glass/releases/download/v1.5.2/mothership-glass-1.5.2-source.tar.gz)
- [Dependencies by feature](https://github.com/jess309/mothership-glass/blob/v1.5.2/docs/dependencies.md) · [Setup and removal](https://github.com/jess309/mothership-glass/blob/v1.5.2/README.md)

Download the package and checksum file into the same folder and run the following there.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.5.2-1-x86_64.pkg.tar.zst
```
