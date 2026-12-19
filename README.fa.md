<div dir="rtl">

# BunbunGo 2.0.1 🐰

مرورگر سبک، مدرن و بومی برای لینوکس بر پایهٔ PyQt6 / Qt WebEngine — با رابط کاربری کاملاً دست‌ساز (بدون HTML/وب برای رابط)، حالت روشن و تاریک، حالت خصوصی، مدیریت حافظه و صفحات داخلی بومی.

**وب‌سایت:** [وب‌سایت رسمی BunbunGo](https://mortalsyndrome.github.io/bunbungo-browser/) · **راهنمای جامع فارسی:** [GUIDE.md](GUIDE.md) · **معماری:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · **English:** [README.md](README.md)

## ویژگی‌ها

- **رابط کاربری مدرن و بومی**: نوار تب سفارشی با تب‌های کشسان، نوار آدرس با پیشنهادهای هوشمند (تاریخچه، نشانک‌ها، جستجو)، نوار نشانک‌ها، نوار یافتن در صفحه، اعلان‌های کشسان (Toast) و دیالوگ‌های گرد.
- **سبک و کم‌مصرف**: تب‌های پس‌زمینه پس از ۲۰ ثانیه منجمد و پس از زمان تعیین‌شده (پیش‌فرض ۱۲۰ ثانیه) آزاد می‌شوند. تب جدید (صفحهٔ خانه) هیچ پردازهٔ رندری نمی‌سازد. نشانگر زندهٔ مصرف RAM در نوار وضعیت.
- **صفحهٔ خانهٔ بومی**: جستجو، تاریخ و ساعت، میان‌برهای سریع قابل ویرایش.
- **صفحات داخلی**: `bunbungo://history`، `bunbungo://bookmarks`، `bunbungo://downloads`، `bunbungo://settings`، `bunbungo://about`.
- **حالت خصوصی**: پنجرهٔ خصوصی با پروفایل موقت در حافظه (بدون ذخیرهٔ کوکی، کش، تاریخچه یا نشست).
- **مدیر دانلود**: نمایش پیشرفت، سرعت، تکمیل و خطا با اعلان.
- **جستجو در صفحه**، **بزرگ‌نمایی**، **ذخیره به PDF**، **ذخیرهٔ صفحه**، **مشاهدهٔ سورس**، **تمام‌صفحه**، **راست‌کلیک کامل** روی لینک‌ها/تصاویر/متن‌ها.
- **تک‌نمونه‌ای**: باز کردن لینک‌ها از سایر برنامه‌ها در تب جدید همان پنجره.
- **نشست**: بازیابی تب‌های قبلی در اجرای بعدی (قابل خاموش کردن).
- **واردکردن کوکی‌ها از Brave/Chromium** با `bunbungo_import.py`.
- **سازگاری با نسخهٔ قبلی (Feather)**: پوشهٔ `~/.config/feather` در نخستین اجرا کپی می‌شود و پیوندهای `feather://` و متغیرهای `FEATHER_*` همچنان کار می‌کنند.

راهنمای جامع کاربری، آموزش، معماری و پرسش‌های متداول در فایل [GUIDE.md](GUIDE.md) قرار دارد. تصاویر محیط برنامه در `docs/screenshots/` موجود است.

## میان‌برها

| کلید | کار |
| --- | --- |
| `Ctrl+T` | تب جدید |
| `Ctrl+N` / `Ctrl+Shift+N` | پنجرهٔ جدید / پنجرهٔ خصوصی |
| `Ctrl+W` | بستن تب |
| `Ctrl+Shift+T` | بازکردن تب بسته‌شده |
| `Ctrl+L` | پرش به نوار آدرس |
| `Ctrl+R` / `F5` | بارگذاری مجدد |
| `Ctrl+Shift+R` | بارگذاری بدون کش |
| `Alt+Left` / `Alt+Right` / `Alt+Home` | عقب / جلو / صفحهٔ خانه |
| `Ctrl+H` / `Ctrl+Shift+O` / `Ctrl+J` | تاریخچه / نشانک‌ها / دانلودها |
| `Ctrl+Shift+B` | نمایش/پنهان‌کردن نوار نشانک‌ها |
| `Ctrl+D` | نشانک‌گذاری صفحه (از نوار آدرس: ستاره) |
| `Ctrl+F` / `F3` / `Shift+F3` | یافتن در صفحه / بعدی / قبلی |
| `Ctrl+Plus` / `Ctrl+Minus` / `Ctrl+0` | بزرگ‌نمایی / کوچک‌نمایی / بازنشانی |
| `Ctrl+P` / `Ctrl+S` / `Ctrl+U` | ذخیره PDF / ذخیرهٔ صفحه / نمایش سورس |
| `F11` | تمام‌صفحه |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | تب بعدی / قبلی |
| `Ctrl+1..9` | انتخاب تب (۹ = آخرین تب) |
| `Ctrl+Q` | خروج |
| `Esc` | بستن نوار یافتن / خروج از تمام‌صفحه / توقف بارگذاری |

## نصب کاربری (بدون نیاز به root)

```sh
./install-user.sh
bunbungo
```

این اسکریپت فایل‌ها را در `~/.local/share/bunbungo`، اجراپذیر را در `~/.local/bin/bunbungo`، میان‌بر را در `~/.local/share/applications/bunbungo.desktop` و آیکون‌ها را در `~/.local/share/icons/hicolor/.../apps/bunbungo.png` نصب می‌کند. `~/.local/bin` در PATH شما جلوتر از `/usr/bin` است، بنابراین دستور `bunbungo` نسخهٔ جدید را اجرا می‌کند.

برای حذف نصب کاربری (تنظیمات و داده‌ها در `~/.config/bunbungo` حفظ می‌شوند):

```sh
./scripts/uninstall-user.sh
```

## اجرا از سورس

نیازمندی‌ها: Python 3.10+، Qt 6 WebEngine، `PyQt6`، `PyQt6-WebEngine` و `cryptography` (فقط برای واردکردن کوکی).

```sh
python3 files/bunbungo.py
make test    # آزمون‌های خودکار (بدون نمایشگر)
```

در Void Linux:

```sh
sudo xbps-install -S python3 python3-PyQt6 python3-PyQt6-WebEngine qt6-webengine python3-cryptography
```

## ساخت بستهٔ Void (xbps)

پوشهٔ `files/` و `template` با ساختار قالب‌های void-packages سازگارند. آرشیو `bunbungo-browser-void.tar.gz` حاوی `srcpkgs/bunbungo-browser/` است. برای ساخت آن `make package` را اجرا کنید یا آن را از صفحهٔ Releases دریافت کنید. پس از قرار دادن در `void-packages/srcpkgs/`:

```sh
./xbps-src pkg bunbungo-browser
sudo xbps-install -y -R hostdir/binpkgs bunbungo-browser
```

نیازمندی‌ها: `python3`، `python3-PyQt6`، `python3-PyQt6-WebEngine`، `qt6-webengine`، `python3-cryptography`.

## ساختار پروژه

- `files/bunbungo.py` — نقطهٔ ورود، پنجرهٔ اصلی، مدیریت تب‌ها، نشست، IPC و حالت خصوصی
- `files/bunbungo_theme.py` — پالت روشن/تاریک و QSS
- `files/bunbungo_icons.py` — آیکون‌های برداری دست‌ساز با QPainter
- `files/bunbungo_store.py` — تنظیمات، نشانک‌ها، تاریخچه، میان‌برها، نشست
- `files/bunbungo_widgets.py` — ویجت‌های سفارشی (نوار تب، نوار آدرس، دیالوگ‌ها و …)
- `files/bunbungo_pages.py` — صفحات داخلی بومی
- `files/bunbungo_downloads.py` — مدیر دانلود
- `files/bunbungo_import.py` — واردکردن کوکی از مرورگرهای Chromium
- `files/assets/` و `files/icons/` — تصاویر و آیکون‌های برنامه (برگرفته از تصویر خرگوش و کرهٔ زمین)
- `install-user.sh` — نصب‌کنندهٔ کاربری
- `scripts/` — ساخت بسته و حذف نصب کاربری
- `tests/` — آزمون‌های واحد و دودی رابط کاربری
- `docs/` — معماری، دارایی‌ها و تصاویر

## مجوز

این پروژه با مجوز [MIT](LICENSE) منتشر می‌شود. مشارکت‌ها از طریق [CONTRIBUTING.md](CONTRIBUTING.md) و با رعایت [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) پذیرفته می‌شوند؛ گزارش‌های امنیتی را طبق [SECURITY.md](SECURITY.md) خصوصی ارسال کنید.

</div>
