# Artwork and assets

BunbunGo's mascot and icons are an important part of its identity.

- `files/assets/icon.png` — master application icon (bunny hugging the Earth).
- `files/assets/icon_256.png` — 256 px icon used in the app and About page.
- `files/assets/bunny.png` — hero artwork shown on the native new tab page.
- `files/icons/<size>x<size>/apps/bunbungo.png` — hicolor icon theme sizes
  (16, 24, 32, 48, 64, 128, 256 and 512 px) derived from the master icon.

Unless otherwise noted, all artwork in this repository is part of BunbunGo and
is distributed under the project's [MIT License](../LICENSE) together with the
source code. When contributing new artwork or image assets, please only submit
work you created or have the right to license under these terms, and mention
the source in your pull request.

## Website assets

The bilingual project website (published with GitHub Pages from `docs/`) is a
hand-built Material 3 landing page with a Persian RTL edition at `/` and an
English LTR edition at `/en/`:

- `docs/index.html` and `docs/en/index.html` — the two generated landing pages
  (theme switching, navigation drawer, screenshot gallery with lightbox,
  download cards, install tabs, FAQ and copy buttons).
- `docs/assets/css/m3.css` — shared Material 3 stylesheet (design tokens,
  components, light/dark palettes, RTL and responsive rules).
- `docs/assets/js/main.js` — shared progressive-enhancement script.
- `docs/assets/img/` — web app icons (`favicon.ico`, `icon-64.png`,
  `apple-touch-icon.png`) and the two 1200×630 social preview cards
  `og-fa.jpg` and `og-en.jpg`, rendered from BunbunGo artwork and the
  new-tab screenshot.
- `docs/screenshots/*.webp` — web-optimised copies of the 1180×780 native
  screenshots (lossless PNG originals sit alongside the WebP files).
- `docs/assets/fonts/Vazirmatn-Variable.woff2` — the
  [Vazirmatn](https://github.com/rastikerdar/vazirmatn) variable font by
  Saber Rastikerdar, self-hosted for the Persian edition. It is **not** covered
  by the MIT License; it is distributed under the SIL Open Font License 1.1,
  included alongside the font in `docs/assets/fonts/OFL.txt`.
- `docs/assets/fonts/Roboto-Variable.woff2` — the
  [Roboto](https://fonts.google.com/specimen/Roboto) variable font by Google,
  self-hosted for the English edition. It is **not** covered by the MIT
  License; it is distributed under the Apache License 2.0, included alongside
  the font in `docs/assets/fonts/Roboto-LICENSE.txt`.
- `docs/assets/icons/` — the subset of
  [Material Symbols](https://fonts.google.com/icons) (Google) inlined as an SVG
  sprite in the pages. The icons are **not** covered by the MIT License; they
  are distributed under the Apache License 2.0, included in
  `docs/assets/icons/LICENSE.txt`.
