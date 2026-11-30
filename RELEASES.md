# RSS Reader - Release Notes

## 📦 Version 1.2.0 - Update Notifications
**Release Date:** November 30, 2026
**Status:** Stable
**Download:** [RSS Reader Pro v1.2.0](https://github.com/erfan138057/rss-reader-app/releases/tag/v1.2.0)

### ✨ New
- In-app update banner when a newer GitHub release is published, with a direct link to the release page
- "Check for updates" action in the More tools menu, including an explicit up-to-date message
- Automatic checks shortly after launch and every six hours; can be disabled in Settings
- Dismissed releases stay hidden until a newer version appears

### 🔒 Privacy
- The update check contacts GitHub's public releases API only
- No account, feed list, device or usage information is sent
- All feeds, reading state, bookmarks and backups remain local

Existing databases and settings continue to work unchanged.

---

## 📦 Version 1.1.1 - Correctness Update
**Release Date:** November 30, 2026
**Status:** Stable
**Download:** [RSS Reader Pro v1.1.1](https://github.com/erfan138057/rss-reader-app/releases/tag/v1.1.1)

### 🐛 Reliability and Correctness
- Refreshes always hit the network, so new articles are no longer hidden by the in-memory cache
- Publication dates are stored as timestamps for correct newest/oldest ordering across RSS and Atom
- Feed summaries are rendered as plain text instead of raw HTML
- The "Load images" setting is honoured by article cards
- Importing OPML without folders preserves existing feed categories
- Advanced search tolerates items with a missing title or summary
- The advanced filter only applies a date range when explicitly enabled
- Settings accept refresh intervals, font sizes and scroll speeds outside the presets
- Reader Mode and the DNS scanner no longer raise when closed mid-request
- Redgifs links in article text open the correct site; the in-app player honours the configured player path
- DNS probe sockets are closed on timeout and repeated DoH activation no longer stacks resolvers
- The legacy Tkinter window no longer blocks while a feed refreshes
- PDF bookmark exports are written as PDF when that filter is selected

Existing databases migrate automatically from schema v3 to v4 with a rolling backup.

This release remains local-first: no mandatory account, cloud synchronization, advertising or telemetry.

---

## 📦 Version 1.1.0 - User Experience Update
**Release Date:** November 5, 2026
**Status:** Stable
**Download:** [RSS Reader Pro v1.1.0](https://github.com/erfan138057/rss-reader-app/releases/tag/v1.1.0)

### ✨ User Experience Improvements
- Feed health indicators with last status and clear error details
- One-click retry for failed feeds
- Diagnostics panel for platform, database, cache and feed health
- Automatic rolling SQLite backups and versioned schema migration
- Bounded image cache with automatic cleanup
- Safer refresh coordination, feed URL validation and stronger keyboard focus
- Official Windows and Linux portable builds

This release remains local-first: no mandatory account, cloud synchronization, advertising or telemetry.

---

## 📦 Version 1.0.0 - Initial Release
**Release Date:** January 2025
**Status:** Stable
**Download:** [rss-reader-v1.0.0.exe](https://github.com/erfan138057/rss-reader-app/releases/tag/v1.0.0)

### ✨ New Features
- **DNS-over-HTTPS (DoH) Support**: Bypass censorship with built-in DNS scanner
- **Video Playback**: Full support for YouTube, Vimeo, Redgifs, and direct video links
- **Multiple Views**: story card grid and timeline view
- **Multi-language**: English and Persian (Farsi) support
- **Smart Caching**: Reduce bandwidth usage with intelligent feed caching
- **Internet Monitoring**: Real-time network status monitoring

### 🎯 Key Features
- **DNS Scanner**: Test and select fastest DNS servers
- **Video Detection**: Auto-detect video platforms from links
- **Image Support**: Display images from feeds
- **Customizable**: Font sizes and display options
- **Persistent Settings**: Save preferences between sessions

### 🛠️ Technical Details
- **Platform**: Windows and Linux (PySide6/Qt-based)
- **Dependencies**: httpx, feedparser, Pillow, PySide6
- **Database**: SQLite for feed storage
- **Cache**: In-memory caching with expiration

### 🐛 Bug Fixes
- Fixed DNS resolution issues
- Improved video playback reliability
- Enhanced error handling
- Better memory management

---

## 📦 Version 0.9.0 - Beta Release
**Release Date:** December 2024
**Status:** Beta

### 🔧 Initial Implementation
- Basic RSS feed parsing and display
- DNS-over-HTTPS foundation
- Video detection framework
- Persian language support
- Basic caching system

### 📋 Tested Features
- ✅ YouTube video detection and playback
- ✅ Redgifs support
- ✅ DNS server scanning
- ✅ Persian/English language switching
- ✅ Card and timeline view styles
- ✅ Image display from feeds

---

## 🚀 Future Roadmap

### Version 1.2.0 (planned)
- [ ] Saved smart views and advanced feed rules
- [ ] System tray integration
- [ ] More export and customization options

### Version 1.3.0 (planned)
- [ ] Mobile companion app
- [ ] Optional self-hosted sync between devices
- [ ] Advanced filtering rules
- [ ] Plugin system for extensions

### Version 2.0.0 (planned)
- [ ] Cross-platform support (Linux, macOS)
- [ ] Web dashboard
- [ ] API for developers
- [ ] Advanced analytics

---

## 📊 System Requirements

### Minimum
- **OS**: Windows 10 or later
- **RAM**: 2GB
- **Storage**: 50MB free space
- **Internet**: Broadband connection

### Recommended
- **OS**: Windows 11
- **RAM**: 4GB+
- **Storage**: 100MB free space

---

## 🔧 Installation

### Windows Executable
1. Download the `.exe` file from Releases
2. Double-click to run (no installation required)
3. Add your RSS feeds in the application

### From Source
```bash
# Clone the repository
git clone https://github.com/erfan138057/rss-reader-app.git
cd rss-reader-app

# Install dependencies
pip install -r requirements.txt

# Run the application
python qt_gui.py
```

---

## 📝 Changelog

### v1.0.0
- Initial stable release
- Complete Persian translation
- All core features implemented
- Comprehensive test suite
- Windows executable build

### v0.9.0
- Beta release with core functionality
- Basic testing framework
- Initial Persian support
- DNS scanner implementation

---

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

## 📄 License

MIT License - See [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Issues**: [GitHub Issues](https://github.com/erfan138057/rss-reader-app/issues)
- **Documentation**: [README.md](README.md)
- **Email**: your-email@example.com

---

*Last Updated: November 2026*
