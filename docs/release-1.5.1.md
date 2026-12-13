# Mothership Glass 1.5.1

The Downloads fan now floats above the dock without the rectangular glass backdrop. The icons, thumbnails and individual filename labels stay visible. The dock and other menus keep their existing glass effects.

Press Escape or click outside the fan to dismiss it. Arrow keys and Enter still work for selecting a download. The fix was tested in an isolated Plasma Wayland session with sample files.

## Upgrading from 1.5.0

No new dependencies or settings are required. If you installed Mothership Stacks in your user profile, update that copy too. Plasma loads it ahead of the system package. Sign out and back in once to clear the cached widget.

To enable the fan, open **System Settings → Colors & Themes → Mothership Glass → Stacks**, select **Show the Downloads fan** and click **Apply**.

## Download and install

- [Arch Linux x86_64 package](https://github.com/jess309/mothership-glass/releases/download/v1.5.1/mothership-glass-1.5.1-1-x86_64.pkg.tar.zst)
- [SHA256 checksums](https://github.com/jess309/mothership-glass/releases/download/v1.5.1/SHA256SUMS)
- [Complete source archive](https://github.com/jess309/mothership-glass/releases/download/v1.5.1/mothership-glass-1.5.1-source.tar.gz)
- [All dependencies by feature](https://github.com/jess309/mothership-glass/blob/v1.5.1/docs/dependencies.md) · [Setup and removal](https://github.com/jess309/mothership-glass/blob/v1.5.1/README.md)

Download the package and checksum file into the same folder and run the following there.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.5.1-1-x86_64.pkg.tar.zst
```
