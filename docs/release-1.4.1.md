The **Snow Leopard Glass** dock now traces the shape of each icon with a soft blue glow when you hover or an app needs attention. It fades over 120 ms and keeps notification badges, reflections and running lights separate.

![The glow follows the Files folder tab and the rounded compass icon](https://raw.githubusercontent.com/jess309/mothership-glass/v1.4.1/docs/dock-glow.png)

New docks created with `mothership-ux panels` start with window thumbnails off. Existing docks keep their preferences. To change yours, open **Configure Icons-Only Task Manager → Appearance** and toggle **Show small window previews when hovering over tasks**.

### Install or upgrade on Arch Linux and EndeavourOS

Download the [x86_64 package](https://github.com/jess309/mothership-glass/releases/download/v1.4.1/mothership-glass-1.4.1-1-x86_64.pkg.tar.zst) and [SHA256SUMS](https://github.com/jess309/mothership-glass/releases/download/v1.4.1/SHA256SUMS) into the same folder. Run this command there to check the download and install the unsigned package.

```sh
sha256sum --check --ignore-missing SHA256SUMS && sudo pacman -U ./mothership-glass-1.4.1-1-x86_64.pkg.tar.zst
```

If you previously used the [per-user installer](https://github.com/jess309/mothership-glass/blob/v1.4.1/README.md#mothership-settings), update that copy from the [1.4.1 source archive](https://github.com/jess309/mothership-glass/releases/download/v1.4.1/mothership-glass-1.4.1-source.tar.gz) too. Plasma loads per-user widgets first.

Sign out and back in. In **Mothership Glass → Dock**, choose **Snow Leopard Glass** and select **Apply**. If you already use that style, apply **Liquid Glass** first and then switch back to regenerate the shelf artwork. The contour glow needs GPU rendering and one Icons-Only Task Manager on the dock. Other layouts get a soft radial highlight.

[View changes since 1.4.0](https://github.com/jess309/mothership-glass/compare/v1.4.0...v1.4.1)
