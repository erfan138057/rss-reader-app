# 🎙️ RSS Reader Pro - Professional RSS Management Desktop App

A comprehensive Python desktop application for managing RSS feeds with privacy, feed-health and media features.

![Version](https://img.shields.io/badge/version-1.2.0-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows%2C%20Linux-lightgrey)

![RSS Reader Pro main window](docs/app-screenshot.png)

## ✨ Key Features

- ⚡ **DNS-over-HTTPS** - Bypass internet filters with encrypted DNS and a built-in server scanner
- 🎬 **Video support** - Native Qt playback for direct media; YouTube, Vimeo and Redgifs open in your system player or browser
- 🎨 **Signal Midnight UI** - Story cards, timeline mode and a reading-pulse panel
- 🩺 **Feed health** - Per-feed status, error details and one-click retry
- 🔔 **Update check** - In-app banner when a newer GitHub release is published; can be disabled in Settings
- ⚡ **Smart caching** - In-memory feed cache plus a bounded 64 MB image cache
- 🛡️ **Privacy first** - Local SQLite storage, no telemetry, and no identifiers in the optional update check
- 🔍 **Content detection** - Automatic detection of videos and images in feeds
- 📖 **Reader Mode** - Clean article text extracted from the source page
- ⇄ **OPML & exports** - Import/export feeds and export bookmarks as HTML or PDF

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- No VLC required; Qt handles compatible direct media and the system player handles other providers

### Installation
```bash
# Clone the repository
git clone https://github.com/erfan138057/rss-reader-app.git
cd rss-reader-app

# Install dependencies
pip install -r requirements.txt

# Run the application
python qt_gui.py
```

### Windows EXE
A standalone Windows executable is published with every release:
https://github.com/erfan138057/rss-reader-app/releases/latest

## 🎯 Use Cases

- **Iranian Users**: Bypass internet filters with DNS-over-HTTPS
- **Privacy Enthusiasts**: Local data storage, no telemetry or analytics
- **Video Consumers**: Direct video playback plus one-click access to hosted providers
- **Python Developers**: Clean, modular code for learning and contribution
- **RSS Power Users**: Advanced feed management with modern features

## 📖 Documentation

### Basic Usage
1. Add RSS feeds through the interface
2. Browse articles in the card or timeline view
3. Click a video article to play direct media in-app, or open hosted providers externally
4. Use DNS-over-HTTPS for secure connections in restricted networks

### Video Playback
- Direct media (`.mp4`, `.webm`, `.m3u8`) plays in the built-in Qt player
- YouTube, Vimeo and Redgifs open in the browser or your system player
- An optional custom player path can be configured in Settings

### Privacy Features
- All data stored locally in SQLite
- DNS-over-HTTPS encrypts DNS queries
- No telemetry or analytics; the only request besides your feeds is the optional GitHub release check

## 🧪 Running the Tests

```bash
python -m unittest -q test_core.py
QT_QPA_PLATFORM=offscreen python -m unittest -q test_qt_gui.py
```

## 🛠️ Technical Details

### Built With
- **Python 3.10+** - Core programming language
- **PySide6 / Qt** - Modern desktop GUI framework with a custom Signal Midnight design system
- **Qt Multimedia / system handler** - Direct media plays in-app; other providers use the user's own default application
- **SQLite** - Local data storage
- **httpx** - HTTP client with DoH support
- **feedparser** - RSS/Atom parsing

### Architecture
- Modular design (core, qt_gui, legacy gui compatibility layer, config separated)
- Worker threads keep the UI responsive during refresh, Reader Mode and DNS scans
- Versioned SQLite schema with automatic backups and in-place migrations
- Comprehensive error handling and feed health reporting

## 🤝 Contributing

We love contributions! Here's how you can help:

1. **Report Bugs**: Open an issue with detailed description
2. **Suggest Features**: Share your ideas in Discussions
3. **Submit Code**: Send pull requests for improvements
4. **Improve Docs**: Help us make documentation better

### Development Setup
```bash
# Fork and clone the repository
# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install development dependencies
pip install -r requirements.txt

# Run tests
python -m unittest -q test_core.py
```

## ❓ Frequently Asked Questions

**Q: Why DNS-over-HTTPS?**
A: To bypass internet filters and provide secure DNS resolution in restricted networks.

**Q: Does it work in Iran?**
A: Yes! The DNS-over-HTTPS feature helps bypass filters, and all operations are local.

**Q: Are my feeds private?**
A: Absolutely. All data is stored locally on your machine, no external servers involved.

**Q: Can I add my own video platforms?**
A: Yes! The video detection system is modular and easily extendable.

## 📊 Project Stats

![GitHub stars](https://img.shields.io/github/stars/erfan138057/rss-reader-app?style=social)
![Git forks](https://img.shields.io/github/forks/erfan138057/rss-reader-app?style=social)
![GitHub issues](https://img.shields.io/github/issues/erfan138057/rss-reader-app)

## 👥 Community

- **GitHub Issues**: Bug reports and feature requests
- **Discussions**: Ideas and questions

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- The Qt and PySide6 teams for the desktop framework
- The Python community for the tools and libraries used here
- Open-source contributors who make projects like this possible

---

⭐ **If you find this project useful, please give it a star on GitHub!** ⭐
