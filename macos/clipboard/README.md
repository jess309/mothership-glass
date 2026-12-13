# Optional Mac companion

Connect your Linux clipboard to a Mac on the same private LAN. When Apple's Universal Clipboard already works between that Mac and your iPhone or iPad, the Mac can bridge text between those devices and Linux.

This companion is optional and starts disabled. It needs an awake, unlocked Mac logged into its graphical session. It does not add standalone background clipboard access to iOS. Existing Universal Clipboard requirements still apply, including the same Apple Account, Handoff, Bluetooth and Wi-Fi on supported nearby Apple devices. See [Apple's setup requirements](https://support.apple.com/en-gb/102430).

## Requirements

- Python 3.10 or newer, OpenSSL 3 or newer on `PATH`, and Apple's Command Line Tools (`swiftc`).
- A Linux client implementing the Mothership Clipboard protocol and its own locally generated `clientAuth` certificate.
- Private LAN IPv4 addresses for both computers, with TCP port 48738 reachable from Linux to the Mac. Address changes require reconfiguration. The installer does not change firewall, router, sleep or security settings.

## Pair, then explicitly enable

1. Generate the client certificate and private key on Linux. Keep its private key on Linux. Transfer only its public PEM certificate to the Mac, and compare the certificate's SHA256 fingerprint through a trusted channel.
2. From the complete Mothership Glass source checkout on the Mac, run the command below. Replace the uppercase placeholders with your own values. The installer requires OpenSSL 3 or newer; macOS's bundled LibreSSL is insufficient.

```sh
python3 macos/clipboard/installer.py prepare \
  --bind MAC_LAN_IPV4 \
  --client-ip LINUX_LAN_IPV4 \
  --client-cert /path/to/client-public.pem \
  --client-sha256 CLIENT_CERTIFICATE_SHA256
```

Preparation validates the client certificate and fingerprint, creates a new local server key/certificate, compiles the native pasteboard helper, and prints the server certificate's SHA256 fingerprint. It does not load a login agent, listen on the network, or read or change the clipboard. It refuses to replace an existing pairing.

3. Pin the printed server fingerprint in the Linux client and configure its Mac address and port. Verify both device fingerprints before enabling either side.
4. Enable the companion explicitly from your regular logged-in Mac account:

```sh
python3 macos/clipboard/installer.py start
python3 macos/clipboard/installer.py status
python3 macos/clipboard/installer.py session-status
```

`session-status` checks only lock/session state. A result of `ready` means clipboard access is permitted by the session checks; it does not test a clipboard transfer. Starting installs a user LaunchAgent for this login and future graphical logins. The service binds only to the supplied Mac LAN address and accepts only the supplied Linux source address and exact client certificate.

The prepared files live under `~/Library/Application Support/MothershipClipboard` with owner-only permissions. The private key remains there. The LaunchAgent is `~/Library/LaunchAgents/org.mothership.clipboard.plist`. After preparation, the copied management script can be used without keeping the source checkout:

```sh
python3 "$HOME/Library/Application Support/MothershipClipboard/manage.py" status
python3 "$HOME/Library/Application Support/MothershipClipboard/manage.py" stop
```

`stop` unloads the agent and removes its automatic login startup file. It retains local pairing keys. To remove or re-pair the companion, stop it first, then remove its `MothershipClipboard` application-support directory yourself. Generate fresh credentials and verify fingerprints again before pairing another computer. The server certificate expires after two years.

## What is shared

While enabled, the service shares eligible text copied after the connection's initial baseline. It resets the baseline after lock, sleep, session changes and reconnects, so previously copied text is not sent when syncing resumes. Incoming text updates the baseline to suppress echoes. Each poll asks the native general pasteboard for its string even if the change counter is unchanged, so Universal Clipboard can retrieve text lazily.

Empty, oversized, NUL-containing, binary-control, file/image, concealed, password-marked, transient and automatically generated items are skipped. Sensitive text that an application copies as ordinary unmarked text cannot reliably be distinguished from other text; stop syncing before copying anything you do not want on the paired computer. Clipboard contents are not logged or saved by this service. Destination applications and clipboard-history tools may retain copied text according to their own settings.

Transport uses mutual TLS 1.2 or newer with one pinned client certificate and a pinned server certificate on Linux. There is no internet relay. General pasteboard writes allow Apple's existing Handoff behavior; Apple controls whether and when an iPhone/iPad clipboard becomes available.

## Protocol and checks

UTF-8 JSON lines; one response per request, no unsolicited messages. The line limit is 2 MiB including LF. The text limit is 262144 UTF-8 bytes.

| Request | Response |
| --- | --- |
| `{"op":"ping"}` | `{"state":"pong"}` without clipboard access |
| `{"op":"poll"}` | `idle`, `locked`, or `{"state":"text","text":"..."}` |
| `{"op":"set","text":"..."}` | `ok` or `locked`; invalid text is ignored |

Use a poll interval of about 0.8 seconds. Malformed requests receive a generic error and close the connection. The Mac requires the presented client certificate's DER bytes to exactly match the paired certificate after TLS verification.

Portable protocol/TLS and installer tests are in `tests/test_macos_clipboard.py` and `tests/test_macos_clipboard_installer.py`. They use mock clipboards and temporary test credentials. Compile the Swift source and run its `--self-test` mode to check native validation/session policy without clipboard access. The initial live setup was reported working by its user; that is not a compatibility test matrix across Mac, Linux and iOS versions.
