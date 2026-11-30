"""
core.py - RSS Reader engine
DNS scanner + DoH + feed fetch + images + video detection + SQLite + internet monitor + log
"""
import httpx
import feedparser
import ipaddress
import os
import re
import socket
import sqlite3
import time
import html
import re
import hashlib
import threading
import logging
import sys
import shutil
from urllib.parse import urlparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    from bs4 import BeautifulSoup
    BS4_OK = True
except ImportError:
    BS4_OK = False

try:
    from plyer import notification
    NOTIFICATIONS_OK = True
except ImportError:
    NOTIFICATIONS_OK = False

import config
from version import __version__ as APP_VERSION

# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------
class _ConsoleHandler(logging.StreamHandler):
    """Console handler that survives code pages without Persian glyphs.

    A Windows console running cp1252 raises UnicodeEncodeError for feed titles
    and categories such as "اخبار"; the default StreamHandler then prints a
    full logging traceback for every single line instead of the message.
    """

    def emit(self, record):
        try:
            message = self.format(record) + self.terminator
        except Exception:
            self.handleError(record)
            return
        stream = self.stream
        encoding = getattr(stream, "encoding", None) or "utf-8"
        try:
            stream.write(message)
        except UnicodeEncodeError:
            stream.write(message.encode(encoding, "replace").decode(encoding, "replace"))
        except Exception:
            self.handleError(record)
            return
        try:
            self.flush()
        except Exception:
            pass


