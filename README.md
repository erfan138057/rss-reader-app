<meta name="google-site-verification" content="jUdMhILMMS6nFdTtg00tQIXkAzidBCkM-dcPaSA-ZRo" />

<p align="center">
  <img src="https://img.shields.io/badge/version-1.2.0-blue?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/python-3.10+-green?style=for-the-badge" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-orange?style=for-the-badge" alt="License">
  <img src="https://img.shields.io/github/stars/erfan138057/rss-reader-app?style=for-the-badge" alt="Stars">
  <img src="https://img.shields.io/github/downloads/erfan138057/rss-reader-app/total?style=for-the-badge" alt="Downloads">
</p>

---

<!-- ENGLISH VERSION -->

# 📡 RSS Reader Pro

**Professional RSS Desktop App with DNS-over-HTTPS censorship bypass**

> **v1.2.0 is here:** RSS Reader Pro now tells you inside the app when a newer release is published. A dismissible banner links straight to the release, and the check can be turned off in Settings.

<p align="center">
  <a href="https://github.com/erfan138057/rss-reader-app/releases/latest">
    <img src="https://img.shields.io/badge/📥_Download_Latest-0078D4?style=for-the-badge&logo=windows" alt="Download">
  </a>
  <a href="https://daramet.com/erfan138057">
    <img src="https://img.shields.io/badge/💛_Support_Project-F5A623?style=for-the-badge" alt="Donate">
  </a>
  <a href="https://github.com/erfan138057/rss-reader-app/discussions">
    <img src="https://img.shields.io/badge/💬_Discussions-2CA5E0?style=for-the-badge&logo=github" alt="Discussions">
  </a>
  <a href="https://github.com/erfan138057/rss-reader-app/issues">
    <img src="https://img.shields.io/badge/🐛_Issues-red?style=for-the-badge&logo=github" alt="Issues">
  </a>
</p>

<p align="center">
  <img src="docs/app-screenshot.png" alt="RSS Reader Pro main window with the Signal Midnight interface, categorized feeds, story cards and reading-pulse panel" width="100%">
</p>

<p align="center"><em>The Signal Midnight dashboard: categorized feeds, visual story cards and the reading-pulse panel.</em></p>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔐 DNS-over-HTTPS | Bypass internet filters with DoH and a built-in server scanner |
| 🔖 Bookmarks | Save articles with one click and export them as HTML or PDF |
| 🎬 Video | Native Qt playback for direct media; other providers open in your system player or browser |
| 🎨 Signal Midnight UI | Curated dark interface with story cards, timeline mode and a reading-pulse panel |
| 🩺 Feed health | Per-feed status, error details and one-click retry |
| 🔔 Update check | In-app banner when a newer GitHub release is available; on by default and can be disabled |
| ⚡ Smart Cache | In-memory feed cache plus a 64 MB bounded image cache |
| 🛡️ Privacy First | Local-first: feeds and reading data stay on your device; the only outside request is an optional GitHub release check |
| 🔍 Auto Detection | Automatic video & image extraction |
| 🗂️ Feed Manager | Add, remove, pin and categorize feeds |
| 📋 Diagnostics | Built-in app log and a diagnostics panel for feed and cache state |
| ⌨️ Keyboard shortcuts | `Space` scrolls, `B` bookmarks and `O` opens the active article; ignored while typing |
| 🔎 Advanced search | Filter by text, date range, unread state and bookmarks |
| 🗂️ Feed categories | Group feeds such as News, Tech and Sports; see unread counts per feed |
| 📖 Reader Mode | Clean, distraction-free article text from the source page |
| ⇄ OPML & exports | Import/export feeds via OPML and export bookmarks as HTML or PDF |
| 🔔 Reading controls | Optional new-item notifications, font-size control and auto-scroll |
| 💾 Automatic backups | Rolling SQLite backups taken before each migration |

---

## 🚀 Quick Start

### Download (Windows — No Install Needed)

