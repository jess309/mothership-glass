# Mothership Glass 1.4.0 — Copy across Linux and Mac

Mothership Glass now includes **optional shared text clipboard support for Linux and Mac**. Copy on one computer and paste on the other. A Mac with Apple's Universal Clipboard already configured can also bridge text to a nearby iPhone or iPad.

The feature is **off by default**. Pair your own devices with locally generated certificates, verify both fingerprints, and explicitly enable each companion. Users without a Mac can keep using every other Mothership feature without setting this up.

- Linux pairing, start/stop, connection status and clipboard-free ping commands.
- A source-based Mac companion with separate preparation and activation steps.
- Mutual TLS, certificate pinning and a listener restricted to one private LAN address and one paired client.
- Lock/sleep suspension, fresh baselines, echo suppression and filtering for marked sensitive clipboard items.
- No shared credentials, personal configuration, clipboard logs or internet relay.

This release transfers text only. The Mac must be awake and unlocked. iPhone/iPad support depends on Apple's existing Universal Clipboard; it is not standalone iOS background sync. Unmarked sensitive text cannot reliably be distinguished from ordinary text, so stop syncing before copying anything you do not want shared.

Start with the [clipboard setup guide](https://github.com/jess309/mothership-glass/blob/v1.4.0/docs/clipboard.md). Download the Arch package for Linux and the complete source archive for the Mac companion, and verify both against `SHA256SUMS`.

Validation includes protocol/TLS and lifecycle tests with mock clipboards, native Mac preparation and compilation, an isolated Wayland selection test, and an Arch package build. Release archives are audited for pairing credentials, private configuration, bytecode and builder inventory. No personal clipboard content is used in validation.
