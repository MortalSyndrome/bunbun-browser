# Contributing to BunBunGo

Thanks for your interest in improving BunBunGo! Bug reports, design
discussions, documentation fixes, translations, packaging help and focused
pull requests are all welcome.

By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to help

- **Report bugs** with the issue form; include exact steps, expected/actual
  behavior, OS and Qt/Python versions (`bunbungo --version`, `python3 --version`,
  Qt version from `Settings → About` or your package manager).
- **Request features** by describing the problem and the smallest useful
  solution. Keep BunBunGo's philosophy in mind: native Qt UI, low memory use,
  no telemetry and no cloud dependency.
- **Improve docs** — the English README/architecture notes and the Persian
  manual `GUIDE.md` are both maintained in-tree. When you change user-facing
  behavior, update the relevant docs.
- **Test on real systems** — especially low-RAM machines, X11 without
  compositing (e.g. XFCE), Void Linux and packaging paths.

## Development setup

BunBunGo is pure Python 3 (3.10+) plus PyQt6 and Qt WebEngine. There is no
build step.

**Void Linux:**

```sh
sudo xbps-install -S python3 python3-PyQt6 python3-PyQt6-WebEngine \
  qt6-webengine python3-cryptography
```

**Other distributions:** install the equivalents of PyQt6, PyQt6-WebEngine
(Qt 6 WebEngine) and `cryptography`, or use a virtual environment:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
```

Run from source:

```sh
python3 files/bunbungo.py
```

Headless checks:

```sh
make compile
make test
# or:
QT_QPA_PLATFORM=offscreen BUNBUNGO_NO_SANDBOX=1 \
  python3 -m unittest discover -s tests -v
```

`BUNBUNGO_NO_SANDBOX` is for test environments without user namespaces; never
use it as a default for daily browsing.

## Coding guidelines

- **Stay native.** Browser chrome and internal pages are built with Qt widgets
  and QPainter. Do not add an HTML UI layer or a web view for chrome.
- **Be frugal with memory.** Avoid eager timers, large caches or work on every
  tab; remember that empty tabs must not create renderers. Keep tabs and
  renderers lazily created as they are today.
- **Respect theming.** Read colors from `ThemeManager` tokens rather than
  hard-coding hex values, and subscribe to `theme.changed` so light/dark/auto
  all look right.
- **Draw icons, don't bundle a font.** Add new icons to
  `files/bunbungo_icons.py` (24×24 coordinate space) unless there is a strong
  reason not to.
- **Keep dependencies minimal.** Runtime dependencies are Python 3, PyQt6,
  PyQt6-WebEngine, Qt WebEngine and cryptography (for cookie import only).
  Discuss new dependencies in an issue first.
- **Python style:** follow PEP 8, 4-space indentation, keep functions/modules
  focused, and preserve Python 3.10+ compatibility. No formatter is enforced,
  so match the surrounding style.
- **Data safety.** Persist state via `bunbungo_store` (atomic JSON writes).
  Do not break existing files in `~/.config/bunbungo`, and keep legacy
  `feather://` / `FEATHER_*` compatibility working.
- **Privacy defaults.** Do not add analytics, crash reporting, automatic
  background requests or cloud accounts. Any network feature must be explicit
  and user-initiated.

## Tests and pull requests

- Add or update tests in `tests/` for every behavior change. Store, URL and
  crypto logic should be unit-tested; UI changes should have a smoke test
  when practical.
- Ensure `make compile` and `make test` pass locally.
- Screenshots or short recordings help a lot for visual changes. Attach them
  in the pull request.
- Keep pull requests small and focused; one logical change per PR is ideal.
- Write clear commit messages (imperative summary, body when useful). No
  special commit format or DCO sign-off is required.
- By submitting a contribution you agree that it is licensed under the
  project's [MIT License](LICENSE), and that you have the right to submit it
  (including any artwork or assets).

## Reporting security issues

Do **not** open a public issue for a security problem. Please follow
[SECURITY.md](SECURITY.md) instead.

## Translations

The UI strings are currently English. The Persian manual lives in
`GUIDE.md` and the Persian README in `README.fa.md`. If you want to add UI
translations, please open an issue first so we can agree on the approach
(Qt translations vs. a small in-tree string table) without adding overhead
to startup.