[![Download EXE](https://img.shields.io/badge/📥_Download_Windows_EXE-0078D4?style=for-the-badge&logo=windows)](https://github.com/erfan138057/rss-reader-app/releases/latest)

The Windows executable is built with the official RSS Reader Pro icon. The release workflow can additionally apply Microsoft Artifact Signing after the project owner configures its Azure identity. See [the SmartScreen signing guide](docs/SMARTSCREEN.md) for the required one-time setup and the limits of reputation-based warnings.

### Download (Linux x86_64 — Portable)

Download `RSS-Reader-Pro-v*-linux-x86_64.tar.gz` from [Releases](https://github.com/erfan138057/rss-reader-app/releases/latest), then extract and launch it:

```bash
tar -xzf RSS-Reader-Pro-v*-linux-x86_64.tar.gz
cd RSS-Reader-Pro-v*-linux-x86_64
./RSS-Reader-Pro
```

### Run from Source

```bash
git clone https://github.com/erfan138057/rss-reader-app.git
cd rss-reader-app
pip install -r requirements.txt
python qt_gui.py
```

**Requirements:** Python 3.10+ · PySide6 6.11 · no VLC or other external media player needed

### Run the Tests

```bash
python -m unittest -q test_core.py
QT_QPA_PLATFORM=offscreen python -m unittest -q test_qt_gui.py
```

On Windows PowerShell, set the Qt platform before the second command:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest -q test_qt_gui.py
```

---

## 🎯 Perfect For

- 🇮🇷 **Iranian users** — bypass DNS filtering out of the box
- 🔒 **Privacy enthusiasts** — local-first data and zero telemetry
- 📰 **News readers** — modern Signal Midnight dashboard with visual story cards and a focused reading workspace
- 🎬 **Video consumers** — direct media plays in-app, other providers open with one click
- 🐍 **Python developers** — clean modular codebase

---

## 🛠️ Built With

- **Python 3.10+** — core language
- **PySide6 / Qt** — modern desktop GUI framework with custom cards, responsive layouts and a native Windows rendering pipeline
- **SQLite** — local data storage
- **httpx** — HTTP client with DoH support
- **feedparser** — RSS/Atom parsing
- **Pillow** — image processing
- **System default media handler** — opens videos with the player chosen by each user; VLC is not required; compatible direct media uses Qt Multimedia

---

## 💛 Support

If RSS Reader Pro saved you time or helped you access free information, consider supporting the project:

[![Support on Daramet](https://img.shields.io/badge/💛_Support_on_Daramet-F5A623?style=for-the-badge)](https://daramet.com/erfan138057)


**TON / Tonkeeper:** `UQDxij8m9bvUyGqEwEUfY5afFi16rqdQo7fnsuKO0trJjBrS`

---

## 🤝 Contributing

- 🐛 **Report bugs** — open an Issue
- 💡 **Suggest features** — post in Discussions
- 🔧 **Submit code** — send a Pull Request
- 📖 **Improve docs** — every contribution helps

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

### ⭐ Star this project if you find it useful! ⭐

</div>

---

<!-- PERSIAN VERSION -->

<p align="center">
  <img src="https://img.shields.io/badge/🇮🇷_نسخه_فارسی-006A4E?style=for-the-badge" alt="Persian">
</p>

<div dir="rtl" align="right">

# 📡 آر‌اس‌اس‌خوان حرفه‌ای

**اپلیکیشن دسکتاپ مدیریت فید RSS با دور زدن فیلترینگ**

> **نسخهٔ ۱.۲.۰ منتشر شد:** از این پس وقتی نسخهٔ تازه‌ای منتشر شود، در خود برنامه خبردار می‌شوید. یک بنر قابل‌بستن شما را به صفحهٔ انتشار نسخه می‌برد و این بررسی از تنظیمات قابل خاموش‌کردن است.

<p align="center">
  <a href="https://github.com/erfan138057/rss-reader-app/releases/latest">
    <img src="https://img.shields.io/badge/📥_دانلود_آخرین_نسخه-0078D4?style=for-the-badge&logo=windows" alt="دانلود">
  </a>
  <a href="https://daramet.com/erfan138057">
    <img src="https://img.shields.io/badge/💛_حمایت_از_پروژه-F5A623?style=for-the-badge" alt="دونیت">
  </a>
  <a href="https://github.com/erfan138057/rss-reader-app/discussions">
    <img src="https://img.shields.io/badge/💬_گفتگو-2CA5E0?style=for-the-badge&logo=github" alt="گفتگو">
  </a>
  <a href="https://github.com/erfan138057/rss-reader-app/issues">
    <img src="https://img.shields.io/badge/🐛_گزارش_باگ-red?style=for-the-badge&logo=github" alt="باگ">
  </a>
</p>

<p align="center">
  <img src="docs/app-screenshot.png" alt="پنجرهٔ اصلی آر‌اس‌اس‌خوان حرفه‌ای با رابط Signal Midnight" width="100%">
</p>

<p align="center"><em>داشبورد Signal Midnight: فیدهای دسته‌بندی‌شده، کارت‌های خبری و پنل نبض مطالعه.</em></p>

---

## ✨ ویژگی‌ها

| ویژگی | توضیح |
|-------|-------|
| 🔐 DNS-over-HTTPS | دور زدن فیلترینگ اینترنت |
| 🔖 نشان‌گذاری | ذخیره مقالات با یک کلیک |
| 🎬 پخش ویدیو | پخش داخلی رسانهٔ مستقیم با Qt؛ سایر سرویس‌دهنده‌ها با پلیر سیستم یا مرورگر باز می‌شوند |
| 🎨 رابط Signal Midnight | کارت‌های خبری، نمای خط زمانی و پنل نبض مطالعه |
| 🩺 سلامت فید | وضعیت هر فید، جزئیات خطا و تلاش مجدد یک‌کلیکی |
| 🔔 بررسی به‌روزرسانی | نمایش بنر در برنامه هنگام انتشار نسخهٔ تازه؛ به‌صورت پیش‌فرض روشن و قابل خاموش‌کردن |
| ⚡ کش هوشمند | سرعت بالا با ذخیره محلی |
| 🛡️ حریم خصوصی | داده‌ها روی دستگاه شما می‌مانند؛ تنها درخواست بیرونی، بررسی اختیاری نسخه در GitHub است |
| 🔍 تشخیص خودکار | استخراج خودکار ویدیو و تصویر |
| 🗂️ مدیریت فید | افزودن، حذف، پین کردن فیدها |
| 📋 لاگ برنامه | مشاهده لاگ و خطاها |
| ⌨️ میانبرهای صفحه‌کلید | `Space` برای پیمایش، `B` برای نشان‌گذاری و `O` برای بازکردن خبر فعال؛ هنگام تایپ در جستجو غیرفعال هستند |
| 🔎 جست‌وجوی پیشرفته | فیلتر متن، بازهٔ تاریخ، فقط نخوانده و فقط نشان‌گذاری‌شده |
| 🗂️ دسته‌بندی فید | گروه‌بندی فیدها مانند اخبار، فناوری و ورزش؛ همراه با شمارندهٔ نخوانده |
| 📖 حالت مطالعه | نمایش متن تمیز و بدون اجزای مزاحم از صفحهٔ اصلی خبر |
| ⇄ OPML و خروجی | ورود/خروج فیدها با OPML و خروجی HTML یا PDF از نشان‌گذاری‌ها |
| 🔔 کنترل خواندن | اعلان خبرهای تازه، تنظیم اندازهٔ فونت و پیمایش خودکار |
| 💾 پشتیبان خودکار | پشتیبان‌های چرخشی SQLite پیش از هر مهاجرت پایگاه داده |

---

## 🚀 شروع سریع

### دانلود (ویندوز — بدون نصب)

[![دانلود EXE](https://img.shields.io/badge/📥_دانلود_ویندوز-0078D4?style=for-the-badge&logo=windows)](https://github.com/erfan138057/rss-reader-app/releases/latest)

فایل ویندوزی با آیکون رسمی RSS Reader Pro ساخته می‌شود. workflow انتشار برای امضای رسمی **Microsoft Artifact Signing** نیز آماده است؛ فعال‌سازی آن به تکمیل هویت Azure مالک پروژه نیاز دارد. راهنمای کامل و محدودیت‌های هشدار مبتنی بر شهرت در [راهنمای SmartScreen](docs/SMARTSCREEN.md) آمده است.

### دانلود (لینوکس x86_64 — قابل‌حمل)

فایل `RSS-Reader-Pro-v*-linux-x86_64.tar.gz` را از [Releases](https://github.com/erfan138057/rss-reader-app/releases/latest) دریافت کنید، سپس آن را استخراج و اجرا کنید:

```bash
tar -xzf RSS-Reader-Pro-v*-linux-x86_64.tar.gz
cd RSS-Reader-Pro-v*-linux-x86_64
./RSS-Reader-Pro
```

### اجرا از سورس

```bash
git clone https://github.com/erfan138057/rss-reader-app.git
cd rss-reader-app
pip install -r requirements.txt
python qt_gui.py
```

**پیش‌نیازها:** Python 3.10+ · PySide6 6.11 · بدون نیاز به VLC یا پلیر خارجی

---

## 💛 حمایت از پروژه

اگه این برنامه برات مفید بوده، میتونی از توسعه‌اش حمایت کنی:

[![حمایت در دارامت](https://img.shields.io/badge/💛_حمایت_در_دارامت-F5A623?style=for-the-badge)](https://daramet.com/erfan138057)


**TON / Tonkeeper:** `UQDxij8m9bvUyGqEwEUfY5afFi16rqdQo7fnsuKO0trJjBrS`

---

## 🤝 مشارکت

- 🐛 **گزارش باگ** — یک Issue باز کنید
- 💡 **پیشنهاد فیچر** — در Discussions بنویسید
- 🔧 **ارسال کد** — Pull Request بفرستید
- 📖 **بهبود مستندات** — هر کمکی ارزشمنده

---

## 📜 مجوز

مجوز MIT — برای جزئیات فایل [LICENSE](LICENSE) را ببینید.

---

<div align="center">

### ⭐ اگر این پروژه مفید بود، ستاره بدید! ⭐

</div>

</div>
