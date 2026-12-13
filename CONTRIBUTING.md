# Contributing

Describe the change and the Plasma version, session type and scale factor you tested. Include a screenshot of visual changes with private information removed. Do not commit session dumps, local configurations, credentials or native plugin binaries.

Run the tests from the checkout.

```sh
python -B -m unittest discover -s tests
python tools/frames.py
git diff --exit-code -- share
```

The tests use a simulated KWin session and check the theme assets, preset and rollback logic. To build the package on Arch Linux, use `makepkg -s` from the repository root. For changes to rendering, check a top panel, a floating bottom dock, dropdown menus and a Qt window at integer and fractional scale. Check KDE Blur and Glass when available.

Describe dependency and licensing changes. A maintainer may use an automated reviewer to check pull requests. A review approval does not merge or release code.

## Releasing

Run `tools/preview.sh` on Arch with GCC, pkgconf, Python, Qt 6.9 or newer (including Qt Quick and Qt SVG), KSvg, libwebp and Noto Sans installed. It renders the README animation, still image and dock comparison offscreen using sample data. Check both color modes, the notification gesture and the reduced-motion fallback before committing the files in `docs/`.

Build in a clean checkout with `tools/release.sh /path/to/empty-output-directory`. The public package omits the builder's local package inventory and paths, recomputes the file manifest and ships a SHA-256 digest. Inspect all archive entries, review the staged changes and verify the install and rollback in a disposable user session before releasing. Use a GitHub no-reply email for public commits.