class AppLogger:
    def __init__(self, max_lines=500):
        self._lines = []
        self._max = max_lines
        self._lock = threading.Lock()
        self._callbacks = []
        self.logger = logging.getLogger("RSSReader")
        self.logger.setLevel(logging.DEBUG)
        # Keep the application logger out of the root handlers, otherwise every
        # message is printed twice once another library configures logging.
        self.logger.propagate = False
        h = _ConsoleHandler(sys.stdout)
        h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S"))
        self.logger.addHandler(h)

    def _write(self, level, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {level}  {msg}"
        with self._lock:
            self._lines.append(line)
            if len(self._lines) > self._max:
                self._lines = self._lines[-self._max:]
        for cb in list(self._callbacks):
            try: cb(line)
            except: pass

    def add_callback(self, cb):    self._callbacks.append(cb)
    def remove_callback(self, cb): self._callbacks = [c for c in self._callbacks if c is not cb]
    def get_lines(self):
        with self._lock: return list(self._lines)
    def info(self, m):    self.logger.info(m);    self._write("INFO ", m)
    def warning(self, m): self.logger.warning(m); self._write("WARN ", m)
    def error(self, m):   self.logger.error(m);   self._write("ERROR", m)
    def debug(self, m):   self.logger.debug(m);   self._write("DEBUG", m)

LOG = AppLogger()

# ---------------------------------------------------------------------------
# DoH resolver
# ---------------------------------------------------------------------------
def _is_ip(h):
    """Return True only for a well-formed IP address literal.

    ``socket.inet_aton`` also accepts shorthand such as ``1.1`` or ``10`` and
    would therefore classify ordinary hostnames as addresses.
    """
    try:
        ipaddress.ip_address((h or "").strip())
        return True
    except ValueError:
        return False

def doh_resolve(host, doh_ip, doh_host, timeout=3, verify=True):
    """Resolve host using DNS-over-HTTPS with proper error handling."""
    if _is_ip(host):
        return host
    
    try:
        url = f"https://{doh_ip}/dns-query"
        r = httpx.get(url, params={"name": host, "type": "A"},
                       headers={"Accept": "application/dns-json", "Host": doh_host},
                       timeout=timeout, verify=verify)
        
        if r.status_code == 200:
            for ans in r.json().get("Answer", []):
                if ans.get("type") == 1:
                    return ans["data"]
        
        # Fallback to non-verified request if first attempt failed
        if verify:
            return doh_resolve(host, doh_ip, doh_host, timeout, verify=False)
            
    except Exception as e:
        LOG.debug(f"DoH resolution failed for {host}@{doh_ip}: {e}")
        if verify:
            return doh_resolve(host, doh_ip, doh_host, timeout, verify=False)
    
    return None

_doh_lock = threading.Lock()
_doh_state = {"ip": None, "host": None}

def install_doh_resolver(doh_ip, doh_host):
    """Route socket lookups through DoH.

    Calling this more than once (for example after scanning for a new server)
    only updates the active server. Wrapping ``getaddrinfo`` repeatedly would
    stack resolvers and turn a single lookup into several DoH round-trips.
    """
    with _doh_lock:
        _doh_state["ip"] = doh_ip
        _doh_state["host"] = doh_host
        if not getattr(socket.getaddrinfo, "_rssreader_doh", False):
            original = socket.getaddrinfo

            def patched(host, *a, **kw):
                if _is_ip(host):
                    return original(host, *a, **kw)
                ip = doh_resolve(host, _doh_state["ip"], _doh_state["host"])
                return original(ip if ip else host, *a, **kw)

            patched._rssreader_doh = True
            socket.getaddrinfo = patched
    LOG.info(f"DoH active: {doh_host} ({doh_ip})")

# ---------------------------------------------------------------------------
# DNS Scanner (DoH)
# ---------------------------------------------------------------------------
_BLOCKED_IPS = {"10.10.34.34","10.10.34.35","10.10.34.36",
                 "178.22.122.100","185.55.226.26","185.55.225.25"}

def _is_blocked_ip(ip): return ip in _BLOCKED_IPS

class DNSScanner:
    TEST_DOMAIN = "www.google.com"

    def scan_server(self, server, filter_sites):
        result = {**server, "working": False, "latency_ms": None, "filters": {}}
        t0 = time.monotonic()
        ip = doh_resolve(self.TEST_DOMAIN, server["ip"], server["host"], timeout=4)
        if ip is None:
            LOG.warning(f"DNS {server['name']} no response")
            return result
        result["working"] = True
        result["latency_ms"] = round((time.monotonic() - t0) * 1000)
        LOG.info(f"DNS {server['name']} → {result['latency_ms']}ms")
        for site in filter_sites:
            try:
                res = doh_resolve(site, server["ip"], server["host"], timeout=3)
                result["filters"][site] = _is_blocked_ip(res) if res else None
            except: result["filters"][site] = None
        return result

    def scan_all(self, servers, filter_sites, progress_cb=None):
        results = [None] * len(servers)
        threads = []
        def worker(i, srv):
            r = self.scan_server(srv, filter_sites)
            results[i] = r
            if progress_cb: progress_cb(r)
        for i, srv in enumerate(servers):
            t = threading.Thread(target=worker, args=(i, srv), daemon=True)
            threads.append(t); t.start()
        for t in threads: t.join()
        return [r for r in results if r]

    def best_server(self, results):
        working = [r for r in results if r["working"]]
        if not working: return None
        return min(working, key=lambda r: (
            -sum(1 for v in r["filters"].values() if v is False),
            r["latency_ms"] or 9999))

# ---------------------------------------------------------------------------
# Plain DNS Scanner (port 53) — for when internet is cut
# ---------------------------------------------------------------------------
class PlainDNSScanner:
    TEST_DOMAIN = "google.com"

    def scan_ip(self, ip: str, timeout=3) -> dict:
        result = {"ip": ip, "working": False, "latency_ms": None}
        sock = None
        try:
            t0 = time.monotonic()
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(timeout)
            # minimal DNS query for google.com A record
            query = (b"\xaa\xbb\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
                     b"\x06google\x03com\x00\x00\x01\x00\x01")
            sock.sendto(query, (ip, 53))
            data, _ = sock.recvfrom(512)
            if len(data) > 12:
                result["working"] = True
                result["latency_ms"] = round((time.monotonic() - t0) * 1000)
        except Exception:
            pass
        finally:
            # A timed-out or unreachable server previously leaked one socket per
            # probe; scanning 100 addresses could exhaust the descriptor limit.
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        return result

    def scan_list(self, ips: list, progress_cb=None, max_workers=100) -> list:
        results = []
        lock = threading.Lock()
        sem = threading.Semaphore(max_workers)

        def worker(ip):
            with sem:
                r = self.scan_ip(ip)
                with lock:
                    results.append(r)
                if progress_cb: progress_cb(r)

        threads = [threading.Thread(target=worker, args=(ip,), daemon=True) for ip in ips]
        for t in threads: t.start()
        for t in threads: t.join()
        return sorted(results, key=lambda r: r["latency_ms"] or 9999)

# ---------------------------------------------------------------------------
# Internet Monitor
# ---------------------------------------------------------------------------
class InternetMonitor:
    PING_HOSTS = [("1.1.1.1", 443), ("8.8.8.8", 443), ("9.9.9.9", 443)]

    def __init__(self, interval=60, on_update=None):
        self.interval = interval
        self.on_update = on_update
        self._running = False
        self._last = {"percent": None, "label": "Checking...", "color": "gray"}

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self): self._running = False

    def _loop(self):
        while self._running:
            r = self._check()
            self._last = r
            if self.on_update: self.on_update(r)
            time.sleep(self.interval)

    def _check(self):
        ok, latencies = 0, []
        for host, port in self.PING_HOSTS:
            try:
                t0 = time.monotonic()
                s = socket.create_connection((host, port), timeout=4)
                s.close()
                latencies.append((time.monotonic() - t0) * 1000)
                ok += 1
            except: pass
        pct = round((ok / len(self.PING_HOSTS)) * 100)
        ms  = round(sum(latencies)/len(latencies)) if latencies else None
        if pct >= 80:
            label, color = (f"Good ({ms}ms)" if ms is not None else "Good"), "#43A047"
        elif pct >= 40:
            label, color = f"Fair ({pct}%)", "#FB8C00"
        else:
            label, color = f"Poor ({pct}%)", "#E53935"
        LOG.info(f"Internet status: {pct}% — {label}")
        return {"percent": pct, "label": label, "color": color, "latency_ms": ms}

    @property
    def last(self): return self._last

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
def _parse_timestamp(value):
    """Convert RFC 822 or ISO 8601 text into a UTC epoch second, or None."""
    text = (value or "").strip()
    if not text:
        return None
    moment = None
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError, OverflowError):
        moment = None
    if moment is None:
        try:
            moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    try:
        return int(moment.timestamp())
    except (OverflowError, OSError, ValueError):
        return None


