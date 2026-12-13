# Optional Linux–Mac clipboard sync

Copy text on Linux and paste it on your Mac, or copy on the Mac and paste on Linux. If you already use Apple's Universal Clipboard between the Mac and an iPhone or iPad, the Mac can bridge that text to Linux too.

**Disabled by default.** Installing Mothership Glass adds the commands and an inactive user service. Pairing and starting are separate, explicit actions on both computers. Users without a Mac can ignore this feature entirely.

## Before pairing

- Use a local Plasma Wayland session on Linux with `wl-clipboard` 2.2 or newer, `python-dbus`, `python-gobject` and OpenSSL 3 or newer. The optional client uses Plasma's screen-lock service and logind to suspend transfers when the local session is locked, inactive or sleeping.
- On the Mac, use Python 3.10 or newer, OpenSSL 3 or newer on `PATH`, and Apple's Command Line Tools. Keep the Mac awake, unlocked and logged into its graphical session while syncing.
- Both computers must be on the same trusted private IPv4 LAN. The Mac listens on its chosen LAN address, TCP port 48738, and accepts only the paired Linux source address and client certificate. Stable LAN addresses are useful; DHCP address changes require reconfiguration.
- For iPhone/iPad text, first confirm Universal Clipboard works with the Mac. Apple's requirements include nearby supported devices using the same Apple Account, Wi-Fi, Bluetooth and Handoff. See [Apple's setup guide](https://support.apple.com/en-gb/102430). This feature does not provide standalone background clipboard sync on iOS.

The setup does not change firewall/router rules, sleep settings or existing credentials. If your firewall blocks the chosen LAN connection, review that separately before enabling the feature.

## Pair your own computers

On Linux, install the optional dependencies and generate your own client identity:

```sh
sudo pacman -S --needed wl-clipboard python-dbus python-gobject openssl
mothership-clipboard init
mothership-clipboard export-client --output ./mothership-client-public.pem
```

`init` prints the public certificate's SHA256 fingerprint. Transfer **only** `mothership-client-public.pem` to the Mac through a trusted method. Keep the private key on Linux. Compare the fingerprint displayed on Linux with the value used for pairing on the Mac.

Download the complete source archive from the same Mothership Glass release to the Mac and extract it. In that source directory:

```sh
python3 macos/clipboard/installer.py prepare \
  --bind MAC_LAN_IPV4 \
  --client-ip LINUX_LAN_IPV4 \
  --client-cert /path/to/mothership-client-public.pem \
  --client-sha256 CLIENT_CERTIFICATE_SHA256
```

Replace the uppercase placeholders with your own addresses and fingerprint. Preparation compiles the Mac helper and generates a new server key/certificate locally. It remains disabled and prints the server certificate's SHA256 fingerprint. Compare that fingerprint and use it on Linux:

```sh
mothership-clipboard configure \
  --host MAC_LAN_IPV4 \
  --server-sha256 SERVER_CERTIFICATE_SHA256
```

No network discovery, shared default secrets, account credentials or internet relay are used. Each pairing is specific to the certificates you verified.

## Enable, check or stop

Start the Mac companion, then start Linux from an unlocked graphical terminal:

```sh
# Mac, from the source directory
python3 macos/clipboard/installer.py start

# Linux
mothership-clipboard ping
mothership-clipboard start
mothership-clipboard status
```

`ping` verifies the pinned TLS connection and protocol without reading or changing either clipboard. On the Mac, `python3 macos/clipboard/installer.py session-status` checks lock/session readiness without clipboard access.

Explicitly starting enables user-session startup on future logins. To stop and disable automatic startup:

```sh
# Linux
mothership-clipboard stop

# Mac
python3 "$HOME/Library/Application Support/MothershipClipboard/manage.py" stop
```

Pairing keys stay on their originating computers. Linux stores them under `$XDG_CONFIG_HOME/mothership-clipboard` (normally `~/.config/mothership-clipboard`); the Mac uses `~/Library/Application Support/MothershipClipboard`. Both locations use owner-only permissions. To remove pairing data, stop both services first, then delete those directories explicitly. Re-pair with fresh credentials to change the paired computer. Certificates are generated with a two-year lifetime; rotate and re-verify the pairing before expiry.

The Linux command refuses to start if an existing user service overrides its packaged unit. It never replaces a previous custom clipboard service or its credentials automatically.

## What gets copied

The bridge handles UTF-8 text up to 256 KiB. It skips empty, binary-control, oversize, file/image, concealed, password-marked, transient and sensitive items where the source application provides the relevant markers. It establishes a fresh baseline on startup/reconnection and after lock/sleep transitions, so previously copied text is not replayed when syncing resumes. The first selection offered by a new Wayland watcher establishes its baseline. Incoming text is suppressed from the return path to avoid echoes.

**Ordinary unmarked text cannot be identified as a password reliably.** While enabled, eligible text is copied automatically to the paired device. Stop syncing before copying anything you do not want shared. Mothership does not log or persist clipboard text; destination applications and clipboard-history tools may retain it according to their own settings.

When the Mac is locked, asleep or unavailable, Linux drops changes rather than queuing them for later. Apple's handling of Universal Clipboard determines when iPhone/iPad text becomes available; it is temporary and may need copying again. If another clipboard-sync tool is enabled, disable that tool's clipboard sharing to avoid loops.

## Validation and scope

Tests cover the Linux and Mac protocol together over temporary mutual-TLS connections, exact certificate pins, byte limits, initial baselines, echo suppression, lock transitions and sensitive-item filtering using mock clipboards. A separate isolated Wayland compositor test checks actual selection events without using a person's clipboard. The Mac installer is checked using temporary credentials and native compilation. The initial live setup was reported working by its user; these checks are not a complete Mac/iOS/Linux compatibility matrix.

See the [Mac companion details](../macos/clipboard/README.md) for its protocol and lifecycle.
