# Changelog

All notable changes to BunbunGo are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.0.1] - 2026-12-19

### Changed

- Renamed the project brand from BunBunGo to **BunbunGo** across the
  application, CLI, desktop entry, installer, documentation and tests.
- Renamed the repository to `bunbungo-browser`; release downloads and the
  website now live under the new name (old links redirect).
- Rebuilt the project website with a Material 3 design system and added an
  English edition alongside the Persian site.

## [2.0.0] - 2026-12-18

First public release under the BunbunGo name, continuing the earlier Feather
2.0 codebase.

### Added

- Native Qt 6 / PyQt6 browser shell: frameless window, custom title bar,
  elastic tab bar, toolbar, bookmark bar, find bar, 24 px status bar and live
  PSS memory meter.
- Native new tab page with bunny-and-globe hero, time-aware greeting, date,
  search/URL field and editable quick links (up to 10).
- Native internal pages in `bunbungo://` namespace: `newtab`, `history`,
  `bookmarks`, `downloads`, `settings` and `about`.
- Address bar with URL heuristics (`to_url`), pretty URL display, suggestions
  from bookmarks/history/search and six search engines (DuckDuckGo Lite by
  default, DuckDuckGo, Google, Brave Search, Startpage, Bing).
- Memory saver: background tabs freeze after 20 seconds and are discarded
  after a configurable timeout (60/120/300/600 s, default 120 s).
- Private windows with a shared memory-only WebEngine profile, private title
  and badge, and no history/session persistence.
- Download manager with unique filenames, progress, speed, open/reveal,
  cancel and clear-finished actions.
- Find in page (`Ctrl+F`, `F3`, `Shift+F3`), per-tab zoom levels, Save as
  PDF (`Ctrl+P`), Save page (`Ctrl+S`), View source (`Ctrl+U`), full screen
  (`F11`).
- Bookmarks (up to 30 shown in the bookmark bar), searchable history with
  grouping and clear confirmation, session restore, reopen closed tabs
  (`Ctrl+Shift+T`) and single-instance local IPC.
- Offline cookie import from Brave and Chromium `Default` profiles,
  including `v10`/`v11` AES decryption and keyring lookup via `secret-tool`.
- Light, dark and automatic themes with a pastel palette, QSS token system,
  QPainter-drawn icon set and bundled HiDPI icons/assets.
- Drag-and-drop of URLs/files/text, `-p/--private`, `-n/--new-window`,
  `-v/--version`, `-h/--help` CLI options.
- Per-user installer (`install-user.sh`), uninstaller, Void Linux
  `xbps-src` template and packaging scripts.
- Automated test suite (store, URL rules, downloads, cookie crypto, CLI and
  headless UI smoke tests) and GitHub Actions CI.
- Documentation: English README and architecture notes, Persian README and
  comprehensive Persian guide (`GUIDE.md`).

### Changed

- Renamed project and installed application from Feather to BunbunGo
  (`bunbungo` command, `bunbungo://` internal URLs, `~/.config/bunbungo`
  default config folder).
- One-time migration copies an existing legacy `~/.config/feather` folder
  when the new config folder does not exist; legacy `feather://` links and
  `FEATHER_*` environment variables remain accepted.
- Pure-Python Void Linux package template (`bunbungo-browser`) with updated
  metadata and homepage; no architecture-specific code.

### Fixed

- Private windows no longer record visited HTTP/HTTPS pages into history.
- Download progress/state callbacks use default-argument lambdas to avoid
  PyQt signal-arity issues.
- Qt popups, dialogs and the suggestion list render with rounded masks on
  X11 without a compositing manager.
- Window geometry/maximized state is omitted from private windows and the
  session store is left untouched when private windows close.

### Security

- Chromium sandbox remains enabled by default; `--no-sandbox` requires an
  explicit environment variable (`BUNBUNGO_NO_SANDBOX` / legacy
  `FEATHER_NO_SANDBOX`).
- Added [SECURITY.md](SECURITY.md) with vulnerability reporting guidance.

[Unreleased]: https://github.com/MortalSyndrome/bunbungo-browser/compare/v2.0.1...HEAD
[2.0.1]: https://github.com/MortalSyndrome/bunbungo-browser/releases/tag/v2.0.1
[2.0.0]: https://github.com/MortalSyndrome/bunbungo-browser/releases/tag/v2.0.0