class Store:
    SCHEMA_VERSION = 4

    def __init__(self, db_file="rss_reader.db"):
        self.db_file = db_file
        self._backup_database()
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self._lock = threading.Lock()
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS items (
                id          TEXT PRIMARY KEY,
                feed        TEXT,
                title       TEXT,
                link        TEXT,
                published   TEXT,
                published_ts INTEGER,
                summary     TEXT,
                image_url   TEXT,
                video_url   TEXT,
                video_type  TEXT,
                seen        INTEGER DEFAULT 0,
                click_count INTEGER DEFAULT 0,
                bookmarked  INTEGER DEFAULT 0,
                bookmarked_at TEXT
            );
            CREATE TABLE IF NOT EXISTS feeds (
                url      TEXT PRIMARY KEY,
                title    TEXT,
                category TEXT DEFAULT 'عمومی',
                pinned   INTEGER DEFAULT 0,
                added_at TEXT,
                last_status TEXT DEFAULT 'never',
                last_error TEXT DEFAULT '',
                last_fetched TEXT
            );
        """)
        # migrate existing DB — add columns if missing
        for col, definition in [
            ("bookmarked",    "INTEGER DEFAULT 0"),
            ("bookmarked_at", "TEXT"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE items ADD COLUMN {col} {definition}")
                self.conn.commit()
            except sqlite3.OperationalError:
                pass
        migrations = [
            ("category", "TEXT DEFAULT 'عمومی'"),
            ("last_status", "TEXT DEFAULT 'never'"),
            ("last_error", "TEXT DEFAULT ''"),
            ("last_fetched", "TEXT"),
        ]
        for col, definition in migrations:
            try:
                self.conn.execute(f"ALTER TABLE feeds ADD COLUMN {col} {definition}")
                self.conn.commit()
            except sqlite3.OperationalError:
                pass
        try:
            self.conn.execute("ALTER TABLE items ADD COLUMN published_ts INTEGER")
            self.conn.commit()
        except sqlite3.OperationalError:
            pass
        self._backfill_published_timestamps()
        self.conn.execute(f"PRAGMA user_version = {self.SCHEMA_VERSION}")
        self.conn.commit()
        LOG.info(f"DB opened: {db_file}")

    def _backfill_published_timestamps(self):
        """Normalize stored publication dates so sorting works across formats.

        Feeds publish RFC 822 and ISO 8601 dates. Comparing those strings
        directly always put ISO rows first regardless of the real date, so the
        numeric timestamp is derived once for databases created before v1.1.1.
        """
        with self._lock:
            rows = self.conn.execute(
                "SELECT id, published FROM items "
                "WHERE published_ts IS NULL AND published IS NOT NULL AND published<>''"
            ).fetchall()
            for item_id, published in rows:
                timestamp = _parse_timestamp(published)
                if timestamp is not None:
                    self.conn.execute(
                        "UPDATE items SET published_ts=? WHERE id=?", (timestamp, item_id))
            if rows:
                self.conn.commit()
                LOG.info(f"Normalized publication dates for {len(rows)} stored items")

    def _backup_database(self):
        """Keep a small rolling backup before opening/migrating a database."""
        source = Path(self.db_file)
        if not source.exists() or source.stat().st_size == 0:
            return
        backup_dir = source.parent / "backups"
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copy2(source, backup_dir / f"rss_reader-{stamp}.db")
            backups = sorted(backup_dir.glob("rss_reader-*.db"), key=lambda item: item.stat().st_mtime)
            for old in backups[:-3]:
                old.unlink(missing_ok=True)
        except OSError as exc:
            LOG.warning(f"Database backup skipped: {exc}")

    def close(self):
        """Close the SQLite connection safely and idempotently."""
        with self._lock:
            if self.conn is not None:
                self.conn.close()
                self.conn = None

    @staticmethod
    def _item_key(feed_url: str, source_id: str) -> str:
        """Make a feed-scoped database key from an RSS source identifier.

        Feed publishers commonly reuse simple IDs such as ``article-1``.  The
        database key must therefore include the feed identity, otherwise a newer
        item from one feed silently overwrites an unrelated item in another.
        """
        digest = hashlib.sha256(feed_url.encode("utf-8")).hexdigest()[:16]
        return f"{digest}:{source_id}"

    def upsert(self, item: dict, feed_url: str) -> bool:
        """Insert or refresh an item and return whether it is newly discovered."""
        source_id = str(item.get("id") or item.get("link") or item.get("title") or "").strip()
        if not source_id:
            fallback = "|".join(str(item.get(field) or "") for field in ("title", "published", "summary"))
            source_id = hashlib.sha256(fallback.encode("utf-8")).hexdigest()
        item_id = self._item_key(feed_url, source_id)
        values = {
            "id": item_id,
            "feed": feed_url,
            "title": item.get("title") or "",
            "link": item.get("link") or "",
            "published": item.get("published") or "",
            "published_ts": _parse_timestamp(item.get("published") or ""),
            "summary": item.get("summary") or "",
            "image_url": item.get("image_url") or "",
            "video_url": item.get("video_url") or "",
            "video_type": item.get("video_type") or "",
        }
        with self._lock:
            # Upgrade legacy unscoped records as soon as their own feed is
            # refreshed, preserving read/bookmark state during the migration.
            legacy = self.conn.execute("SELECT feed FROM items WHERE id=?", (source_id,)).fetchone()
            if legacy and legacy[0] == feed_url:
                moved = self.conn.execute(
                    "UPDATE OR IGNORE items SET id=? WHERE id=?", (item_id, source_id))
                if moved.rowcount == 0:
                    # The scoped row already exists, so the legacy duplicate is
                    # redundant and would otherwise stay visible forever.
                    self.conn.execute(
                        "DELETE FROM items WHERE id=? AND feed=?", (source_id, feed_url))
            is_new = self.conn.execute("SELECT 1 FROM items WHERE id=?", (item_id,)).fetchone() is None
            self.conn.execute("""
                INSERT INTO items
                    (id,feed,title,link,published,published_ts,summary,image_url,video_url,video_type,seen,click_count,bookmarked)
                VALUES (:id,:feed,:title,:link,:published,:published_ts,:summary,:image_url,:video_url,:video_type,0,0,0)
                ON CONFLICT(id) DO UPDATE SET
                    title=CASE WHEN excluded.title<>'' THEN excluded.title ELSE items.title END,
                    link=CASE WHEN excluded.link<>'' THEN excluded.link ELSE items.link END,
                    published=CASE WHEN excluded.published<>'' THEN excluded.published ELSE items.published END,
                    published_ts=COALESCE(excluded.published_ts, items.published_ts),
                    summary=CASE WHEN excluded.summary<>'' THEN excluded.summary ELSE items.summary END,
                    image_url=CASE WHEN excluded.image_url<>'' THEN excluded.image_url ELSE items.image_url END,
                    video_url=CASE WHEN excluded.video_url<>'' THEN excluded.video_url ELSE items.video_url END,
                    video_type=CASE WHEN excluded.video_type<>'' THEN excluded.video_type ELSE items.video_type END
            """, values)
            self.conn.commit()
        return is_new

    def mark_seen(self, item_id):
        with self._lock:
            self.conn.execute(
                "UPDATE items SET seen=1, click_count=click_count+1 WHERE id=?", (item_id,))
            self.conn.commit()

    def toggle_bookmark(self, item_id: str) -> bool:
        """Toggle bookmark. Returns new state (True = bookmarked)."""
        with self._lock:
            cur = self.conn.execute("SELECT bookmarked FROM items WHERE id=?", (item_id,))
            row = cur.fetchone()
            if row is None:
                return False
            new_state = 0 if row[0] else 1
            ts = datetime.now().isoformat() if new_state else None
            self.conn.execute(
                "UPDATE items SET bookmarked=?, bookmarked_at=? WHERE id=?",
                (new_state, ts, item_id))
            self.conn.commit()
            LOG.info(f"Bookmark {'added' if new_state else 'removed'}: {item_id[:40]}")
            return bool(new_state)

    def get_bookmarks(self, sort="newest") -> list:
        order = "bookmarked_at ASC" if sort == "oldest" else "bookmarked_at DESC"
        with self._lock:
            cur = self.conn.execute(
                f"SELECT * FROM items WHERE bookmarked=1 ORDER BY {order}")
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

    def get_items(self, feed_url=None, sort="newest") -> list:
        # Order by the normalized epoch value, never by the raw text: feeds mix
        # RFC 822 and ISO 8601 dates, and string comparison mis-sorted them.
        orders = {
            "newest": "published_ts IS NULL, published_ts DESC, rowid DESC",
            "oldest": "published_ts IS NULL, published_ts ASC, rowid ASC",
            "popularity": "click_count DESC, published_ts IS NULL, published_ts DESC, rowid DESC",
        }
        order = orders.get(sort, orders["newest"])
        with self._lock:
            q = f"SELECT * FROM items{' WHERE feed=?' if feed_url else ''} ORDER BY {order}"
            cur = self.conn.execute(q, (feed_url,) if feed_url else ())
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

    @staticmethod
    def _matches_date(value: str, start_date: str = "", end_date: str = "") -> bool:
        if not start_date and not end_date:
            return True
        try:
            try:
                moment = parsedate_to_datetime(value)
            except (TypeError, ValueError, IndexError):
                moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
            date_value = moment.date().isoformat()
            return (not start_date or date_value >= start_date) and (not end_date or date_value <= end_date)
        except Exception:
            return False

    def search_items(self, query="", feed_url=None, sort="newest", unread_only=False,
                     bookmarked_only=False, start_date="", end_date="") -> list:
        """Return articles matching text, reading state, bookmark and date filters."""
        query = (query or "").strip().casefold()
        items = self.get_items(feed_url, sort)
        return [item for item in items if
                (not query or query in (item.get("title") or "").casefold()
                 or query in (item.get("summary") or "").casefold())
                and (not unread_only or not item.get("seen"))
                and (not bookmarked_only or item.get("bookmarked"))
                and self._matches_date(item.get("published", ""), start_date, end_date)]

    def mark_all_seen(self, feed_url=None) -> int:
        with self._lock:
            statement = "UPDATE items SET seen=1 WHERE seen=0"
            params = ()
            if feed_url:
                statement += " AND feed=?"
                params = (feed_url,)
            cur = self.conn.execute(statement, params)
            self.conn.commit()
        return cur.rowcount

    def get_unread_counts(self) -> dict:
        with self._lock:
            cur = self.conn.execute(
                "SELECT feed, COUNT(*) FROM items WHERE seen=0 GROUP BY feed"
            )
            return {feed: count for feed, count in cur.fetchall()}

    def update_image(self, item_id, image_url):
        with self._lock:
            self.conn.execute(
                "UPDATE items SET image_url=? WHERE id=? AND (image_url IS NULL OR image_url='')",
                (image_url, item_id))
            self.conn.commit()

    @staticmethod
    def validate_feed_url(url: str) -> str:
        value = (url or "").strip()
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Feed URL must be a valid http:// or https:// address.")
        return value

    def update_feed_status(self, url: str, status: str, error: str = ""):
        with self._lock:
            self.conn.execute(
                "UPDATE feeds SET last_status=?, last_error=?, last_fetched=? WHERE url=?",
                (status, error[:500], datetime.now().isoformat(), url))
            self.conn.commit()

    def add_feed(self, url, title="", category=None):
        """Add a feed, or update its title without losing an existing category.

        ``category=None`` means "keep the stored category". Importing an OPML
        file without folders therefore no longer resets every feed back to the
        default category.
        """
        url = self.validate_feed_url(url)
        explicit_category = (category or "").strip()
        stored_category = explicit_category or "عمومی"
        with self._lock:
            self.conn.execute("""
                INSERT INTO feeds (url,title,category,pinned,added_at) VALUES (?,?,?,0,?)
                ON CONFLICT(url) DO UPDATE SET
                    title=CASE WHEN excluded.title<>'' THEN excluded.title ELSE feeds.title END,
                    category=CASE WHEN ?<>'' THEN ? ELSE feeds.category END
            """, (url, title, stored_category, datetime.now().isoformat(),
                  explicit_category, explicit_category))
            self.conn.commit()
        LOG.info(f"Feed added: {url} ({stored_category})")

    def set_feed_category(self, url: str, category: str):
        with self._lock:
            self.conn.execute("UPDATE feeds SET category=? WHERE url=?", (category.strip() or "عمومی", url))
            self.conn.commit()

    def get_categories(self) -> list:
        with self._lock:
            cur = self.conn.execute(
                "SELECT DISTINCT category FROM feeds WHERE category IS NOT NULL AND category<>'' ORDER BY category"
            )
            return [row[0] for row in cur.fetchall()]

    def remove_feed(self, url):
        with self._lock:
            self.conn.execute("DELETE FROM feeds WHERE url=?", (url,))
            self.conn.execute("DELETE FROM items WHERE feed=?", (url,))
            self.conn.commit()
        LOG.info(f"Feed removed: {url}")

    def pin_feed(self, url, pinned):
        with self._lock:
            self.conn.execute("UPDATE feeds SET pinned=? WHERE url=?", (int(pinned), url))
            self.conn.commit()

    def get_feeds(self) -> list:
        with self._lock:
            cur = self.conn.execute(
                "SELECT url,title,category,pinned,last_status,last_error,last_fetched FROM feeds ORDER BY category, pinned DESC, added_at ASC")
            return [{"url": r[0], "title": r[1], "category": r[2] or "عمومی", "pinned": bool(r[3]),
                     "last_status": r[4] or "never", "last_error": r[5] or "", "last_fetched": r[6] or ""}
                    for r in cur.fetchall()]

    def export_opml(self, path: str, app_title="RSS Reader Pro"):
        root = ET.Element("opml", version="2.0")
        head = ET.SubElement(root, "head")
        ET.SubElement(head, "title").text = app_title
        body = ET.SubElement(root, "body")
        grouped = {}
        for feed in self.get_feeds():
            grouped.setdefault(feed["category"], []).append(feed)
        for category, feeds in grouped.items():
            folder = ET.SubElement(body, "outline", text=category, title=category)
            for feed in feeds:
                ET.SubElement(folder, "outline", text=feed["title"] or feed["url"],
                              title=feed["title"] or feed["url"], type="rss",
                              xmlUrl=feed["url"], category=category)
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
        LOG.info(f"OPML exported: {path}")

    def import_opml(self, path: str) -> int:
        tree = ET.parse(path)
        root = tree.getroot()
        imported = 0
        for outline in root.findall(".//outline[@xmlUrl]"):
            url = outline.get("xmlUrl", "").strip()
            if not url:
                continue
            category = outline.get("category", "")
            parent = next((p for p in root.findall(".//outline") if outline in list(p)), None)
            if not category and parent is not None:
                category = parent.get("title") or parent.get("text") or "عمومی"
            try:
                self.add_feed(url, outline.get("title") or outline.get("text") or "", category or None)
            except ValueError:
                LOG.warning(f"Skipped invalid OPML URL: {url}")
                continue
            imported += 1
        LOG.info(f"OPML imported: {imported} feeds from {path}")
        return imported

    def export_bookmarks_html(self, path: str):
        bookmarks = self.get_bookmarks()
        rows = []
        for item in bookmarks:
            title = html.escape(item.get("title") or "بدون عنوان")
            link = html.escape(item.get("link") or "")
            summary = html.escape(item.get("summary") or "")
            rows.append(f'<article><h2><a href="{link}">{title}</a></h2><p>{summary}</p><small>{html.escape(item.get("published") or "")}</small></article>')
        document = """<!doctype html><html lang=\"fa\" dir=\"rtl\"><head><meta charset=\"utf-8\"><title>RSS Reader Pro Bookmarks</title><style>body{font-family:Tahoma,Arial;max-width:850px;margin:40px auto;line-height:1.8;color:#172033}article{padding:16px 0;border-bottom:1px solid #ddd}a{color:#1d4ed8;text-decoration:none}</style></head><body><h1>نشان‌گذاری‌های RSS Reader Pro</h1>""" + "\n".join(rows) + "</body></html>"
        Path(path).write_text(document, encoding="utf-8")
        LOG.info(f"Bookmarks exported as HTML: {path}")

    def export_bookmarks_pdf(self, path: str):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        except ImportError as exc:
            raise RuntimeError("reportlab is required for PDF export") from exc
        styles = getSampleStyleSheet()
        story = [Paragraph("RSS Reader Pro — Bookmarks", styles["Title"]), Spacer(1, 12)]
        for item in self.get_bookmarks():
            story.append(Paragraph(html.escape(item.get("title") or "Untitled"), styles["Heading2"]))
            story.append(Paragraph(html.escape(item.get("summary") or ""), styles["BodyText"]))
            story.append(Paragraph(html.escape(item.get("link") or ""), styles["BodyText"]))
            story.append(Spacer(1, 10))
        SimpleDocTemplate(path, pagesize=A4).build(story)
        LOG.info(f"Bookmarks exported as PDF: {path}")

