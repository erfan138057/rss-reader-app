# RSS Reader Pro v1.1.1 — Correctness Update

RSS Reader Pro v1.1.1 is a bug-fix release. It makes refreshes trustworthy, sorts articles by their real publication date and hardens the reader against untrusted feed content. There are no new features and no changes to the local-first privacy model.

## What changed

- **Refreshes always reach the network:** manual and scheduled refreshes no longer return a five-minute-old cached response and report "no new items" when a feed has published something new.
- **Correct chronological order:** publication dates are stored as timestamps, so RSS feeds (RFC 822) and Atom feeds (ISO 8601) now interleave by actual date instead of raw text.
- **Safer article window:** feed summaries are rendered as plain text. A feed can no longer inject markup or load remote tracking images inside the app.
- **Working "Load images" setting:** turning image loading off now really stops card thumbnails from being requested.
- **Categories survive imports:** importing an OPML file without folders keeps each feed's existing category instead of resetting it to the default.
- **Advanced search is resilient:** items with a missing title or summary no longer crash search.
- **Advanced filter is opt-in:** the date range only applies when the new checkbox is enabled, so undated articles stay visible.
- **Settings accept custom values:** refresh intervals, font sizes and scroll speeds outside the presets load and save correctly.
- **Fewer worker-thread errors:** Reader Mode and the DNS scanner no longer raise when their window is closed before the request finishes.
- **Video and player fixes:** Redgifs links found in article text open the correct site, and the in-app player honours a configured external player path.
- **Smaller reliability fixes:** DNS probe sockets are closed on timeout, repeated DoH activation no longer stacks resolver wrappers, the legacy Tkinter window no longer freezes during a refresh, and PDF bookmark exports are saved as PDF when that filter is chosen.

## Compatibility

Existing profiles are migrated automatically from schema v3 to v4. A rolling SQLite backup is created before the migration runs, and existing reading state and bookmarks are preserved.

## Downloads

- Windows: `RSS-Reader-Pro-v1.1.1-windows-x64.exe`
- Linux: `RSS-Reader-Pro-v1.1.1-linux-x86_64.tar.gz`

See the GitHub release assets for the latest portable builds.
