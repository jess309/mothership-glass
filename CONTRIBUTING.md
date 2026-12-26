# Contributing

Describe the change and the Plasma version, session type and scale factor you tested. Include a screenshot of visual changes with private information removed. Do not commit session dumps, local configurations, credentials or native plugin binaries.

Run these checks from the repository root with the [build and test dependencies](docs/dependencies.md#source-testing-and-release-builds) installed.

```sh
QT_QPA_PLATFORM=offscreen python -B -m unittest discover -s tests
bash tools/test-apps.sh
python tools/frames.py
git diff --exit-code -- share
```

The Python suite covers theme assets, presets and rollback using a simulated KWin session. The app checks use a private D-Bus session and offscreen Qt to exercise Files in Light and Dark and check browser profiles. Keep personal profiles and sign-in data out of tests and reports. The final two commands regenerate the theme frames and check for differences. Run them in a clean checkout.

Build the Arch package with `makepkg -s`. For rendering changes, check the top panel, both dock styles, menus and Qt windows at integer and fractional scales. Switch between Light and Dark with each dock style and check KDE Blur and Glass when available.

Describe dependency and licensing changes. A maintainer may use an automated reviewer to check pull requests. A review approval does not merge or release code.

## Clipboard bridge

The optional companion lives in `macos/clipboard`. Keep pairing files and compiled helpers out of commits. Its portable tests run with `python -B -m unittest discover -s tests -p 'test_macos_clipboard*.py'`. They use temporary test certificates and loopback TLS sockets with mock clipboards. OpenSSL 3 or newer must be available on `PATH` for these tests. Run the Swift helper's `--self-test` mode after compiling on macOS. Installer smoke tests should prepare only into an isolated temporary directory and must not activate a login agent. Use ping or session-status checks for validation unless a user explicitly agrees to a live clipboard test.

The Linux client lives in `share/mothership-glass/clipboard`. Run all clipboard tests with `python -B -m unittest discover -s tests -p '*clipboard*.py'`. On Linux, `bash tools/test-clipboard-wayland.sh` creates its own temporary runtime and virtual compositor for synthetic selection tests. It must never be pointed at a person's existing Wayland session. The GitHub validation workflow runs this check in an isolated environment.

## README tour

Run `tools/preview.sh` from the repository root to regenerate `docs/effects.webp`, `docs/preview.png` and `docs/docks.png` for the README. The renderer uses a temporary home, generated travel prints and offscreen Qt windows. It does not need a running Plasma session or a paired device.

On Arch, install the [Files and Quick Look build dependencies](docs/dependencies.md), GCC, pkgconf, Python, Qt 6.9 or newer with Qt Quick, Qt Test and Qt SVG, Kirigami, KSvg, Breeze icons, libwebp and Noto Sans. For the 1080p tour, install FFmpeg with libx264 and FluidSynth. Download [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) and keep the SoundFont outside the checkout. The published mix uses version 2.0.3. Choose unused output paths.

```sh
tools/preview.sh --video /path/to/silent.mp4
tools/score.sh /path/to/silent.mp4 /path/to/GeneralUser-GS.sf2 /path/to/tour.mp4
```

The first command regenerates the README media and creates a silent master. The second renders the original score from `tools/lounge.py` and adds a stereo AAC track without re-encoding the video. Review the mix and closing fade before replacing `docs/mothership-glass.mp4`. If the running time changes, update the score, fade and duration in `tools/score.sh`.

Check both fan drops, the Files views, Overview reordering, the theme transition and the loop point. Verify that the still matches the first frame and update the README chapter times as needed. The two player links and the MP4 download link in the README point to a specific commit. Update all three after committing a new video.

## Releasing

Build in a clean checkout with `tools/release.sh /path/to/empty-output-directory`. The public package omits the builder's local package inventory and paths, recomputes the file manifest and ships a SHA-256 digest. Inspect all archive entries, review the staged changes and verify the install and rollback in a disposable user session before releasing. Use a GitHub no-reply email for public commits.