# ---------------------------------------------------------------------------
# Reader mode and notifications
# ---------------------------------------------------------------------------
def fetch_reader_content(page_url: str, timeout=15) -> dict:
    """Fetch an article and return a clean, readable title and body text."""
    if not BS4_OK:
        raise RuntimeError("beautifulsoup4 is required for Reader Mode")
    try:
        response = httpx.get(page_url, timeout=timeout,
                             headers={"User-Agent": f"Mozilla/5.0 (compatible; RSSReaderPro/{APP_VERSION})"},
                             follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for node in soup(["script", "style", "noscript", "iframe", "nav", "footer", "header", "aside", "form"]):
            node.decompose()
        candidate = (soup.find("article") or soup.find("main") or
                     soup.select_one("[role='main']") or soup.body)
        if candidate is None:
            raise ValueError("No readable content found")
        title = (soup.find("meta", property="og:title") or soup.find("title"))
        title_text = title.get("content", "") if title and title.has_attr("content") else (title.get_text(" ", strip=True) if title else "")
        paragraphs = []
        for node in candidate.find_all(["p", "h2", "h3", "li", "blockquote"]):
            text = node.get_text(" ", strip=True)
            if len(text) >= 25:
                paragraphs.append(text)
        body = "\n\n".join(paragraphs)
        if len(body) < 80:
            body = candidate.get_text("\n", strip=True)
        if not body:
            raise ValueError("Article body is empty")
        return {"title": title_text or "Reader Mode", "text": body[:50000], "url": response.url}
    except Exception as exc:
        LOG.error(f"Reader Mode fetch failed {page_url}: {exc}")
        raise


def notify_new_items(feed_title: str, new_items: list):
    """Show a native desktop notification when optional notification support exists."""
    if not new_items:
        return
    headline = new_items[0].get("title", "خبر جدید")
    message = headline if len(new_items) == 1 else f"{len(new_items)} خبر جدید — {headline}"
    if NOTIFICATIONS_OK:
        try:
            notification.notify(title=f"{feed_title} — RSS Reader Pro", message=message[:220],
                                app_name="RSS Reader Pro", timeout=8)
            LOG.info(f"Notification shown for {feed_title}: {len(new_items)} new items")
            return
        except Exception as exc:
            LOG.warning(f"Notification failed: {exc}")
    LOG.info(f"New items in {feed_title}: {message}")

# ---------------------------------------------------------------------------
# Video detection helpers
# ---------------------------------------------------------------------------
def _detect_video_from_enclosures(entry):
    """Check video enclosures."""
    for enc in getattr(entry, "enclosures", []) or []:
        url = enc.get("href") or enc.get("url") or ""
        if (enc.get("type") or "").startswith("video/") or VIDEO_EXT.search(url):
            return url, "direct"
    return "", ""

def _detect_video_from_media_content(entry):
    """Check media:content entries."""
    for m in getattr(entry, "media_content", []) or []:
        url = m.get("url") or ""
        if m.get("medium") == "video" or VIDEO_EXT.search(url):
            return url, "direct"
    return "", ""

def _detect_video_from_link(link):
    """Check direct link patterns."""
    yt = YOUTUBE_RE.search(link)
    if yt: return f"https://www.youtube.com/watch?v={yt.group(1)}", "youtube"
    vm = VIMEO_RE.search(link)
    if vm: return f"https://vimeo.com/{vm.group(1)}", "vimeo"
    rg = REDGIFS_RE.search(link)
    if rg: return f"https://redgifs.com/watch/{rg.group(1)}", "redgifs"
    if VIDEO_EXT.search(link): return link, "direct"
    return "", ""

def _detect_video_from_text(text):
    """Check text content for video URLs."""
    # Every provider needs its own canonical base URL. Redgifs previously fell
    # into the Vimeo branch and produced a link that could never be opened.
    for pat, vtype, base in [
        (YOUTUBE_RE, "youtube", "https://www.youtube.com/watch?v="),
        (VIMEO_RE, "vimeo", "https://vimeo.com/"),
        (REDGIFS_RE, "redgifs", "https://redgifs.com/watch/"),
    ]:
        m = pat.search(text)
        if m:
            return f"{base}{m.group(1)}", vtype
    ext = VIDEO_EXT.search(text)
    if ext:
        url_m = re.search(r'https?://\S+' + ext.group(1), text, re.I)
        if url_m: return url_m.group(0), "direct"
    return "", ""

# ---------------------------------------------------------------------------
# Video detection
# ---------------------------------------------------------------------------
YOUTUBE_RE = re.compile(
    r'(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})')
VIMEO_RE   = re.compile(r'(?:https?://)?(?:www\.)?vimeo\.com/(\d+)')
REDGIFS_RE = re.compile(r'(?:https?://)?(?:www\.)?redgifs\.com/watch/([A-Za-z0-9]+)')
VIDEO_EXT  = re.compile(r'\.(mp4|webm|mkv|avi|mov|m3u8)(\?|$)', re.I)

def detect_video(entry) -> tuple:
    """Returns (video_url, video_type) or ('', '')."""
    # Check in order of priority
    url, vtype = _detect_video_from_enclosures(entry)
    if url: return url, vtype
    
    url, vtype = _detect_video_from_media_content(entry)
    if url: return url, vtype
    
    link = getattr(entry, "link", "") or ""
    url, vtype = _detect_video_from_link(link)
    if url: return url, vtype
    
    # Check text content
    for field in ["summary", "content"]:
        val = getattr(entry, field, None)
        text = " ".join(v.get("value","") for v in val) if isinstance(val, list) else (val or "")
        url, vtype = _detect_video_from_text(text)
        if url: return url, vtype
    
    return "", ""

# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------
def extract_image_from_feed_entry(entry) -> str:
    media = getattr(entry, "media_thumbnail", None)
    if media and isinstance(media, list) and media[0].get("url"):
        return media[0]["url"]
    for m in getattr(entry, "media_content", []):
        if m.get("medium") == "image" and m.get("url"): return m["url"]
        if m.get("url","").lower().endswith((".jpg",".jpeg",".png",".webp",".gif")): return m["url"]
    for enc in getattr(entry, "enclosures", []) or []:
        if (enc.get("type") or "").startswith("image/"): return enc.get("href") or enc.get("url") or ""
    for field in ["summary","content"]:
        val = getattr(entry, field, None)
        text = " ".join(v.get("value","") for v in val) if isinstance(val,list) else (val or "")
        m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.I)
        if m and m.group(1).startswith("http"): return m.group(1)
    return ""

