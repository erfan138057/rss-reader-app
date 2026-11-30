# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-11-30

### Added
- In-app update notifications: when a newer GitHub release is published, a dismissible banner shows the new version and links to the release page.
- "Check for updates" action in the More tools menu, with clear up-to-date and failure messages.
- Automatic update checks shortly after launch and every six hours. They can be disabled in Settings, and dismissed versions stay hidden until a newer release appears.
- Regression tests for version comparison, release fetching and the update banner.

### Changed
- The app contacts GitHub's public releases API for the update check. The request carries no account, feed, device or usage information.
- Privacy documentation now describes this single optional outbound request instead of claiming the app never uses the network outside feeds.

## [1.1.1] - 2026-11-30

### Added
- Regression tests for mixed date formats, feed categories, cache bypass, feed markup, image loading, settings presets and worker callbacks.

### Changed
- Explicit and scheduled refreshes bypass the five-minute in-memory feed cache, so new articles appear when a refresh is requested.
- Publication dates are stored as a numeric timestamp (schema v4) for correct newest/oldest ordering across RSS and Atom feeds.
- The Windows release workflow builds on Python 3.12, matching the tested CI configuration.
- Documented the real runtime requirement (Python 3.10+) and the current Signal Midnight interface.

### Fixed
- Redgifs links found inside article text were rewritten to a Vimeo URL and could not be played.
- Feed summaries were injected into the article window as raw HTML, allowing feeds to add markup and load remote images.
- The "Load images" setting was ignored because cards were built before being attached to the window.
- Importing OPML without folders reset every existing feed category to the default.
- Items with a missing title or summary crashed advanced search.
- Article lists sorted by raw date text, so ISO-dated feeds always outranked RFC 822 feeds.
- The advanced filter dialog applied a hidden 2000–today range and hid undated articles.
- Refresh intervals, font sizes or scroll speeds outside the presets left combo boxes empty and failed on save.
- Reader Mode and the DNS scanner raised in their worker thread when closed before the request finished.
- The native video dialog ignored the configured external player path.
- DNS probe sockets leaked whenever a server timed out.
- Repeated DoH activation stacked resolver wrappers.
- The legacy Tkinter window froze while a single feed refreshed.
- PDF bookmark exports were saved as `.html` when the file name had no extension.
- Console logging no longer raises `UnicodeEncodeError` for Persian feed titles on legacy Windows code pages.
- `release-notes.py` no longer crashes on Windows consoles that cannot print emoji.

## [1.1.0] - 2026-11-05

### Added
- Feed health indicators with last status, error details and a one-click retry action.
- Diagnostics panel showing runtime, platform, database, cache and feed health information.
- Bounded on-disk image cache with automatic cleanup to protect disk space.
- Automatic rolling SQLite backups before opening and migrating the database.
- Versioned SQLite schema marker and safer feed URL validation.
- Stronger keyboard focus behavior and clearer tooltips throughout the Qt interface.

### Changed
- Hardened refresh coordination so initial load, manual refresh, timer refresh and feed retry cannot overlap.
- Preserved existing article metadata when a later feed refresh returns incomplete data.
- Added stable identifiers for RSS entries without GUIDs or links.
- Officially documented Windows and Linux support and stabilized the Windows CI build on Python 3.12.
- Updated release documentation and removed outdated Tkinter/VLC build instructions.

### Fixed
- Prevented duplicate articles caused by missing source identifiers.
- Prevented refresh/shutdown races around the shared SQLite connection.
- Prevented invalid URLs from being stored as feeds.

## [1.0.3] - 2026-08-18

### Added
- Keyboard shortcuts for fast reading: `Space` scrolls the current list, `B` toggles the selected article bookmark, and `O` opens its source link.
- Advanced article search with text, date-range, unread-only and bookmarked-only filters.
- Per-feed unread counters in the sidebar, a one-click **Mark all as read** action, and popularity sorting based on click count.
- Right-click card menu for bookmarking, copying a link, opening the source and launching Reader Mode.
- Feed categories with category-aware sidebar grouping and improved default Persian news sources: BBC Persian, IRNA, ISNA, Mehr and Tabnak.
- Reader Mode for extracting a clean, distraction-free article body from the original link.
- Bookmark exports in HTML and PDF formats, plus OPML import/export for transferring feed subscriptions.
- Optional desktop notifications for newly discovered articles, a font-size slider, and configurable auto-scroll.
- Automated tests for categories, unread state, advanced search, popularity sorting, OPML transfer and bookmark HTML export.

### Changed
- Rebuilt the desktop presentation layer on **PySide6 / Qt** with a Signal Modular dashboard: compact navigation rail, visual story cards, a three-column workspace, custom controls and an insight panel.
- Preserved the existing `core.py` RSS, SQLite, DNS, OPML, bookmark, Reader Mode, notification and media logic behind the new Qt interface.
- Switched Windows packaging from the legacy Tkinter entry point to the PySide6 application entry point.
- Moved frozen-build database and settings storage to a durable per-user application-data directory, with one-time migration from legacy side-by-side files.
- Expanded the local SQLite schema with a backward-compatible feed category migration.
- Extended settings persistence for notifications, auto-scroll speed and new sorting choices.
- Updated runtime dependencies for Reader Mode, notifications, PDF export and PySide6.

## [1.0.0] - 2025-01-01

### Added
- **DNS-over-HTTPS**: Full DoH implementation with multiple providers
- **Video Playback**: Support for YouTube, Vimeo, Redgifs, and direct videos
- **Dual UI Styles**: Telegram-style chat and Reddit-style card views
- **Multi-language**: Complete English and Persian (Farsi) translation
- **Smart Caching**: Intelligent feed caching with expiration
- **Internet Monitor**: Real-time network status detection
- **DNS Scanner**: Test and select fastest DNS servers automatically
- **Settings Persistence**: Save user preferences between sessions
- **Comprehensive Testing**: Unit tests for core functionality

### Changed
- Improved error handling throughout the application
- Enhanced video detection algorithms
- Optimized DNS resolution performance
- Better memory management and cleanup
- Refactored code structure for maintainability

### Fixed
- DNS resolution issues in restricted networks
- Video playback reliability with VLC integration
- Image loading and display problems
- Memory leaks in long-running sessions
- UI responsiveness during feed updates

## [0.9.0] - 2024-12-15

### Added
- Basic RSS feed parsing and display
- DNS-over-HTTPS foundation
- Video detection framework
- Persian language support (initial)
- Basic caching system
- Settings management
- Logging system

### Changed
- Initial project structure
- Basic error handling
- UI layout improvements

### Fixed
- Basic bug fixes and stability improvements

## [0.8.0] - 2024-12-01

### Added
- Project initialization
- Core RSS parsing functionality
- Basic Tkinter UI framework
- DNS resolution utilities
- Video link detection

---

## Versioning Scheme

- **MAJOR** version for incompatible API changes
- **MINOR** version for functionality added in a backward compatible manner
- **PATCH** version for backward compatible bug fixes

## Release Types

- **Stable**: Production-ready releases (v1.0.0+)
- **Beta**: Feature-complete but may have minor issues (v0.9.0)
- **Alpha**: Early development releases (v0.8.0)

## Support Policy

- **Current Stable**: Full support, security patches, bug fixes
- **Previous Stable**: Security patches only
- **Beta/Alpha**: Community support, no guarantees

---

*This changelog follows the [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format.*
