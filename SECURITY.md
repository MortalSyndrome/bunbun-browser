# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 2.0.x | ✅ |
| older / unversioned snapshots | ❌ |

BunbunGo 2.0 is the current release line. Security fixes land on `main` and
in tagged releases.

## Reporting a vulnerability

Please report security issues **privately** using GitHub's private
vulnerability reporting:

https://github.com/MortalSyndrome/bunbungo-browser/security/advisories/new

If that form is unavailable, contact the maintainer
[@MortalSyndrome](https://github.com/MortalSyndrome) privately on GitHub
instead of opening a public issue. Do not include exploit details in public
issues, discussions or pull requests.

Helpful details to include:

- BunbunGo version (`bunbungo --version`), OS/distribution, Qt and PyQt
  versions (`python3 -c "from PyQt6.QtCore import QT_VERSION_STR, PYQT_VERSION_STR; print(QT_VERSION_STR, PYQT_VERSION_STR)"`).
- Steps to reproduce and the impact you believe is possible.
- Whether the issue occurs in a normal window, private window, the installer,
  the cookie importer or the packaging scripts.

We aim to acknowledge reports within a few days and will coordinate a fix and
disclosure timeline with you.

## What is in scope

- BunbunGo's own Python code, launcher scripts, installer/uninstaller and
  desktop files (this repository).
- Privacy and data-handling issues: unexpected persistence in private
  windows, history/session leaks, cookie import handling or unsafe file
  handling.
- Insecure defaults in the browser shell, local IPC or drag-and-drop.

Out of scope for this repository, but still important:

- **Qt WebEngine / Chromium vulnerabilities** (rendering engine, network
  stack, V8, sandbox escapes). These must be fixed by updating the system
  `qt6-webengine` / `PyQt6-WebEngine` packages; report them to the Qt
  security team and your distribution. BunbunGo deliberately uses the
  system's WebEngine version instead of shipping its own Chromium.
- Vulnerabilities in third-party packages listed in `requirements-dev.txt`
  or distribution packages.

## Security model and notes

- BunbunGo has no server, account system, sync, telemetry or background
  updater. Web content talks only to sites you open and to the search engine
  you select.
- Chromium's sandbox is enabled by default. Environment variables
  `BUNBUNGO_NO_SANDBOX` (and the legacy `FEATHER_NO_SANDBOX`) add
  `--no-sandbox`; use them only in tests or trusted containers without user
  namespaces.
- The optional software-rendering and memory-saver flags trade performance for
  lower memory use; they are not a security boundary.
- **Private windows** use a memory-only profile shared by all private windows
  for the lifetime of the BunbunGo process. Closing one private window does
  not clear that shared profile; quitting BunbunGo does. Downloads initiated
  from a private window are still written to the download directory. History,
  session tabs, closed tabs and window geometry are not saved from private
  windows.
- **Local data:** settings, bookmarks, history, quick links and session are
  stored as unencrypted JSON in `~/.config/bunbungo` (or
  `BUNBUNGO_CONFIG_DIR`). Protect them with OS file permissions, disk
  encryption and a locked screen.
- **Cookie import** reads the local Brave/Chromium `Default` profile and may
  query the desktop keyring via `secret-tool`. It copies the database to a
  temporary directory and removes the copy afterwards; nothing is sent over
  the network.
- **Icons/assets** are bundled with the application, not downloaded at
  runtime.

Thank you for helping keep BunbunGo and its users safe.