def fetch_og_image(page_url, timeout=8) -> str:
    try:
        r = httpx.get(page_url, timeout=timeout,
                       headers={"User-Agent":"Mozilla/5.0"}, follow_redirects=True)
        head = r.text[:8000]
        for pat in [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        ]:
            m = re.search(pat, head, re.I)
            if m: return m.group(1)
    except Exception as e:
        LOG.debug(f"OG image fetch failed {page_url}: {e}")
    return ""

def fetch_image_bytes(url, timeout=10) -> bytes:
    """Fetch an image through a bounded on-disk cache."""
    cache_key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    cache_path = Path(config.IMAGE_CACHE_DIR) / f"{cache_key}.bin"
    try:
        if cache_path.exists():
            # Windows commonly disables last-access timestamps, so freshness is
            # tracked with the modification time instead of st_atime.
            os.utime(cache_path, None)
            return cache_path.read_bytes()
        r = httpx.get(url, timeout=timeout, headers={"User-Agent":"Mozilla/5.0"}, follow_redirects=True)
        if r.status_code == 200 and "image" in r.headers.get("content-type", ""):
            data = r.content
            cache_path.write_bytes(data)
            files = sorted(Path(config.IMAGE_CACHE_DIR).glob("*.bin"), key=lambda x: x.stat().st_mtime)
            total = sum(f.stat().st_size for f in files)
            for old in files:
                if total <= config.IMAGE_CACHE_MAX_BYTES: break
                size = old.stat().st_size
                old.unlink(missing_ok=True); total -= size
            return data
    except Exception as e:
        LOG.debug(f"Image fetch failed {url}: {e}")
    return b""

