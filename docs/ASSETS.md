# Artwork and assets

BunBunGo's mascot and icons are an important part of its identity.

- `files/assets/icon.png` — master application icon (bunny hugging the Earth).
- `files/assets/icon_256.png` — 256 px icon used in the app and About page.
- `files/assets/bunny.png` — hero artwork shown on the native new tab page.
- `files/icons/<size>x<size>/apps/bunbungo.png` — hicolor icon theme sizes
  (16, 24, 32, 48, 64, 128, 256 and 512 px) derived from the master icon.

Unless otherwise noted, all artwork in this repository is part of BunBunGo and
is distributed under the project's [MIT License](../LICENSE) together with the
source code. When contributing new artwork or image assets, please only submit
work you created or have the right to license under these terms, and mention
the source in your pull request.

## Website assets

The Persian project website (published with GitHub Pages from `docs/`) uses a
subset of these assets plus optimised copies for the web:

- `docs/index.html`, `docs/assets/css/` and `docs/assets/js/main.js` — the
  single-page Persian landing page (RTL, dark/light themes, gallery, download
  and install instructions).
- `docs/assets/img/` — web icons, the bunny mascot and the 1200×630 social
  preview card `og-card.jpg` generated from BunBunGo artwork.
- `docs/screenshots/*.webp` — web-optimised copies of the 1180×780 native
  screenshots.
- `docs/assets/fonts/Vazirmatn-Variable.woff2` — the
  [Vazirmatn](https://github.com/rastikerdar/vazirmatn) variable font by
  Saber Rastikerdar. It is **not** covered by the MIT License; it is
  distributed under the SIL Open Font License 1.1, included alongside the font
  in `docs/assets/fonts/OFL.txt`.
