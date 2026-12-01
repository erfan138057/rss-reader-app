# RSS Reader Pro v1.2.0 — Update Notifications

RSS Reader Pro v1.2.0 makes new releases visible inside the app. When a newer version is published on GitHub, the running app shows a dismissible banner with a direct link to the release page, so you no longer need to check the repository manually.

![RSS Reader Pro main window](https://raw.githubusercontent.com/erfan138057/rss-reader-app/main/docs/app-screenshot.png)

## What is new

- **In-app update banner:** a newer release is announced at the top of the main window. "View release" opens the GitHub release page in your browser.
- **Manual check:** More tools → "Check for updates" reports either the new version or that you are already up to date.
- **Quiet by design:** the banner is dismissible and a dismissed version stays hidden until an even newer release appears.
- **Configurable:** automatic checks run shortly after launch and every six hours, and can be switched off in Settings.
- **Safe failure:** if GitHub is unreachable, the check fails silently in the background. A manual check explains that it could not connect.

## Privacy

The update check requests `https://api.github.com/repos/erfan138057/rss-reader-app/releases/latest`. That is a public, unauthenticated endpoint. The request contains no account, feed list, device identifier or usage data, and no analytics are collected. Feeds, reading state, bookmarks and backups stay on your device.

## Compatibility

Existing profiles, settings and SQLite databases continue to work without migration. The new settings are added automatically with update checks enabled by default.

## Downloads

- Windows: `RSS-Reader-Pro-v1.2.0.exe`
- Linux: `RSS-Reader-Pro-v1.2.0-linux-x86_64.tar.gz`

See the GitHub release assets for the latest portable builds.