# ---------------------------------------------------------------------------
# Caching for better performance
# ---------------------------------------------------------------------------
_feed_cache = {}
_CACHE_TIMEOUT = 300  # 5 minutes

# ---------------------------------------------------------------------------
# Feed fetch with caching
# ---------------------------------------------------------------------------
def fetch_feed_result(feed_url, timeout=20, use_cache=True) -> dict:
    """Fetch a feed and distinguish an empty result from a failed refresh.

    ``use_cache=False`` forces a network request. The refresh paths use it so a
    manual refresh (or a short auto-refresh interval) cannot silently return a
    five-minute-old response and report "no new items".
    """
    cache_key = f"{feed_url}_{timeout}"
    if use_cache and cache_key in _feed_cache:
        cached_data, timestamp = _feed_cache[cache_key]
        if time.time() - timestamp < _CACHE_TIMEOUT:
            LOG.debug(f"Cache hit for {feed_url}")
            if isinstance(cached_data, dict):
                return cached_data
            # Cache entries created by older builds contained only the list.
            return {"items": cached_data, "status": "ok", "error": ""}
    
    LOG.info(f"Fetching: {feed_url}")
    try:
        r = httpx.get(feed_url, timeout=timeout,
                       headers={"User-Agent": f"Mozilla/5.0 (compatible; RSSReaderPro/{APP_VERSION})"},
                       follow_redirects=True)
        if r.status_code != 200:
            LOG.warning(f"Feed {feed_url} → {r.status_code}")
            return {"items": [], "status": "error", "error": f"HTTP {r.status_code}"}
        
        feed = feedparser.parse(r.content)
        if getattr(feed, "bozo", False) and not feed.entries:
            error = str(getattr(feed, "bozo_exception", "Invalid feed"))[:500]
            LOG.warning(f"Invalid feed {feed_url}: {error}")
            return {"items": [], "status": "error", "error": error}
        items = []
        for e in feed.entries:
            video_url, video_type = detect_video(e)
            entry_id = (e.get("id") or e.get("guid") or e.get("link") or "").strip()
            if not entry_id:
                entry_id = hashlib.sha256(
                    f"{e.get('title', '')}|{e.get('published', e.get('updated', ''))}".encode("utf-8")
                ).hexdigest()
            items.append({
                "id":         entry_id,
                "title":      html.unescape(e.get("title","(no title)")),
                "link":       e.get("link",""),
                "summary":    html.unescape(re.sub(r"<[^>]+>","", e.get("summary","")))[:800],
                "published":  e.get("published", e.get("updated","")),
                "image_url":  extract_image_from_feed_entry(e),
                "video_url":  video_url,
                "video_type": video_type,
            })
        
        # Cache the results
        result = {"items": items, "status": "ok" if items else "no_new_items", "error": ""}
        _feed_cache[cache_key] = (result, time.time())
        
        LOG.info(f"  → {len(items)} articles from {feed_url}")
        return result
    except Exception as exc:
        LOG.error(f"Fetch error {feed_url}: {exc}")
        return {"items": [], "status": "error", "error": str(exc)[:500]}


def fetch_feed(feed_url, timeout=20) -> list:
    """Fetch RSS feed with caching support (legacy list-returning API)."""
    return fetch_feed_result(feed_url, timeout).get("items", [])

def clear_cache():
    """Clear the feed cache."""
    _feed_cache.clear()
    LOG.info("Feed cache cleared")

# ---------------------------------------------------------------------------
# Release / update check
# ---------------------------------------------------------------------------
GITHUB_REPO = "erfan138057/rss-reader-app"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{GITHUB_REPO}/releases"

_VERSION_RE = re.compile(r"^\s*[vV]?(\d+(?:\.\d+)*)")


def parse_version(value) -> tuple:
    """Return the numeric parts of a version string, ignoring any suffix."""
    match = _VERSION_RE.match(str(value or ""))
    if not match:
        return ()
    return tuple(int(part) for part in match.group(1).split("."))


def is_newer_version(candidate, current) -> bool:
    """True when ``candidate`` is a higher release than ``current``."""
    candidate_parts = parse_version(candidate)
    current_parts = parse_version(current)
    if not candidate_parts or not current_parts:
        return False
    width = max(len(candidate_parts), len(current_parts))
    return (candidate_parts + (0,) * (width - len(candidate_parts))
            > current_parts + (0,) * (width - len(current_parts)))


def fetch_latest_release(timeout=8):
    """Return the latest published GitHub release, or ``None`` when offline.

    Only the public releases endpoint is contacted. No profile data, feed list
    or user identifier is sent; the request is identical for every user.
    """
    try:
        response = httpx.get(
            LATEST_RELEASE_API, timeout=timeout, follow_redirects=True,
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": f"RSSReaderPro/{APP_VERSION}"})
        if response.status_code != 200:
            LOG.debug(f"Update check unavailable: HTTP {response.status_code}")
            return None
        payload = response.json()
    except Exception as exc:
        LOG.debug(f"Update check failed: {exc}")
        return None
    tag = str(payload.get("tag_name") or "").strip()
    if not parse_version(tag):
        LOG.debug(f"Update check ignored unexpected tag: {tag!r}")
        return None
    return {
        "version": tag.lstrip("vV"),
        "tag": tag,
        "name": payload.get("name") or tag,
        "url": payload.get("html_url") or RELEASES_PAGE,
        "published": payload.get("published_at") or "",
    }

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------
def check_dependencies():
    """Check if required dependencies are available."""
    missing = []
    
    # VLC intentionally remains optional. Videos normally open through the system default handler.

    # Check PIL/Pillow
    try:
        from PIL import Image
    except ImportError:
        missing.append("Pillow (for image display)")
    
    # Check httpx
    try:
        import httpx
    except ImportError:
        missing.append("httpx (for HTTP requests)")
    
    # Check feedparser
    try:
        import feedparser
    except ImportError:
        missing.append("feedparser (for RSS parsing)")
    
    if missing:
        LOG.warning(f"Missing dependencies: {', '.join(missing)}")
        LOG.warning("Some features may not work properly")
        return False
    
    LOG.info("All dependencies available")
    return True
